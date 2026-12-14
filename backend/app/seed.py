import json
from datetime import datetime
from pathlib import Path

from sqlalchemy.orm import Session

from .auth import hash_password
from .database import utc_now
from .models import ActionLog, IncidentCluster, Relawan, Report, User, WhatsAppLog
from .services.clustering_service import assign_or_create_cluster
from .services.geocoding_service import resolve_location
from .services.nlp_service import (
    assess_urgency_and_sentiment,
    build_whatsapp_reply,
    classify_category,
    detect_hoax_and_noise,
)

SAMPLE_DATA_PATH = Path(__file__).resolve().parent / "sample_data.json"


def seed_initial_data(db: Session) -> None:
    """Inisialisasi akun demo dan dataset laporan publik anonim saat database pertama kali kosong."""
    if db.query(User).count() > 0:
        return

    # Akun internal default (Admin, Staf, Pimpinan) dengan PBKDF2-SHA256
    default_users = [
        User(
            id="USR01",
            nama="Arifin Mustakin",
            level="Admin",
            email="arifin@responsigap.id",
            telepon="081200010001",
            username="admin",
            password_hash=hash_password("admin123"),
            status="Aktif",
            keterangan="Administrator Command Center",
        ),
        User(
            id="USR02",
            nama="Intan Ningrum",
            level="Staf",
            email="intan@responsigap.id",
            telepon="081200010002",
            username="staf",
            password_hash=hash_password("staf123"),
            status="Aktif",
            keterangan="Operator Pemantauan & Dispatch",
        ),
        User(
            id="USR03",
            nama="Andi Supratman",
            level="Pimpinan",
            email="andi@responsigap.id",
            telepon="081200010003",
            username="pimpinan",
            password_hash=hash_password("pimpinan123"),
            status="Aktif",
            keterangan="Kepala Dinas / Pengambil Keputusan",
        ),
    ]
    db.add_all(default_users)

    sample = json.loads(SAMPLE_DATA_PATH.read_text(encoding="utf-8")) if SAMPLE_DATA_PATH.exists() else {}

    # Seed akun relawan lapangan
    for rel in sample.get("relawan", []):
        db.add(
            Relawan(
                id=rel["id"],
                nik=rel.get("nik", ""),
                nama=rel["nama"],
                tanggal_lahir=rel.get("tanggal_lahir", ""),
                jenis_kelamin=rel.get("jenis_kelamin", "Laki-laki"),
                alamat=rel.get("alamat", ""),
                telepon=rel.get("telepon", ""),
                email=rel.get("email", ""),
                username=rel["username"],
                password_hash=hash_password("relawan123"),
                status="Aktif",
                keterangan="Relawan Lapangan Mitigasi",
            )
        )
    db.flush()

    valid_relawan_ids = {r.id for r in db.query(Relawan.id).all()}

    # Seed dan klasterisasi laporan warga anonim
    for idx, item in enumerate(sample.get("reports", []), start=1):
        try:
            dt = datetime.strptime(item["reported_at"], "%Y-%m-%d %H:%M:%S")
        except (KeyError, ValueError):
            dt = utc_now()

        what = item.get("what", "")
        where = item.get("where", "")
        when = item.get("when", "")
        who = item.get("who", "")
        why = item.get("why", "")
        how = item.get("how", "")
        source = item.get("source", "WhatsApp")
        sender_name = item.get("sender_name", "Warga")

        combined_text = f"{what}. Lokasi: {where}. Waktu: {when}. Penyebab: {why}. Kondisi: {how}."
        category = classify_category(combined_text)
        area_name, lat, lng = resolve_location(where, combined_text)
        is_hoax, hoax_score, hoax_reason, _ = detect_hoax_and_noise(combined_text, why=why, what=what)
        urgency_level, urgency_score, urgency_kw, sentiment = assess_urgency_and_sentiment(combined_text, category)

        rel_id = item.get("relawan_id")
        if rel_id not in valid_relawan_ids:
            rel_id = None

        report = Report(
            code=f"LPR{dt.strftime('%y%m')}{idx:03d}",
            reported_at=dt,
            source=source,
            sender_name=sender_name,
            sender_phone=f"628120000{idx:04d}",
            relawan_id=rel_id,
            raw_message=combined_text,
            what=what,
            where=where,
            when=when,
            who=who,
            why=why,
            how=how,
            category=category,
            topic=f"{category} - {area_name}",
            area_name=area_name,
            latitude=lat,
            longitude=lng,
            urgency_level=urgency_level,
            urgency_score=urgency_score,
            urgency_keywords=urgency_kw,
            sentiment=sentiment,
            is_hoax=is_hoax,
            hoax_score=hoax_score,
            hoax_reason=hoax_reason,
            nlp_engine="hybrid-local-nlp",
            status="Ditolak (Hoax)" if is_hoax else "Proses",
            notes="Via WhatsApp" if source == "WhatsApp" else "Input Portal Relawan",
        )
        db.add(report)
        db.flush()

        cluster, _, _ = assign_or_create_cluster(db, report)

        if source == "WhatsApp":
            reply_preview = build_whatsapp_reply(
                sender_name,
                {
                    "is_valid": True,
                    "is_noise": False,
                    "is_hoax": is_hoax,
                    "hoax_reason": hoax_reason,
                    "category": category,
                    "urgency_level": urgency_level,
                    "data": {"what": what, "where": where, "when": when, "who": who, "why": why, "how": how},
                },
                cluster_code=cluster.code if cluster else "",
                report_count=cluster.report_count if cluster else 1,
            )
            db.add(
                WhatsAppLog(
                    received_at=dt,
                    sender_name=sender_name,
                    sender_phone=report.sender_phone,
                    message=combined_text,
                    is_valid_report=not is_hoax,
                    is_hoax=is_hoax,
                    ai_reply=reply_preview,
                    report_id=report.id,
                    status="Hoax/Noise" if is_hoax else "Diproses",
                )
            )

    db.flush()

    # Contoh tindakan lapangan pada 3 klaster insiden teratas
    top_clusters = (
        db.query(IncidentCluster)
        .order_by(IncidentCluster.report_count.desc(), IncidentCluster.urgency_score.desc())
        .limit(3)
        .all()
    )
    sample_actions = [
        ("BPBD & Tim SAR", "Pengerahan perahu karet dan posko evakuasi warga ke mushola/balai desa", "Berjalan", "Prioritas evakuasi lansia dan anak-anak."),
        ("Tim Reaksi Cepat PU", "Pembersihan material longsor dengan alat berat dan pengalihan arus lalu lintas", "Dijadwalkan", "Koordinasi dengan Dishub & kepolisian setempat."),
        ("Tim Pemadam & PLN", "Isolasi jaringan listrik area terdampak dan pemantauan titik api/risiko susulan", "Selesai", "Area sudah diamankan dan pasokan darurat disiapkan."),
    ]
    for cluster, (unit, desc, st, msg) in zip(top_clusters, sample_actions):
        first_rep = cluster.reports[0] if cluster.reports else None
        db.add(
            ActionLog(
                incident_id=cluster.id,
                report_id=first_rep.id if first_rep else None,
                user_id="USR01",
                assigned_unit=unit,
                description=desc,
                status=st,
                message=msg,
            )
        )
        if st == "Selesai":
            cluster.status = "Selesai"
            cluster.is_escalated = False
            for r in cluster.reports:
                r.status = "Selesai"
        elif st == "Berjalan" and cluster.status == "Baru":
            cluster.status = "Proses"

    db.commit()
