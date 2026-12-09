import re
from datetime import datetime
from typing import Optional, Tuple

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
from sqlalchemy.orm import Session

from ..config import get_settings
from ..models import IncidentCluster, Report
from .geocoding_service import haversine_km

settings = get_settings()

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
    existing = (
        db.query(IncidentCluster.code)
        .filter(IncidentCluster.code.like(f"{prefix}%"))
        .order_by(IncidentCluster.code.desc())
        .first()
    )
    if existing and existing[0]:
        try:
            seq = int(existing[0].split("-")[-1]) + 1
        except ValueError:
            seq = db.query(IncidentCluster).count() + 1
    else:
        seq = 1
    return f"{prefix}{seq:03d}"


def assign_or_create_cluster(db: Session, report: Report) -> Tuple[Optional[IncidentCluster], float, bool]:
    """
    Pilar 2 ResponSIGAP: Semantic Clustering Otomatis.
    Menggabungkan laporan yang memiliki makna & lokasi serupa ke dalam 1 IncidentCluster.
    Returns: (cluster, similarity_score, is_new_cluster)
    """
    if report.is_hoax:
        return None, 0.0, False

    active_clusters = (
        db.query(IncidentCluster)
        .filter(IncidentCluster.status != "Selesai")
        .order_by(IncidentCluster.last_reported_at.desc())
        .all()
    )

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
        except Exception:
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

    if best_cluster and best_score >= settings.cluster_similarity_threshold:
        best_cluster.report_count += 1
        best_cluster.last_reported_at = report.reported_at or datetime.utcnow()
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
                if best_cluster.report_count >= 2 and best_cluster.category in (
                    "Banjir",
                    "Longsor",
                    "Kebakaran",
                    "Gempa Bumi",
                    "Kecelakaan",
                    "Listrik & Utilitas",
                ):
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
    dt = report.reported_at or datetime.utcnow()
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
