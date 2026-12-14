from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session, selectinload

from ..auth import require_roles
from ..database import get_db
from ..models import ActionLog, IncidentCluster
from ..schemas import IncidentUpdate

router = APIRouter(prefix="/api/incidents", tags=["Semantic Incident Clusters"])


def _serialize_cluster(c: IncidentCluster, include_children: bool = False) -> dict:
    data = {
        "id": c.id,
        "code": c.code,
        "title": c.title,
        "category": c.category,
        "location_summary": c.location_summary,
        "area_name": c.area_name,
        "latitude": c.latitude,
        "longitude": c.longitude,
        "severity": c.severity,
        "urgency_score": c.urgency_score,
        "status": c.status,
        "report_count": c.report_count,
        "summary": c.summary,
        "is_escalated": c.is_escalated,
        "escalation_reason": c.escalation_reason,
        "first_reported_at": c.first_reported_at.isoformat() if c.first_reported_at else None,
        "last_reported_at": c.last_reported_at.isoformat() if c.last_reported_at else None,
        "action_count": len(c.actions),
    }
    if include_children:
        data["reports"] = [
            {
                "id": r.id,
                "code": r.code,
                "reported_at": r.reported_at.isoformat() if r.reported_at else None,
                "source": r.source,
                "sender_name": r.sender_name,
                "what": r.what,
                "where": r.where,
                "when": r.when,
                "who": r.who,
                "why": r.why,
                "how": r.how,
                "urgency_level": r.urgency_level,
                "sentiment": r.sentiment,
                "status": r.status,
            }
            for r in sorted(c.reports, key=lambda x: x.reported_at or x.id, reverse=True)
        ]
        data["actions"] = [
            {
                "id": a.id,
                "action_time": a.action_time.isoformat() if a.action_time else None,
                "assigned_unit": a.assigned_unit,
                "description": a.description,
                "status": a.status,
                "message": a.message,
                "user_name": a.user.nama if a.user else "System",
            }
            for a in sorted(c.actions, key=lambda x: x.action_time or x.id, reverse=True)
        ]
    return data


@router.get("")
def list_incidents(
    category: Optional[str] = Query(default=None),
    status: Optional[str] = Query(default=None),
    escalated_only: bool = Query(default=False),
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=200, ge=1, le=500),
    db: Session = Depends(get_db),
    _: dict = Depends(require_roles(["Admin", "Staf", "Pimpinan"])),
):
    q = db.query(IncidentCluster).options(
        selectinload(IncidentCluster.reports),
        selectinload(IncidentCluster.actions).selectinload(ActionLog.user),
    )
    if category and category != "Semua":
        q = q.filter(IncidentCluster.category == category)
    if status and status != "Semua":
        q = q.filter(IncidentCluster.status == status)
    if escalated_only:
        q = q.filter(IncidentCluster.is_escalated.is_(True))

    clusters = (
        q.order_by(
            IncidentCluster.is_escalated.desc(),
            IncidentCluster.report_count.desc(),
            IncidentCluster.last_reported_at.desc(),
            IncidentCluster.id.desc(),
        )
        .offset(skip)
        .limit(limit)
        .all()
    )
    return [_serialize_cluster(c, include_children=True) for c in clusters]


@router.get("/{incident_id}")
def get_incident(
    incident_id: int,
    db: Session = Depends(get_db),
    _: dict = Depends(require_roles(["Admin", "Staf", "Pimpinan"])),
):
    cluster = db.query(IncidentCluster).filter(IncidentCluster.id == incident_id).first()
    if not cluster:
        raise HTTPException(status_code=404, detail="Klaster insiden tidak ditemukan.")
    return _serialize_cluster(cluster, include_children=True)


@router.patch("/{incident_id}")
def update_incident(
    incident_id: int,
    payload: IncidentUpdate,
    db: Session = Depends(get_db),
    _: dict = Depends(require_roles(["Admin", "Staf", "Pimpinan"])),
):
    cluster = db.query(IncidentCluster).filter(IncidentCluster.id == incident_id).first()
    if not cluster:
        raise HTTPException(status_code=404, detail="Klaster insiden tidak ditemukan.")

    if payload.status is not None:
        cluster.status = payload.status
        if payload.status == "Selesai":
            cluster.is_escalated = False
            for r in cluster.reports:
                r.status = "Selesai"
        elif payload.status == "Proses":
            for r in cluster.reports:
                if r.status == "Baru":
                    r.status = "Proses"
    if payload.severity is not None:
        cluster.severity = payload.severity
    if payload.title is not None:
        cluster.title = payload.title
    if payload.is_escalated is not None:
        cluster.is_escalated = payload.is_escalated
    if payload.escalation_reason is not None:
        cluster.escalation_reason = payload.escalation_reason

    db.commit()
    db.refresh(cluster)
    return _serialize_cluster(cluster, include_children=True)
