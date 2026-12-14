import logging
import re
from datetime import datetime
from typing import Optional, Tuple

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
from sqlalchemy.orm import Session

from ..config import get_settings
from ..database import utc_now
from ..models import IncidentCluster, Report
from .geocoding_service import haversine_km

logger = logging.getLogger(__name__)

EMERGENCY_ESCALATION_CATEGORIES = (
    "Banjir",
    "Longsor",
    "Kebakaran",
    "Gempa Bumi",
    "Kecelakaan",
    "Listrik & Utilitas",
)

# Normalisasi sinonim bahasa Indonesia informal -> istilah baku untuk semantic clustering
SYNONYM_MAP = {
    "mati lampu": "listrik padam",
    "lampu mati": "listrik padam",
    "blm nyala": "listrik padam belum menyala",
    "belum nyala": "listrik padam belum menyala",
    "genangan air": "banjir",
    "air meluap": "banjir",
    "air setinggi": "banjir",
    "kebanjiran": "banjir",
    "tanah ambruk": "longsor",
    "tebing runtuh": "longsor",
    "api besar": "kebakaran",
    "api gede": "kebakaran",
    "kebakar": "kebakaran",
    "aspal rusak": "jalan rusak",
    "jalan berlubang": "jalan rusak",
    "pohon jatuh": "pohon tumbang",
    "pohon roboh": "pohon tumbang",
    "kerasa kuat": "gempa bumi",
    "gempa keras": "gempa bumi",
    "ngungsi": "mengungsi",
    "deres": "deras",
    "malem": "malam",
    "semalem": "semalam",
}


def normalize_semantic_text(text: str) -> str:
    lower = text.lower()
    for slang, canonical in SYNONYM_MAP.items():
        lower = lower.replace(slang, canonical)
    lower = re.sub(r"[^a-z0-9\s]", " ", lower)
    return re.sub(r"\s+", " ", lower).strip()


def _next_cluster_code(db: Session, dt: datetime) -> str:
    prefix = f"INC-{dt.strftime('%y%m')}-"
    codes = db.query(IncidentCluster.code).filter(IncidentCluster.code.like(f"{prefix}%")).all()
    max_seq = 0
    for (code,) in codes:
        if code and code.startswith(prefix):
            suffix = code.split("-")[-1]
            if suffix.isdigit():
                max_seq = max(max_seq, int(suffix))
    return f"{prefix}{max_seq + 1:03d}"


def recalculate_cluster_metrics(db: Session, cluster: IncidentCluster) -> None:
    """Hitung ulang jumlah laporan, urgensi, severity, dan eskalasi klaster, atau hapus jika kosong."""
    remaining = (
        db.query(Report)
        .filter(Report.cluster_id == cluster.id, Report.is_hoax.is_(False))
        .order_by(Report.reported_at.asc(), Report.id.asc())
        .all()
    )
    if not remaining:
        db.delete(cluster)
        db.flush()
        return

    cluster.report_count = len(remaining)
    timestamps = [r.reported_at for r in remaining if r.reported_at]
    if timestamps:
        cluster.first_reported_at = min(timestamps)
        cluster.last_reported_at = max(timestamps)

    max_base_urgency = max((r.urgency_score for r in remaining), default=0.4)
    if cluster.category == "Kegiatan Publik":
        cluster.urgency_score = min(0.25, round(max_base_urgency, 2))
        cluster.severity = "Rendah"
        cluster.is_escalated = False
        cluster.escalation_reason = ""
    else:
        boosted = min(1.0, round(max_base_urgency + 0.08 * (len(remaining) - 1), 2))
        cluster.urgency_score = boosted
        if boosted >= 0.78 or len(remaining) >= 3:
            cluster.severity = "Kritis"
        elif boosted >= 0.58 or len(remaining) >= 2:
            cluster.severity = "Tinggi"
        elif boosted >= 0.35:
            cluster.severity = "Sedang"
        else:
            cluster.severity = "Rendah"

        if cluster.status == "Selesai":
            cluster.is_escalated = False
        elif len(remaining) >= 2 and cluster.category in EMERGENCY_ESCALATION_CATEGORIES:
            cluster.is_escalated = True
            cluster.escalation_reason = (
                f"Lonjakan {len(remaining)} laporan warga serupa pada kategori darurat ({cluster.category})"
            )
            if cluster.status == "Baru":
                cluster.status = "Eskalasi"
        elif boosted >= 0.78:
            cluster.is_escalated = True
            kw = next((r.urgency_keywords for r in remaining if r.urgency_keywords), "")
            cluster.escalation_reason = (
                f"Terdeteksi kata kunci urgensi tinggi: {kw}"
                if kw
                else f"Skor urgensi kritis ({boosted:.2f}) terdeteksi dari kata kunci darurat"
            )
            if cluster.status == "Baru":
                cluster.status = "Eskalasi"
        else:
            cluster.is_escalated = False
            cluster.escalation_reason = ""
            if cluster.status == "Eskalasi":
                cluster.status = "Proses" if any(r.status == "Proses" for r in remaining) else "Baru"

    db.flush()


def assign_or_create_cluster(db: Session, report: Report) -> Tuple[Optional[IncidentCluster], float, bool]:
    """
    Pilar 2 ResponSIGAP: Semantic Clustering Otomatis.
    Menggabungkan laporan yang memiliki makna & lokasi serupa ke dalam 1 IncidentCluster.
    Returns: (cluster, similarity_score, is_new_cluster)
    """
    if report.is_hoax:
        return None, 0.0, False

    current_settings = get_settings()
    report_dt = report.reported_at or utc_now()

    active_clusters = (
        db.query(IncidentCluster)
        .filter(IncidentCluster.status != "Selesai")
        .order_by(IncidentCluster.last_reported_at.desc())
        .all()
    )

    if current_settings.cluster_time_window_days > 0:
        max_delta_sec = current_settings.cluster_time_window_days * 86400
        active_clusters = [
            c
            for c in active_clusters
            if c.last_reported_at is None
            or abs((report_dt - c.last_reported_at).total_seconds()) <= max_delta_sec
        ]

    report_doc = normalize_semantic_text(
        f"{report.category} {report.area_name} {report.what} {report.where} {report.why} {report.how}"
    )

    best_cluster: Optional[IncidentCluster] = None
    best_score = 0.0

    if active_clusters and report_doc:
        corpus = [report_doc]
        for c in active_clusters:
            c_doc = normalize_semantic_text(
                f"{c.category} {c.area_name} {c.title} {c.location_summary} {c.summary}"
            )
            corpus.append(c_doc)

        try:
            vec = TfidfVectorizer(ngram_range=(1, 2), min_df=1)
            matrix = vec.fit_transform(corpus)
            sims = cosine_similarity(matrix[0:1], matrix[1:]).flatten()
        except Exception as exc:
            logger.warning("TF-IDF similarity computation failed (%s); defaulting to zero.", exc.__class__.__name__)
            sims = [0.0] * len(active_clusters)

        for idx, cluster in enumerate(active_clusters):
            sim = float(sims[idx])
            # Boost jika kategori sama & area/jarak geografis dekat
            if cluster.category == report.category:
                sim += 0.14
            if cluster.area_name.lower() == report.area_name.lower():
                sim += 0.18
            else:
                dist = haversine_km(cluster.latitude, cluster.longitude, report.latitude, report.longitude)
                if dist <= 12.0:
                    sim += 0.12
                elif dist > 50.0 and cluster.category == report.category:
                    # Hindari menggabungkan kejadian di kota yang berjauhan
                    sim -= 0.28

            if sim > best_score:
                best_score = sim
                best_cluster = cluster

    if best_cluster and best_score >= current_settings.cluster_similarity_threshold:
        best_cluster.report_count += 1
        best_cluster.last_reported_at = report_dt
        # Naikkan urgensi seiring bertambahnya laporan serupa (kecuali Kegiatan Publik non-darurat)
        if best_cluster.category == "Kegiatan Publik":
            best_cluster.urgency_score = min(0.25, round(max(best_cluster.urgency_score, report.urgency_score), 2))
            best_cluster.severity = "Rendah"
        else:
            boosted_urgency = min(1.0, max(best_cluster.urgency_score, report.urgency_score) + 0.08)
            best_cluster.urgency_score = round(boosted_urgency, 2)

            if boosted_urgency >= 0.78 or best_cluster.report_count >= 3:
                best_cluster.severity = "Kritis"
            elif boosted_urgency >= 0.58 or best_cluster.report_count >= 2:
                best_cluster.severity = "Tinggi"

            # Smart Escalation Rules (Proposal Bab 4.1)
            if not best_cluster.is_escalated:
                if best_cluster.report_count >= 2 and best_cluster.category in EMERGENCY_ESCALATION_CATEGORIES:
                    best_cluster.is_escalated = True
                    best_cluster.status = "Eskalasi"
                    best_cluster.escalation_reason = (
                        f"Lonjakan {best_cluster.report_count} laporan warga serupa pada kategori darurat ({best_cluster.category})"
                    )
                elif boosted_urgency >= 0.80:
                    best_cluster.is_escalated = True
                    best_cluster.status = "Eskalasi"
                    best_cluster.escalation_reason = f"Skor urgensi kritis ({boosted_urgency:.2f}) terdeteksi dari kata kunci darurat"

        report.cluster_id = best_cluster.id
        db.flush()
        return best_cluster, round(min(best_score, 1.0), 2), False

    # Buat klaster insiden baru
    dt = report_dt
    is_escalated = report.urgency_score >= 0.78
    escalation_reason = (
        f"Terdeteksi kata kunci urgensi tinggi: {report.urgency_keywords}" if is_escalated and report.urgency_keywords else ""
    )
    title_what = (report.what or report.category).strip()[:80]
    title = f"{title_what} — {report.area_name}"

    new_cluster = IncidentCluster(
        code=_next_cluster_code(db, dt),
        title=title[:200],
        category=report.category,
        location_summary=report.where or report.area_name,
        area_name=report.area_name,
        latitude=report.latitude,
        longitude=report.longitude,
        severity=report.urgency_level,
        urgency_score=report.urgency_score,
        status="Eskalasi" if is_escalated else "Baru",
        report_count=1,
        summary=report.how or report.what,
        is_escalated=is_escalated,
        escalation_reason=escalation_reason,
        first_reported_at=dt,
        last_reported_at=dt,
    )
    db.add(new_cluster)
    db.flush()
    report.cluster_id = new_cluster.id
    return new_cluster, 1.0, True
