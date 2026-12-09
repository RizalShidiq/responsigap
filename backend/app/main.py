from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from .config import BASE_DIR, get_settings
from .database import Base, SessionLocal, engine
from .routers import actions, auth, chatbot, cv, dashboard, incidents, management, reports, webhook
from .seed import seed_initial_data

settings = get_settings()


@asynccontextmanager
async def lifespan(_app: FastAPI):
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

uploads_dir = BASE_DIR / "uploads"
uploads_dir.mkdir(parents=True, exist_ok=True)
app.mount("/uploads", StaticFiles(directory=str(uploads_dir)), name="uploads")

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
def health_check():
    return {
        "status": "ok",
        "app": settings.app_name,
        "ai_mode": "hybrid-gemini" if settings.gemini_key_list else "hybrid-local",
        "database": "sqlite" if settings.database_url.startswith("sqlite") else "postgresql",
    }
