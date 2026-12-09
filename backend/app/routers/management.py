from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from ..auth import hash_password, require_roles
from ..database import get_db
from ..models import Relawan, User
from ..schemas import RelawanCreate, RelawanUpdate, UserCreate, UserUpdate

router = APIRouter(prefix="/api", tags=["Users & Relawan Management"])


# --- USERS ---
@router.get("/users")
def list_users(
    db: Session = Depends(get_db),
    _: dict = Depends(require_roles(["Admin", "Staf", "Pimpinan"])),
):
    users = db.query(User).order_by(User.id.asc()).all()
    return [
        {
            "id": u.id,
            "nama": u.nama,
            "level": u.level,
            "email": u.email,
            "telepon": u.telepon,
            "username": u.username,
            "status": u.status,
            "keterangan": u.keterangan,
        }
        for u in users
    ]


@router.post("/users", status_code=201)
def create_user(
    payload: UserCreate,
    db: Session = Depends(get_db),
    _: dict = Depends(require_roles(["Admin"])),
):
    if db.query(User).filter(User.username == payload.username).first():
        raise HTTPException(status_code=409, detail="Username sudah digunakan.")

    last = db.query(User.id).order_by(User.id.desc()).first()
    next_num = int(last[0][3:]) + 1 if last and last[0].startswith("USR") else 1
    user = User(
        id=f"USR{next_num:02d}",
        nama=payload.nama,
        level=payload.level,
        email=payload.email,
        telepon=payload.telepon,
        username=payload.username,
        password_hash=hash_password(payload.password),
        status=payload.status,
        keterangan=payload.keterangan,
    )
    db.add(user)
    db.commit()
    return {"id": user.id, "nama": user.nama, "level": user.level, "username": user.username, "status": user.status}


@router.put("/users/{user_id}")
def update_user(
    user_id: str,
    payload: UserUpdate,
    db: Session = Depends(get_db),
    _: dict = Depends(require_roles(["Admin"])),
):
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User tidak ditemukan.")
    for field in ("nama", "level", "email", "telepon", "username", "status", "keterangan"):
        val = getattr(payload, field)
        if val is not None:
            setattr(user, field, val)
    if payload.password:
        user.password_hash = hash_password(payload.password)
    db.commit()
    return {"message": "User berhasil diperbarui."}


@router.delete("/users/{user_id}")
def delete_user(
    user_id: str,
    db: Session = Depends(get_db),
    current_user: dict = Depends(require_roles(["Admin"])),
):
    if user_id == current_user["id"]:
        raise HTTPException(status_code=400, detail="Tidak dapat menghapus akun yang sedang aktif.")
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User tidak ditemukan.")
    db.delete(user)
    db.commit()
    return {"message": "User berhasil dihapus."}


# --- RELAWAN ---
@router.get("/relawan")
def list_relawan(
    db: Session = Depends(get_db),
    _: dict = Depends(require_roles(["Admin", "Staf", "Pimpinan"])),
):
    items = db.query(Relawan).order_by(Relawan.id.asc()).all()
    return [
        {
            "id": r.id,
            "nik": r.nik,
            "nama": r.nama,
            "tanggal_lahir": r.tanggal_lahir,
            "jenis_kelamin": r.jenis_kelamin,
            "alamat": r.alamat,
            "telepon": r.telepon,
            "email": r.email,
            "username": r.username,
            "status": r.status,
            "keterangan": r.keterangan,
        }
        for r in items
    ]


@router.post("/relawan", status_code=201)
def create_relawan(
    payload: RelawanCreate,
    db: Session = Depends(get_db),
    _: dict = Depends(require_roles(["Admin"])),
):
    if db.query(Relawan).filter(Relawan.username == payload.username).first():
        raise HTTPException(status_code=409, detail="Username relawan sudah digunakan.")

    prefix = f"RLA{datetime.utcnow().strftime('%y%m')}"
    last = db.query(Relawan.id).filter(Relawan.id.like(f"{prefix}%")).order_by(Relawan.id.desc()).first()
    seq = int(last[0][-3:]) + 1 if last else 1
    rel = Relawan(
        id=f"{prefix}{seq:03d}",
        nik=payload.nik,
        nama=payload.nama,
        tanggal_lahir=payload.tanggal_lahir,
        jenis_kelamin=payload.jenis_kelamin,
        alamat=payload.alamat,
        telepon=payload.telepon,
        email=payload.email,
        username=payload.username,
        password_hash=hash_password(payload.password),
        status=payload.status,
        keterangan=payload.keterangan,
    )
    db.add(rel)
    db.commit()
    return {"id": rel.id, "nama": rel.nama, "username": rel.username, "status": rel.status}


@router.put("/relawan/{relawan_id}")
def update_relawan(
    relawan_id: str,
    payload: RelawanUpdate,
    db: Session = Depends(get_db),
    _: dict = Depends(require_roles(["Admin"])),
):
    rel = db.query(Relawan).filter(Relawan.id == relawan_id).first()
    if not rel:
        raise HTTPException(status_code=404, detail="Relawan tidak ditemukan.")
    for field in ("nik", "nama", "tanggal_lahir", "jenis_kelamin", "alamat", "telepon", "email", "username", "status", "keterangan"):
        val = getattr(payload, field)
        if val is not None:
            setattr(rel, field, val)
    if payload.password:
        rel.password_hash = hash_password(payload.password)
    db.commit()
    return {"message": "Data relawan berhasil diperbarui."}


@router.delete("/relawan/{relawan_id}")
def delete_relawan(
    relawan_id: str,
    db: Session = Depends(get_db),
    _: dict = Depends(require_roles(["Admin"])),
):
    rel = db.query(Relawan).filter(Relawan.id == relawan_id).first()
    if not rel:
        raise HTTPException(status_code=404, detail="Relawan tidak ditemukan.")
    db.delete(rel)
    db.commit()
    return {"message": "Relawan berhasil dihapus."}
