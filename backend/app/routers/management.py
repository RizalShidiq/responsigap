from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from ..auth import hash_password, require_roles
from ..database import get_db, utc_now
from ..models import Relawan, User
from ..schemas import RelawanCreate, RelawanUpdate, UserCreate, UserUpdate

router = APIRouter(prefix="/api", tags=["Users & Relawan Management"])


def _is_username_taken(db: Session, username: str, exclude_user_id: str | None = None, exclude_relawan_id: str | None = None) -> bool:
    u_q = db.query(User).filter(User.username == username)
    if exclude_user_id:
        u_q = u_q.filter(User.id != exclude_user_id)
    if u_q.first():
        return True

    r_q = db.query(Relawan).filter(Relawan.username == username)
    if exclude_relawan_id:
        r_q = r_q.filter(Relawan.id != exclude_relawan_id)
    return r_q.first() is not None


def _next_user_id(db: Session) -> str:
    ids = db.query(User.id).all()
    max_num = max(
        (int(uid[3:]) for (uid,) in ids if uid and uid.startswith("USR") and uid[3:].isdigit()),
        default=0,
    )
    return f"USR{max_num + 1:02d}"


def _next_relawan_id(db: Session) -> str:
    prefix = f"RLA{utc_now().strftime('%y%m')}"
    ids = db.query(Relawan.id).filter(Relawan.id.like(f"{prefix}%")).all()
    max_seq = max(
        (int(rid[len(prefix):]) for (rid,) in ids if rid and rid.startswith(prefix) and rid[len(prefix):].isdigit()),
        default=0,
    )
    return f"{prefix}{max_seq + 1:03d}"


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
    if _is_username_taken(db, payload.username):
        raise HTTPException(status_code=409, detail="Username sudah digunakan.")

    user = User(
        id=_next_user_id(db),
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
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=409, detail="Username atau ID user sudah digunakan.")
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
    if payload.username is not None and payload.username != user.username:
        if _is_username_taken(db, payload.username, exclude_user_id=user.id):
            raise HTTPException(status_code=409, detail="Username sudah digunakan.")
    for field in ("nama", "level", "email", "telepon", "username", "status", "keterangan"):
        val = getattr(payload, field)
        if val is not None:
            setattr(user, field, val)
    if payload.password:
        user.password_hash = hash_password(payload.password)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=409, detail="Username sudah digunakan.")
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
    if _is_username_taken(db, payload.username):
        raise HTTPException(status_code=409, detail="Username relawan sudah digunakan.")

    rel = Relawan(
        id=_next_relawan_id(db),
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
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=409, detail="Username atau ID relawan sudah digunakan.")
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
    if payload.username is not None and payload.username != rel.username:
        if _is_username_taken(db, payload.username, exclude_relawan_id=rel.id):
            raise HTTPException(status_code=409, detail="Username relawan sudah digunakan.")
    for field in ("nik", "nama", "tanggal_lahir", "jenis_kelamin", "alamat", "telepon", "email", "username", "status", "keterangan"):
        val = getattr(payload, field)
        if val is not None:
            setattr(rel, field, val)
    if payload.password:
        rel.password_hash = hash_password(payload.password)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=409, detail="Username relawan sudah digunakan.")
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
