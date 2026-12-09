import json
import uuid
from pathlib import Path
from typing import Optional

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from sqlalchemy.orm import Session

from ..auth import get_current_user
from ..database import get_db
from ..models import MediaAnalysis
from ..services.cv_service import UPLOAD_INPUT_DIR, analyze_image_privacy

router = APIRouter(prefix="/api/cv", tags=["Privacy-by-Design Crowd Analytics"])

ALLOWED_IMAGE_EXTS = {".jpg", ".jpeg", ".png", ".webp", ".bmp"}


@router.post("/analyze-image")
async def analyze_uploaded_image(
    file: UploadFile = File(...),
    blur_faces: bool = Form(default=True),
    incident_id: Optional[int] = Form(default=None),
    db: Session = Depends(get_db),
    _: dict = Depends(get_current_user),
):
    ext = Path(file.filename or "image.jpg").suffix.lower()
    if ext not in ALLOWED_IMAGE_EXTS:
        raise HTTPException(status_code=400, detail="Format file harus gambar (JPG, PNG, WEBP, BMP).")

    stem = f"{uuid.uuid4().hex[:10]}"
    saved_name = f"{stem}{ext}"
    input_path = UPLOAD_INPUT_DIR / saved_name

    content = await file.read()
    if len(content) > 15 * 1024 * 1024:
        raise HTTPException(status_code=413, detail="Ukuran gambar maksimal 15 MB.")
    input_path.write_bytes(content)

    try:
        result = analyze_image_privacy(input_path, stem, blur_faces=blur_faces)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))

    record = MediaAnalysis(
        original_filename=file.filename or saved_name,
        original_url=f"/uploads/cv_inputs/{saved_name}",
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
    _: dict = Depends(get_current_user),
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
