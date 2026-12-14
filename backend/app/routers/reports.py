from datetime import datetime
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import or_
from sqlalchemy.orm import Session, joinedload

from ..auth import get_current_user, require_roles
from ..database import get_db, utc_now
from ..models import Report
from ..schemas import ReportCreate, ReportUpdate
from ..services.clustering_service import assign_or_create_cluster, recalculate_cluster_metrics
from ..services.geocoding_service import resolve_location
from ..services.nlp_service import assess_urgency_and_sentiment, classify_category, detect_hoax_and_noise

router = APIRouter(prefix="/api/reports", tags=["5W+1H Reports"])


def _next_report_code(db: Session, dt: datetime) -> str:
    prefix = f"LPR{dt.strftime('%y%m')}"
    codes = db.query(Report.code).filter(Report.code.like(f"{prefix}%")).all()
    max_seq = 0
    for (code,) in codes:
        suffix = code[len(prefix):] if code and code.startswith(prefix) else ""
        if suffix.isdigit():
            max_seq = max(max_seq, int(suffix))
    return f"{prefix}{max_seq + 1:03d}"


def _serialize_report(r: Report) -> dict:
    return {
        "id": r.id,
        "code": r.code,
        "reported_at": r.reported_at.isoformat() if r.reported_at else None,
        "source": r.source,
        "sender_name": r.relawan.nama if r.relawan else r.sender_name,
        "sender_phone": r.sender_phone,
        "relawan_id": r.relawan_id,
        "cluster_id": r.cluster_id,
        "cluster_code": r.cluster.code if r.cluster else None,
        "cluster_title": r.cluster.title if r.cluster else None,
        "what": r.what,
        "where": r.where,
        "when": r.when,
        "who": r.who,
        "why": r.why,
        "how": r.how,
        "category": r.category,
        "topic": r.topic,
        "area_name": r.area_name,
        "latitude": r.latitude,
        "longitude": r.longitude,
        "urgency_level": r.urgency_level,
        "urgency_score": r.urgency_score,
        "urgency_keywords": r.urgency_keywords,
        "sentiment": r.sentiment,
        "is_hoax": r.is_hoax,
        "hoax_score": r.hoax_score,
        "hoax_reason": r.hoax_reason,
        "nlp_engine": r.nlp_engine,
        "status": r.status,
        "notes": r.notes,
    }


@router.get("")
def list_reports(
    search: Optional[str] = Query(default=None),
    category: Optional[str] = Query(default=None),
    hoax_filter: str = Query(default="all", description="all | valid | hoax"),
    status: Optional[str] = Query(default=None),
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=200, ge=1, le=500),
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    q = db.query(Report).options(joinedload(Report.relawan), joinedload(Report.cluster))
    if current_user.get("role") == "Relawan":
        q = q.filter(Report.relawan_id == current_user["id"])

    if category and category != "Semua":
        q = q.filter(Report.category == category)
    if hoax_filter == "valid":
        q = q.filter(Report.is_hoax.is_(False))
    elif hoax_filter == "hoax":
        q = q.filter(Report.is_hoax.is_(True))
    if status and status != "Semua":
        q = q.filter(Report.status == status)
    if search and search.strip():
        pattern = f"%{search.strip()}%"
        q = q.filter(
            or_(
                Report.code.ilike(pattern),
                Report.what.ilike(pattern),
                Report.where.ilike(pattern),
                Report.area_name.ilike(pattern),
                Report.category.ilike(pattern),
                Report.sender_name.ilike(pattern),
                Report.how.ilike(pattern),
            )
        )

    reports = q.order_by(Report.reported_at.desc(), Report.id.desc()).offset(skip).limit(limit).all()
    return [_serialize_report(r) for r in reports]


@router.post("", status_code=201)
def create_report(
    payload: ReportCreate,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    now = utc_now()
    combined = f"{payload.what}. Lokasi: {payload.where}. Waktu: {payload.when}. Penyebab: {payload.why}. Kondisi: {payload.how}."
    category = classify_category(combined, hint_category=payload.category or "")
    area_name, lat, lng = resolve_location(payload.where, combined)
    is_hoax, hoax_score, hoax_reason, _ = detect_hoax_and_noise(combined, why=payload.why, what=payload.what)
    urgency_level, urgency_score, urgency_kw, sentiment = assess_urgency_and_sentiment(combined, category)

    is_relawan = current_user.get("role") == "Relawan"
    report = Report(
        code=_next_report_code(db, now),
        reported_at=now,
        source="Web Relawan" if is_relawan else "Web Admin",
        sender_name=payload.sender_name or current_user.get("nama", "Operator"),
        sender_phone=payload.sender_phone or current_user.get("telepon", ""),
        relawan_id=current_user["id"] if is_relawan else None,
        raw_message=combined,
        what=payload.what,
        where=payload.where,
        when=payload.when,
        who=payload.who,
        why=payload.why,
        how=payload.how,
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
        status="Ditolak (Hoax)" if is_hoax else "Baru",
        notes=payload.notes,
    )
    db.add(report)
    db.flush()

    if not is_hoax:
        assign_or_create_cluster(db, report)

    db.commit()
    db.refresh(report)
    return _serialize_report(report)


@router.put("/{report_id}")
def update_report(
    report_id: int,
    payload: ReportUpdate,
    db: Session = Depends(get_db),
    _: dict = Depends(require_roles(["Admin", "Staf", "Pimpinan"])),
):
    report = db.query(Report).filter(Report.id == report_id).first()
    if not report:
        raise HTTPException(status_code=404, detail="Laporan tidak ditemukan.")

    for field in ("what", "where", "when", "who", "why", "how", "category", "status", "notes"):
        val = getattr(payload, field)
        if val is not None:
            setattr(report, field, val)

    if payload.is_hoax is not None:
        report.is_hoax = payload.is_hoax
        if payload.is_hoax:
            old_cluster = report.cluster
            report.cluster_id = None
            report.status = "Ditolak (Hoax)"
            db.flush()
            if old_cluster:
                recalculate_cluster_metrics(db, old_cluster)
        elif report.cluster_id is None:
            report.status = "Proses"
            assign_or_create_cluster(db, report)

    if payload.where is not None:
        area, lat, lng = resolve_location(report.where, report.what)
        report.area_name, report.latitude, report.longitude = area, lat, lng

    db.commit()
    db.refresh(report)
    return _serialize_report(report)


@router.delete("/{report_id}")
def delete_report(
    report_id: int,
    db: Session = Depends(get_db),
    _: dict = Depends(require_roles(["Admin"])),
):
    report = db.query(Report).filter(Report.id == report_id).first()
    if not report:
        raise HTTPException(status_code=404, detail="Laporan tidak ditemukan.")

    cluster = report.cluster
    db.delete(report)
    db.flush()

    if cluster:
        recalculate_cluster_metrics(db, cluster)

    db.commit()
    return {"message": "Laporan berhasil dihapus."}
