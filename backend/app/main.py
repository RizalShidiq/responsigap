import logging
from contextlib import asynccontextmanager
from fastapi import Depends, FastAPI, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from sqlalchemy import text
from sqlalchemy.orm import Session

from .config import BASE_DIR, get_settings
from .database import Base, SessionLocal, engine, get_db
from .routers import actions, auth, chatbot, cv, dashboard, incidents, management, reports, webhook
from .seed import seed_initial_data

logger = logging.getLogger(__name__)
settings = get_settings()


@asynccontextmanager
async def lifespan(_app: FastAPI):
    current_settings = get_settings()
    if current_settings.app_env.lower() == "production" and current_settings.jwt_secret in (
        "",
        "responsigap-dev-secret-change-in-production",
        "change-me-in-prod",
    ):
        raise RuntimeError("JWT_SECRET wajib diganti dengan kunci kuat pada lingkungan production.")
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        seed_initial_data(db)
    finally:
        db.close()
    yield


app = FastAPI(
    title="ResponSIGAP Intelligence Platform API",
    description=(
        "Platform Intelijen Laporan Warga Berbasis AI untuk Tata Kelola Publik yang Responsif "
        "(5W+1H Extraction, Semantic Clustering, Hoax Filter, Analytics Chatbot, Privacy-by-Design Auto-Blur)."
    ),
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
    allow_headers=["*"],
)

cv_outputs_dir = BASE_DIR / "uploads" / "cv_outputs"
cv_outputs_dir.mkdir(parents=True, exist_ok=True)
app.mount("/uploads/cv_outputs", StaticFiles(directory=str(cv_outputs_dir)), name="cv_outputs")

app.include_router(auth.router)
app.include_router(dashboard.router)
app.include_router(webhook.router)
app.include_router(incidents.router)
app.include_router(reports.router)
app.include_router(actions.router)
app.include_router(management.router)
app.include_router(chatbot.router)
app.include_router(cv.router)


@app.get("/api/health")
def health_check(db: Session = Depends(get_db)):
    try:
        db.execute(text("SELECT 1"))
    except Exception:
        logger.exception("Database health probe failed.")
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Database tidak dapat dijangkau.",
        )
    return {
        "status": "ok",
        "app": settings.app_name,
        "ai_mode": "hybrid-gemini" if settings.gemini_key_list else "hybrid-local",
        "database": "sqlite" if settings.database_url.startswith("sqlite") else "postgresql",
        "db_reachable": True,
    }
