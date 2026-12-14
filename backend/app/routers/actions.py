from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session, joinedload

from ..auth import require_roles
from ..database import get_db, utc_now
from ..models import ActionLog, IncidentCluster, Report
from ..schemas import ActionCreate, ActionUpdate

router = APIRouter(prefix="/api/actions", tags=["Field Actions (Tindakan)"])


def _serialize_action(a: ActionLog) -> dict:
    return {
        "id": a.id,
        "incident_id": a.incident_id,
        "incident_code": a.incident.code if a.incident else None,
        "incident_title": a.incident.title if a.incident else None,
        "report_id": a.report_id,
        "report_code": a.report.code if a.report else None,
        "user_id": a.user_id,
        "user_name": a.user.nama if a.user else "Operator",
        "action_time": a.action_time.isoformat() if a.action_time else None,
        "assigned_unit": a.assigned_unit,
        "description": a.description,
        "status": a.status,
        "message": a.message,
    }


@router.get("")
def list_actions(
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=200, ge=1, le=500),
    db: Session = Depends(get_db),
    _: dict = Depends(require_roles(["Admin", "Staf", "Pimpinan"])),
):
    actions = (
        db.query(ActionLog)
        .options(joinedload(ActionLog.incident), joinedload(ActionLog.report), joinedload(ActionLog.user))
        .order_by(ActionLog.action_time.desc(), ActionLog.id.desc())
        .offset(skip)
        .limit(limit)
        .all()
    )
    return [_serialize_action(a) for a in actions]


@router.post("", status_code=201)
def create_action(
    payload: ActionCreate,
    db: Session = Depends(get_db),
    current_user: dict = Depends(require_roles(["Admin", "Staf", "Pimpinan"])),
):
    incident = None
    if payload.incident_id is not None:
        incident = db.query(IncidentCluster).filter(IncidentCluster.id == payload.incident_id).first()
        if not incident:
            raise HTTPException(status_code=404, detail="Klaster insiden tidak ditemukan.")

    report = None
    if payload.report_id is not None:
        report = db.query(Report).filter(Report.id == payload.report_id).first()

    action = ActionLog(
        incident_id=incident.id if incident else (report.cluster_id if report else None),
        report_id=report.id if report else None,
        user_id=current_user["id"],
        action_time=utc_now(),
        assigned_unit=payload.assigned_unit,
        description=payload.description,
        status=payload.status,
        message=payload.message,
    )
    db.add(action)

    # Sinkronkan status klaster insiden secara otomatis
    target_incident = incident or (report.cluster if report else None)
    if target_incident:
        if payload.status == "Selesai":
            target_incident.status = "Selesai"
            target_incident.is_escalated = False
            for r in target_incident.reports:
                r.status = "Selesai"
        elif target_incident.status in ("Baru", "Eskalasi"):
            target_incident.status = "Proses"
            for r in target_incident.reports:
                if r.status == "Baru":
                    r.status = "Proses"

    db.commit()
    db.refresh(action)
    return _serialize_action(action)


@router.put("/{action_id}")
def update_action(
    action_id: int,
    payload: ActionUpdate,
    db: Session = Depends(get_db),
    _: dict = Depends(require_roles(["Admin", "Staf", "Pimpinan"])),
):
    action = db.query(ActionLog).filter(ActionLog.id == action_id).first()
    if not action:
        raise HTTPException(status_code=404, detail="Tindakan tidak ditemukan.")

    for field in ("assigned_unit", "description", "status", "message"):
        val = getattr(payload, field)
        if val is not None:
            setattr(action, field, val)

    if action.incident and payload.status is not None:
        if payload.status == "Selesai":
            action.incident.status = "Selesai"
            action.incident.is_escalated = False
            for r in action.incident.reports:
                r.status = "Selesai"
        elif payload.status in ("Berjalan", "Dijadwalkan") and action.incident.status == "Selesai":
            other_done = any(a.id != action.id and a.status == "Selesai" for a in action.incident.actions)
            if not other_done:
                action.incident.status = "Proses"
                for r in action.incident.reports:
                    if r.status == "Selesai":
                        r.status = "Proses"

    db.commit()
    db.refresh(action)
    return _serialize_action(action)


@router.delete("/{action_id}")
def delete_action(
    action_id: int,
    db: Session = Depends(get_db),
    _: dict = Depends(require_roles(["Admin"])),
):
    action = db.query(ActionLog).filter(ActionLog.id == action_id).first()
    if not action:
        raise HTTPException(status_code=404, detail="Tindakan tidak ditemukan.")
    db.delete(action)
    db.commit()
    return {"message": "Tindakan berhasil dihapus."}
