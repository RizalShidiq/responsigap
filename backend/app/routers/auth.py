from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from ..auth import create_access_token, get_current_user, verify_password
from ..database import get_db
from ..models import Relawan, User
from ..rate_limit import rate_limit
from ..schemas import LoginRequest, LoginResponse, UserProfile

router = APIRouter(prefix="/api/auth", tags=["Authentication"])


@router.post("/login", response_model=LoginResponse, dependencies=[Depends(rate_limit("auth_login", limit=15, window_seconds=60))])
def login(payload: LoginRequest, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.username == payload.username, User.status == "Aktif").first()
    if user and verify_password(payload.password, user.password_hash):
        profile = UserProfile(
            id=user.id,
            nama=user.nama,
            role=user.level,
            email=user.email,
            telepon=user.telepon,
            username=user.username,
        )
        token = create_access_token(profile.model_dump())
        return LoginResponse(token=token, user=profile)

    relawan = db.query(Relawan).filter(Relawan.username == payload.username, Relawan.status == "Aktif").first()
    if relawan and verify_password(payload.password, relawan.password_hash):
        profile = UserProfile(
            id=relawan.id,
            nama=relawan.nama,
            role="Relawan",
            email=relawan.email,
            telepon=relawan.telepon,
            username=relawan.username,
        )
        token = create_access_token(profile.model_dump())
        return LoginResponse(token=token, user=profile)

    raise HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Username atau password salah, atau akun tidak aktif.",
    )


@router.get("/me", response_model=UserProfile)
def get_me(current_user: dict = Depends(get_current_user)):
    return UserProfile(**current_user)
