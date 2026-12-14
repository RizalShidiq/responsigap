from functools import lru_cache
from pathlib import Path
from typing import List
from pydantic_settings import BaseSettings, SettingsConfigDict

BASE_DIR = Path(__file__).resolve().parent.parent
PROJECT_ROOT = BASE_DIR.parent


class Settings(BaseSettings):
    app_name: str = "ResponSIGAP"
    app_env: str = "development"
    database_url: str = f"sqlite:///{(BASE_DIR / 'responsigap.db').as_posix()}"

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
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()
