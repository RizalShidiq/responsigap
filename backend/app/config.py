import os
from functools import lru_cache
from pathlib import Path
from typing import List
from pydantic_settings import BaseSettings, SettingsConfigDict

BASE_DIR = Path(__file__).resolve().parent.parent
PROJECT_ROOT = BASE_DIR.parent
IS_VERCEL = bool(os.getenv("VERCEL"))
UPLOADS_DIR = Path("/tmp/responsigap_uploads") if IS_VERCEL else (BASE_DIR / "uploads")
DEFAULT_SQLITE_PATH = Path("/tmp/responsigap.db") if IS_VERCEL else (BASE_DIR / "responsigap.db")


class Settings(BaseSettings):
    app_name: str = "ResponSIGAP"
    app_env: str = "development"
    database_url: str = f"sqlite:///{DEFAULT_SQLITE_PATH.as_posix()}"

    jwt_secret: str = "responsigap-dev-secret-change-in-production"
    jwt_algorithm: str = "HS256"
    jwt_expire_minutes: int = 480

    gemini_api_keys: str = ""
    gemini_model: str = "gemini-2.0-flash"

    wa_gateway_url: str = "https://api.fonnte.com/send"
    wa_gateway_token: str = ""
    wa_webhook_secret: str = ""
    wa_auto_reply: bool = False

    cluster_similarity_threshold: float = 0.36
    cluster_time_window_days: int = 0
    rate_limit_enabled: bool = True
    cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173,http://localhost:3000"

    model_config = SettingsConfigDict(
        env_file=(str(PROJECT_ROOT / ".env"), str(BASE_DIR / ".env")),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    @property
    def gemini_key_list(self) -> List[str]:
        return [k.strip() for k in self.gemini_api_keys.split(",") if k.strip()]

    @property
    def cors_origin_list(self) -> List[str]:
        origins = [o.strip() for o in self.cors_origins.split(",") if o.strip()]
        for env_var in ("VERCEL_URL", "VERCEL_BRANCH_URL", "VERCEL_PROJECT_PRODUCTION_URL"):
            host = os.getenv(env_var, "").strip()
            if host:
                origin = host if host.startswith(("http://", "https://")) else f"https://{host}"
                if origin not in origins:
                    origins.append(origin)
        return origins


@lru_cache
def get_settings() -> Settings:
    return Settings()
