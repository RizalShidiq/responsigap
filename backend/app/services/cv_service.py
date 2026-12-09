import csv
import time
from pathlib import Path
from typing import Any, Dict, List, Tuple

import cv2
import numpy as np

from ..config import BASE_DIR

UPLOAD_INPUT_DIR = BASE_DIR / "uploads" / "cv_inputs"
UPLOAD_OUTPUT_DIR = BASE_DIR / "uploads" / "cv_outputs"
UPLOAD_INPUT_DIR.mkdir(parents=True, exist_ok=True)
UPLOAD_OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

_FRONTAL_CASCADE = cv2.CascadeClassifier(cv2.data.haarcascades + "haarcascade_frontalface_default.xml")
_ALT_CASCADE = cv2.CascadeClassifier(cv2.data.haarcascades + "haarcascade_frontalface_alt2.xml")
_PROFILE_CASCADE = cv2.CascadeClassifier(cv2.data.haarcascades + "haarcascade_profileface.xml")

_HOG = cv2.HOGDescriptor()
_HOG.setSVMDetector(cv2.HOGDescriptor_getDefaultPeopleDetector())


def _estimate_shirt_color(bgr_patch: np.ndarray) -> str:
    if bgr_patch is None or bgr_patch.size == 0:
        return "N/A"
    hsv = cv2.cvtColor(bgr_patch, cv2.COLOR_BGR2HSV)
    h, s, v = cv2.mean(hsv)[:3]
    if v < 55:
        return "Hitam / Gelap"
    if s < 35 and v > 185:
        return "Putih / Terang"
    if s < 40:
        return "Abu-abu"
    if h < 12 or h >= 165:
        return "Merah"
    if h < 25:
        return "Oranye / Cokelat"
    if h < 38:
        return "Kuning"
    if h < 85:
        return "Hijau"
    if h < 130:
        return "Biru"
    return "Ungu / Pink"


def _iou(box_a: Tuple[int, int, int, int], box_b: Tuple[int, int, int, int]) -> float:
    ax1, ay1, ax2, ay2 = box_a
    bx1, by1, bx2, by2 = box_b
    ix1, iy1 = max(ax1, bx1), max(ay1, by1)
    ix2, iy2 = min(ax2, bx2), min(ay2, by2)
    inter = max(0, ix2 - ix1) * max(0, iy2 - iy1)
    if inter == 0:
        return 0.0
    area_a = max(1, (ax2 - ax1) * (ay2 - ay1))
    area_b = max(1, (bx2 - bx1) * (by2 - by1))
    return inter / float(area_a + area_b - inter)


def _nms_boxes(boxes: List[Tuple[int, int, int, int, str]], iou_thresh: float = 0.35) -> List[Tuple[int, int, int, int, str]]:
    if not boxes:
        return []
    # Urutkan dari area terbesar
    sorted_boxes = sorted(boxes, key=lambda b: (b[2] - b[0]) * (b[3] - b[1]), reverse=True)
    kept: List[Tuple[int, int, int, int, str]] = []
    for box in sorted_boxes:
        if all(_iou(box[:4], k[:4]) < iou_thresh for k in kept):
            kept.append(box)
    return kept


def _apply_gaussian_blur(img: np.ndarray, x1: int, y1: int, x2: int, y2: int) -> bool:
    h_img, w_img = img.shape[:2]
    x1, y1 = max(0, x1), max(0, y1)
    x2, y2 = min(w_img, x2), min(h_img, y2)
    roi = img[y1:y2, x1:x2]
    if roi.size == 0 or (x2 - x1) < 4 or (y2 - y1) < 4:
        return False
    k = max(25, ((min(x2 - x1, y2 - y1) // 2) | 1))
    k = min(k, 99)
    if k % 2 == 0:
        k += 1
    img[y1:y2, x1:x2] = cv2.GaussianBlur(roi, (k, k), 30)
    return True


def analyze_image_privacy(input_path: Path, filename_stem: str, blur_faces: bool = True) -> Dict[str, Any]:
    """
    Privacy-by-Design Computer Vision Engine (PaperStructure.pptx + Anonymized Crowd Analytics):
    - Deteksi wajah frontal & profil + deteksi tubuh orang (HOG / YOLO jika tersedia)
    - Auto-blur wajah untuk proteksi identitas warga
    - Ekstraksi atribut anonim: Face_Shape, Head_Pose_Estimate, Shirt_Color, Bounding_Box
    - Ekspor gambar ter-blur & ringkasan CSV
    """
    start = time.perf_counter()
    img = cv2.imread(str(input_path))
    if img is None:
        raise ValueError("File gambar tidak valid atau gagal dibaca oleh OpenCV.")

    # Resize hanya jika terlalu raksasa (>1600px) agar tetap cepat & tajam
    orig_h, orig_w = img.shape[:2]
    scale = 1.0
    if max(orig_h, orig_w) > 1400:
        scale = 1400.0 / max(orig_h, orig_w)
        img = cv2.resize(img, (int(orig_w * scale), int(orig_h * scale)), interpolation=cv2.INTER_AREA)

    h_img, w_img = img.shape[:2]
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    gray_eq = cv2.equalizeHist(gray)

    # 1. Deteksi Wajah (Frontal + Alt2 + Profile)
    raw_faces: List[Tuple[int, int, int, int, str]] = []
    for x, y, w, h in _FRONTAL_CASCADE.detectMultiScale(gray_eq, scaleFactor=1.12, minNeighbors=4, minSize=(22, 22)):
        raw_faces.append((int(x), int(y), int(x + w), int(y + h), "Front"))
    for x, y, w, h in _ALT_CASCADE.detectMultiScale(gray_eq, scaleFactor=1.12, minNeighbors=4, minSize=(22, 22)):
        raw_faces.append((int(x), int(y), int(x + w), int(y + h), "Front"))
    for x, y, w, h in _PROFILE_CASCADE.detectMultiScale(gray_eq, scaleFactor=1.12, minNeighbors=4, minSize=(22, 22)):
        raw_faces.append((int(x), int(y), int(x + w), int(y + h), "Side"))

    faces = _nms_boxes(raw_faces, iou_thresh=0.35)

    # 2. Deteksi Orang (HOG Pedestrian Detector)
    rects, weights = _HOG.detectMultiScale(img, winStride=(8, 8), padding=(8, 8), scale=1.06)
    raw_people: List[Tuple[int, int, int, int, str]] = []
    for (x, y, w, h), weight in zip(rects, weights):
        if float(weight) >= 0.45:
            raw_people.append((int(x), int(y), int(x + w), int(y + h), "Person"))
    people = _nms_boxes(raw_people, iou_thresh=0.4)

    # 3. Konsolidasi entitas anonim (tiap wajah yang tidak masuk dalam box orang juga dihitung sebagai Person)
    persons_summary: List[Dict[str, Any]] = []
    faces_blurred = 0
    matched_face_indices = set()

    person_counter = 1
    for px1, py1, px2, py2, _ in people:
        face_detected = "No"
        head_pose = "N/A"
        face_shape = "N/A"

        # Cari wajah di dalam bounding box orang
        for idx, (fx1, fy1, fx2, fy2, pose) in enumerate(faces):
            cx, cy = (fx1 + fx2) / 2, (fy1 + fy2) / 2
            if px1 <= cx <= px2 and py1 <= cy <= py2:
                matched_face_indices.add(idx)
                face_detected = "Yes"
                head_pose = pose
                ratio = (fy2 - fy1) / max(1, (fx2 - fx1))
                face_shape = "Oval" if ratio > 1.08 else ("Round" if ratio < 0.96 else "Neutral")
                if blur_faces and _apply_gaussian_blur(img, fx1, fy1, fx2, fy2):
                    faces_blurred += 1

        # Jika wajah tidak terdeteksi langsung tapi blur aktif, blur zona kepala (22% atas box) sebagai proteksi privasi
        if face_detected == "No" and blur_faces:
            head_y2 = py1 + int((py2 - py1) * 0.24)
            head_x1 = px1 + int((px2 - px1) * 0.22)
            head_x2 = px2 - int((px2 - px1) * 0.22)
            if _apply_gaussian_blur(img, head_x1, py1, head_x2, head_y2):
                faces_blurred += 1

        # Estimasi warna baju dari area dada (28% - 62% tinggi box)
        sy1 = py1 + int((py2 - py1) * 0.28)
        sy2 = py1 + int((py2 - py1) * 0.62)
        sx1 = px1 + int((px2 - px1) * 0.22)
        sx2 = px2 - int((px2 - px1) * 0.22)
        shirt_color = _estimate_shirt_color(img[max(0, sy1):min(h_img, sy2), max(0, sx1):min(w_img, sx2)])

        cv2.rectangle(img, (px1, py1), (px2, py2), (16, 185, 129), 2)
        label = f"Person {person_counter}"
        cv2.rectangle(img, (px1, max(0, py1 - 24)), (px1 + 115, py1), (15, 23, 42), -1)
        cv2.putText(img, label, (px1 + 6, max(16, py1 - 7)), cv2.FONT_HERSHEY_SIMPLEX, 0.52, (255, 255, 255), 1, cv2.LINE_AA)

        persons_summary.append({
            "Person_ID": label,
            "Bounding_Box": f"({px1}, {py1}, {px2}, {py2})",
            "Face_Detected": face_detected,
            "Face_Shape": face_shape,
            "Head_Pose_Estimate": head_pose,
            "Shirt_Color": shirt_color,
            "Privacy_Blurred": "Yes" if blur_faces else "No",
        })
        person_counter += 1

    # Tambahkan wajah yang berdiri sendiri (misal foto close-up/crowd padat di mana tubuh tertutup)
    for idx, (fx1, fy1, fx2, fy2, pose) in enumerate(faces):
        if idx in matched_face_indices:
            continue
        if blur_faces and _apply_gaussian_blur(img, fx1, fy1, fx2, fy2):
            faces_blurred += 1

        ratio = (fy2 - fy1) / max(1, (fx2 - fx1))
        face_shape = "Oval" if ratio > 1.08 else ("Round" if ratio < 0.96 else "Neutral")

        # Estimasi patch baju tepat di bawah wajah
        fw, fh = fx2 - fx1, fy2 - fy1
        sy1, sy2 = min(h_img, fy2 + int(fh * 0.15)), min(h_img, fy2 + int(fh * 1.25))
        sx1, sx2 = max(0, fx1 - int(fw * 0.2)), min(w_img, fx2 + int(fw * 0.2))
        shirt_color = _estimate_shirt_color(img[sy1:sy2, sx1:sx2])

        bx1, by1 = max(0, fx1 - int(fw * 0.25)), max(0, fy1 - int(fh * 0.15))
        bx2, by2 = min(w_img, fx2 + int(fw * 0.25)), min(h_img, fy2 + int(fh * 1.4))
        cv2.rectangle(img, (bx1, by1), (bx2, by2), (14, 165, 233), 2)
        label = f"Person {person_counter}"
        cv2.rectangle(img, (bx1, max(0, by1 - 24)), (bx1 + 115, by1), (15, 23, 42), -1)
        cv2.putText(img, label, (bx1 + 6, max(16, by1 - 7)), cv2.FONT_HERSHEY_SIMPLEX, 0.52, (255, 255, 255), 1, cv2.LINE_AA)

        persons_summary.append({
            "Person_ID": label,
            "Bounding_Box": f"({bx1}, {by1}, {bx2}, {by2})",
            "Face_Detected": "Yes",
            "Face_Shape": face_shape,
            "Head_Pose_Estimate": pose,
            "Shirt_Color": shirt_color,
            "Privacy_Blurred": "Yes" if blur_faces else "No",
        })
        person_counter += 1

    # Simpan gambar hasil blur & CSV ringkasan
    out_img_name = f"processed_{filename_stem}.jpg"
    out_csv_name = f"summary_{filename_stem}.csv"
    out_img_path = UPLOAD_OUTPUT_DIR / out_img_name
    out_csv_path = UPLOAD_OUTPUT_DIR / out_csv_name

    cv2.imwrite(str(out_img_path), img, [int(cv2.IMWRITE_JPEG_QUALITY), 90])

    fieldnames = [
        "Person_ID",
        "Bounding_Box",
        "Face_Detected",
        "Face_Shape",
        "Head_Pose_Estimate",
        "Shirt_Color",
        "Privacy_Blurred",
    ]
    with open(out_csv_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        for row in persons_summary:
            writer.writerow(row)

    elapsed_ms = int((time.perf_counter() - start) * 1000)

    return {
        "processed_url": f"/uploads/cv_outputs/{out_img_name}",
        "csv_url": f"/uploads/cv_outputs/{out_csv_name}",
        "persons_detected": len(persons_summary),
        "faces_blurred": faces_blurred,
        "processing_ms": elapsed_ms,
        "summary": persons_summary,
    }
