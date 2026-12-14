import hashlib
import hmac
import logging
import secrets
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, List

import jwt
from fastapi import Depends, Header, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from .config import get_settings
from .database import get_db
from .models import Relawan, User

logger = logging.getLogger(__name__)
settings = get_settings()
security_scheme = HTTPBearer(auto_error=False)


def hash_password(password: str) -> str:
    salt = secrets.token_hex(16)
    dk = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt.encode("utf-8"), 120_000)
    return f"pbkdf2_sha256${salt}${dk.hex()}"


def verify_password(password: str, stored_hash: str) -> bool:
    try:
        algo, salt, expected_hex = stored_hash.split("$", 2)
        if algo != "pbkdf2_sha256":
            return False
        dk = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt.encode("utf-8"), 120_000)
        return hmac.compare_digest(dk.hex(), expected_hex)
    except Exception:
        logger.warning("Stored password hash format is invalid.")
        return False


def create_access_token(payload: Dict[str, Any]) -> str:
    now = datetime.now(timezone.utc)
    exp = now + timedelta(minutes=settings.jwt_expire_minutes)
    token_data = {
        "iss": settings.app_name,
        "iat": now,
        "exp": exp,
        "sub": str(payload["id"]),
        "data": payload,
    }
    return jwt.encode(token_data, settings.jwt_secret, algorithm=settings.jwt_algorithm)


def decode_access_token(token: str) -> Dict[str, Any]:
    try:
        decoded = jwt.decode(token, settings.jwt_secret, algorithms=[settings.jwt_algorithm])
        return decoded["data"]
    except jwt.ExpiredSignatureError:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Sesi berakhir. Silakan login kembali.")
    except jwt.InvalidTokenError:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Token autentikasi tidak valid.")


def _verify_active_account(db: Session, token_user: Dict[str, Any]) -> Dict[str, Any]:
    user_id = token_user.get("id")
    role = token_user.get("role")
    if role == "Relawan":
        rel = db.query(Relawan).filter(Relawan.id == user_id, Relawan.status == "Aktif").first()
        if not rel:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Akun tidak aktif atau telah dihapus. Silakan login kembali.",
            )
        return {
            "id": rel.id,
            "nama": rel.nama,
            "role": "Relawan",
            "email": rel.email,
            "telepon": rel.telepon,
            "username": rel.username,
        }

    usr = db.query(User).filter(User.id == user_id, User.status == "Aktif").first()
    if not usr:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Akun tidak aktif atau telah dihapus. Silakan login kembali.",
        )
    return {
        "id": usr.id,
        "nama": usr.nama,
        "role": usr.level,
        "email": usr.email,
        "telepon": usr.telepon,
        "username": usr.username,
    }


def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(security_scheme),
    db: Session = Depends(get_db),
) -> Dict[str, Any]:
    if not credentials or not credentials.credentials:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Akses ditolak. Token tidak ditemukan.")
    token_user = decode_access_token(credentials.credentials)
    return _verify_active_account(db, token_user)


def require_roles(allowed_roles: List[str]):
    def _checker(current_user: Dict[str, Any] = Depends(get_current_user)) -> Dict[str, Any]:
        if current_user.get("role") not in allowed_roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Akses ditolak untuk peran '{current_user.get('role')}'.",
            )
        return current_user

    return _checker


def require_webhook_or_operator(
    credentials: HTTPAuthorizationCredentials | None = Depends(security_scheme),
    x_webhook_secret: str | None = Header(default=None, alias="X-Webhook-Secret"),
    db: Session = Depends(get_db),
) -> Dict[str, Any]:
    """Izinkan akses webhook WhatsApp melalui X-Webhook-Secret valid atau JWT operator aktif."""
    current_settings = get_settings()
    if current_settings.wa_webhook_secret and x_webhook_secret:
        if hmac.compare_digest(x_webhook_secret, current_settings.wa_webhook_secret):
            return {"id": "WEBHOOK", "role": "Webhook"}
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Webhook secret tidak valid.",
        )

    if credentials and credentials.credentials:
        user = _verify_active_account(db, decode_access_token(credentials.credentials))
        if user.get("role") not in ("Admin", "Staf", "Pimpinan"):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Akses ditolak untuk peran '{user.get('role')}'.",
            )
        return user

    raise HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Autentikasi webhook gagal. Sertakan X-Webhook-Secret atau Bearer token operator.",
    )
