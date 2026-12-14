import json
import uuid
from pathlib import Path
from typing import Optional

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from fastapi.concurrency import run_in_threadpool
from sqlalchemy.orm import Session

from ..auth import require_roles
from ..database import get_db
from ..models import MediaAnalysis
from ..rate_limit import rate_limit
from ..services.cv_service import UPLOAD_INPUT_DIR, analyze_image_privacy

router = APIRouter(prefix="/api/cv", tags=["Privacy-by-Design Crowd Analytics"])

ALLOWED_IMAGE_EXTS = {".jpg", ".jpeg", ".png", ".webp", ".bmp"}
ALLOWED_IMAGE_MIMES = {"image/jpeg", "image/png", "image/webp", "image/bmp"}
MAX_IMAGE_BYTES = 15 * 1024 * 1024
UPLOAD_CHUNK_BYTES = 1024 * 1024


@router.post("/analyze-image", dependencies=[Depends(rate_limit("cv_analyze", limit=15, window_seconds=60))])
async def analyze_uploaded_image(
    file: UploadFile = File(...),
    blur_faces: bool = Form(default=True),
    incident_id: Optional[int] = Form(default=None),
    db: Session = Depends(get_db),
    _: dict = Depends(require_roles(["Admin", "Staf", "Pimpinan"])),
):
    ext = Path(file.filename or "image.jpg").suffix.lower()
    if ext not in ALLOWED_IMAGE_EXTS:
        raise HTTPException(status_code=400, detail="Format file harus gambar (JPG, PNG, WEBP, BMP).")
    if file.content_type and file.content_type.lower() not in ALLOWED_IMAGE_MIMES:
        raise HTTPException(status_code=400, detail="Tipe MIME gambar tidak didukung.")

    stem = f"{uuid.uuid4().hex[:10]}"
    saved_name = f"{stem}{ext}"
    input_path = UPLOAD_INPUT_DIR / saved_name

    # Baca berkas secara bertahap agar payload raksasa ditolak sebelum memenuhi RAM
    total_size = 0
    try:
        with open(input_path, "wb") as out_f:
            while True:
                chunk = await file.read(UPLOAD_CHUNK_BYTES)
                if not chunk:
                    break
                total_size += len(chunk)
                if total_size > MAX_IMAGE_BYTES:
                    raise HTTPException(status_code=413, detail="Ukuran gambar maksimal 15 MB.")
                out_f.write(chunk)

        if total_size == 0:
            raise HTTPException(status_code=400, detail="File gambar kosong.")

        result = await run_in_threadpool(analyze_image_privacy, input_path, stem, blur_faces)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    finally:
        # Privacy-by-Design: hapus foto mentah segera setelah diproses agar wajah asli tidak tersimpan/terekspos
        input_path.unlink(missing_ok=True)

    record = MediaAnalysis(
        original_filename=file.filename or saved_name,
        original_url="",
        processed_url=result["processed_url"],
        csv_url=result["csv_url"],
        persons_detected=result["persons_detected"],
        faces_blurred=result["faces_blurred"],
        processing_ms=result["processing_ms"],
        summary_json=json.dumps(result["summary"], ensure_ascii=False),
        incident_id=incident_id,
    )
    db.add(record)
    db.commit()
    db.refresh(record)

    return {
        "id": record.id,
        "created_at": record.created_at.isoformat() if record.created_at else None,
        "original_filename": record.original_filename,
        "original_url": record.original_url,
        "processed_url": record.processed_url,
        "csv_url": record.csv_url,
        "persons_detected": record.persons_detected,
        "faces_blurred": record.faces_blurred,
        "processing_ms": record.processing_ms,
        "incident_id": record.incident_id,
        "summary": result["summary"],
    }


@router.get("/history")
def list_cv_history(
    db: Session = Depends(get_db),
    _: dict = Depends(require_roles(["Admin", "Staf", "Pimpinan"])),
):
    items = db.query(MediaAnalysis).order_by(MediaAnalysis.created_at.desc(), MediaAnalysis.id.desc()).limit(20).all()
    return [
        {
            "id": m.id,
            "created_at": m.created_at.isoformat() if m.created_at else None,
            "original_filename": m.original_filename,
            "original_url": m.original_url,
            "processed_url": m.processed_url,
            "csv_url": m.csv_url,
            "persons_detected": m.persons_detected,
            "faces_blurred": m.faces_blurred,
            "processing_ms": m.processing_ms,
            "incident_id": m.incident_id,
            "summary": json.loads(m.summary_json or "[]"),
        }
        for m in items
    ]
