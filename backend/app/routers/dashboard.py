from collections import Counter, defaultdict
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from ..auth import get_current_user
from ..database import get_db
from ..models import ActionLog, IncidentCluster, MediaAnalysis, Report

router = APIRouter(prefix="/api/dashboard", tags=["Dashboard Intelligence"])


@router.get("/overview")
def get_dashboard_overview(
    db: Session = Depends(get_db),
    _: dict = Depends(get_current_user),
):
    reports = db.query(Report).order_by(Report.reported_at.desc()).all()
    clusters = db.query(IncidentCluster).order_by(IncidentCluster.urgency_score.desc(), IncidentCluster.report_count.desc()).all()
    actions = db.query(ActionLog).all()
    media_count = db.query(MediaAnalysis).count()

    valid_reports = [r for r in reports if not r.is_hoax]
    hoax_reports = [r for r in reports if r.is_hoax]

    open_clusters = [c for c in clusters if c.status != "Selesai"]
    resolved_clusters = [c for c in clusters if c.status == "Selesai"]
    escalated_clusters = [c for c in clusters if c.is_escalated and c.status != "Selesai"]

    redundancy_reduction = (
        round((1 - (len(clusters) / len(valid_reports))) * 100, 1) if valid_reports else 0.0
    )

    # Trend laporan per tanggal
    trend_map = defaultdict(lambda: {"date": "", "total": 0, "valid": 0, "hoax": 0})
    for r in reports:
        d_str = r.reported_at.strftime("%Y-%m-%d") if r.reported_at else "Unknown"
        trend_map[d_str]["date"] = d_str
        trend_map[d_str]["total"] += 1
        if r.is_hoax:
            trend_map[d_str]["hoax"] += 1
        else:
            trend_map[d_str]["valid"] += 1
    trend_series = sorted(trend_map.values(), key=lambda x: x["date"])

    # Distribusi kategori & peringkat area
    cat_counter = Counter(r.category for r in valid_reports)
    area_counter = Counter(r.area_name for r in valid_reports)
    sentiment_counter = Counter(r.sentiment for r in valid_reports)

    # Data titik peta sebaran insiden real-time
    map_points = [
        {
            "id": c.id,
            "code": c.code,
            "title": c.title,
            "category": c.category,
            "area_name": c.area_name,
            "location_summary": c.location_summary,
            "latitude": c.latitude,
            "longitude": c.longitude,
            "severity": c.severity,
            "urgency_score": c.urgency_score,
            "status": c.status,
            "report_count": c.report_count,
            "is_escalated": c.is_escalated,
            "escalation_reason": c.escalation_reason,
            "last_reported_at": c.last_reported_at.isoformat() if c.last_reported_at else None,
        }
        for c in clusters
        if c.latitude is not None and c.longitude is not None
    ]

    return {
        "kpis": {
            "total_reports": len(reports),
            "valid_reports": len(valid_reports),
            "active_incidents": len(open_clusters),
            "total_incidents": len(clusters),
            "escalated_incidents": len(escalated_clusters),
            "resolved_incidents": len(resolved_clusters),
            "hoax_filtered": len(hoax_reports),
            "redundancy_reduction_pct": redundancy_reduction,
            "total_actions": len(actions),
            "media_blurred_count": media_count,
        },
        "escalation_alerts": [
            {
                "id": c.id,
                "code": c.code,
                "title": c.title,
                "category": c.category,
                "area_name": c.area_name,
                "severity": c.severity,
                "report_count": c.report_count,
                "reason": c.escalation_reason or "Urgensi tinggi / lonjakan laporan",
                "last_reported_at": c.last_reported_at.isoformat() if c.last_reported_at else None,
            }
            for c in escalated_clusters[:6]
        ],
        "map_points": map_points,
        "trend_series": trend_series,
        "category_ranking": [{"category": k, "count": v} for k, v in cat_counter.most_common(8)],
        "area_ranking": [{"area": k, "count": v} for k, v in area_counter.most_common(8)],
        "sentiment_breakdown": [{"sentiment": k, "count": v} for k, v in sentiment_counter.most_common()],
        "recent_incidents": map_points[:6],
    }
