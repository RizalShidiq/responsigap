import logging
from datetime import datetime
from typing import Any, Dict

import httpx
from fastapi import APIRouter, Depends, Header, Query
from sqlalchemy.orm import Session

from ..auth import require_roles, require_webhook_or_operator
from ..config import get_settings
from ..database import get_db, utc_now
from ..models import Report, WhatsAppLog
from ..rate_limit import rate_limit
from ..schemas import WhatsAppWebhookRequest
from ..services.clustering_service import assign_or_create_cluster
from ..services.nlp_service import analyze_message_hybrid, build_whatsapp_reply

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/webhook", tags=["WhatsApp Ingestion"])
settings = get_settings()


def _next_report_code(db: Session, dt: datetime) -> str:
    prefix = f"LPR{dt.strftime('%y%m')}"
    codes = db.query(Report.code).filter(Report.code.like(f"{prefix}%")).all()
    max_seq = 0
    for (code,) in codes:
        suffix = code[len(prefix):] if code and code.startswith(prefix) else ""
        if suffix.isdigit():
            max_seq = max(max_seq, int(suffix))
    return f"{prefix}{max_seq + 1:03d}"


async def _send_wa_gateway(phone: str, reply_text: str) -> bool:
    if not settings.wa_auto_reply or not settings.wa_gateway_token or not phone:
        return False
    try:
        async with httpx.AsyncClient(timeout=8.0) as client:
            resp = await client.post(
                settings.wa_gateway_url,
                headers={"Authorization": settings.wa_gateway_token},
                data={"target": phone, "message": reply_text},
            )
            return resp.status_code == 200
    except Exception as exc:
        logger.warning("WhatsApp gateway delivery failed: %s", exc.__class__.__name__)
        return False


@router.post("/whatsapp", dependencies=[Depends(rate_limit("wa_webhook", limit=60, window_seconds=60))])
async def ingest_whatsapp_message(
    payload: WhatsAppWebhookRequest,
    idempotency_key: str | None = Header(default=None, alias="Idempotency-Key"),
    db: Session = Depends(get_db),
    _: dict = Depends(require_webhook_or_operator),
) -> Dict[str, Any]:
    """
    Ingestion Layer:
    Menerima webhook WhatsApp (Fonnte/WABA atau Simulator UI) -> Idempotency Check -> Ekstraksi 5W+1H ->
    Filter Hoax -> Geocoding -> Semantic Clustering -> Auto-Reply.
    """
    ext_msg_id = (payload.message_id or idempotency_key or "").strip() or None
    if ext_msg_id:
        existing_log = db.query(WhatsAppLog).filter(WhatsAppLog.external_message_id == ext_msg_id).first()
        if existing_log:
            rep = existing_log.report
            clu = rep.cluster if rep else None
            return {
                "wa_log_id": existing_log.id,
                "status": existing_log.status,
                "reply": existing_log.ai_reply,
                "gateway_sent": False,
                "idempotent_replay": True,
                "analysis": None,
                "report": {
                    "id": rep.id,
                    "code": rep.code,
                    "status": rep.status,
                }
                if rep
                else None,
                "cluster": {
                    "id": clu.id,
                    "code": clu.code,
                    "title": clu.title,
                    "report_count": clu.report_count,
                    "severity": clu.severity,
                    "is_escalated": clu.is_escalated,
                    "similarity_score": 1.0,
                    "is_new_cluster": False,
                }
                if clu
                else None,
            }

    analysis = await analyze_message_hybrid(
        message=payload.message,
        sender_name=payload.name,
        sender_phone=payload.sender,
    )

    now = utc_now()
    report_obj = None
    cluster_obj = None
    similarity_score = 0.0
    is_new_cluster = False

    if analysis["is_valid"] or analysis["is_hoax"]:
        d = analysis["data"]
        report_obj = Report(
            code=_next_report_code(db, now),
            reported_at=now,
            source="WhatsApp",
            sender_name=payload.name,
            sender_phone=payload.sender,
            raw_message=payload.message,
            what=d["what"],
            where=d["where"],
            when=d["when"],
            who=d["who"],
            why=d["why"],
            how=d["how"],
            category=analysis["category"],
            topic=analysis["topic"],
            area_name=analysis["area_name"],
            latitude=analysis["latitude"],
            longitude=analysis["longitude"],
            urgency_level=analysis["urgency_level"],
            urgency_score=analysis["urgency_score"],
            urgency_keywords=analysis["urgency_keywords"],
            sentiment=analysis["sentiment"],
            is_hoax=analysis["is_hoax"],
            hoax_score=analysis["hoax_score"],
            hoax_reason=analysis["hoax_reason"],
            nlp_engine=analysis["nlp_engine"],
            status="Ditolak (Hoax)" if analysis["is_hoax"] else "Baru",
            notes="Via WhatsApp Webhook",
            media_url=payload.media_url,
        )
        db.add(report_obj)
        db.flush()

        if not analysis["is_hoax"]:
            cluster_obj, similarity_score, is_new_cluster = assign_or_create_cluster(db, report_obj)

    reply_text = build_whatsapp_reply(
        sender_name=payload.name,
        analysis=analysis,
        cluster_code=cluster_obj.code if cluster_obj else "",
        report_count=cluster_obj.report_count if cluster_obj else 1,
    )

    wa_status = (
        "Hoax/Noise"
        if (analysis["is_hoax"] or analysis["is_noise"])
        else ("Diproses" if analysis["is_valid"] else "Perlu Lengkapi")
    )

    wa_log = WhatsAppLog(
        external_message_id=ext_msg_id,
        received_at=now,
        sender_name=payload.name,
        sender_phone=payload.sender,
        message=payload.message,
        media_url=payload.media_url,
        is_valid_report=analysis["is_valid"] and not analysis["is_hoax"],
        is_hoax=analysis["is_hoax"],
        ai_reply=reply_text,
        report_id=report_obj.id if report_obj else None,
        status=wa_status,
    )
    db.add(wa_log)
    db.commit()

    gateway_sent = False
    if not payload.simulate:
        gateway_sent = await _send_wa_gateway(payload.sender, reply_text)

    return {
        "wa_log_id": wa_log.id,
        "status": wa_status,
        "reply": reply_text,
        "gateway_sent": gateway_sent,
        "idempotent_replay": False,
        "analysis": analysis,
        "report": {
            "id": report_obj.id,
            "code": report_obj.code,
            "status": report_obj.status,
        }
        if report_obj
        else None,
        "cluster": {
            "id": cluster_obj.id,
            "code": cluster_obj.code,
            "title": cluster_obj.title,
            "report_count": cluster_obj.report_count,
            "severity": cluster_obj.severity,
            "is_escalated": cluster_obj.is_escalated,
            "similarity_score": similarity_score,
            "is_new_cluster": is_new_cluster,
        }
        if cluster_obj
        else None,
    }


@router.get("/whatsapp/logs")
def list_whatsapp_logs(
    limit: int = Query(default=40, ge=1, le=200),
    db: Session = Depends(get_db),
    _: dict = Depends(require_roles(["Admin", "Staf", "Pimpinan"])),
):
    logs = db.query(WhatsAppLog).order_by(WhatsAppLog.received_at.desc(), WhatsAppLog.id.desc()).limit(limit).all()
    return [
        {
            "id": log.id,
            "received_at": log.received_at.isoformat() if log.received_at else None,
            "sender_name": log.sender_name,
            "sender_phone": log.sender_phone,
            "message": log.message,
            "is_valid_report": log.is_valid_report,
            "is_hoax": log.is_hoax,
            "ai_reply": log.ai_reply,
            "report_id": log.report_id,
            "status": log.status,
        }
        for log in logs
    ]
