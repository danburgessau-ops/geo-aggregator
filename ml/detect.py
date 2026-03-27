"""
YOLOv8 road damage detector.
Downloads a Mapillary image thumbnail and runs inference.
"""
from dataclasses import dataclass
from io import BytesIO

import requests
from PIL import Image
from ultralytics import YOLO

# RDD2022 damage class IDs (must match train.py CLASS_NAMES order)
DAMAGE_CLASSES = {
    0: "longitudinal_crack",
    1: "transverse_crack",
    2: "alligator_crack",
    3: "pothole",
}

# Default to trained weights if available, fall back to base model
DEFAULT_WEIGHTS = (
    "runs/detect/runs/detect/rdd2022/weights/best.pt"
    if __import__("os").path.exists("runs/detect/runs/detect/rdd2022/weights/best.pt")
    else "yolo11s.pt"
)

_model: YOLO | None = None
_model_weights: str = ""


def get_model(weights: str = DEFAULT_WEIGHTS) -> YOLO:
    global _model, _model_weights
    if _model is None or weights != _model_weights:
        _model = YOLO(weights)
        _model_weights = weights
    return _model


@dataclass
class Detection:
    damage_type: str
    confidence: float


def detect_damage(thumb_url: str, weights: str = DEFAULT_WEIGHTS, conf_threshold: float = 0.4) -> list[Detection]:
    """Download thumbnail and return list of damage detections."""
    try:
        resp = requests.get(thumb_url, timeout=15)
        resp.raise_for_status()
        img = Image.open(BytesIO(resp.content)).convert("RGB")
    except Exception as e:
        print(f"  Failed to fetch image: {e}")
        return []

    model = get_model(weights)
    results = model(img, conf=conf_threshold, verbose=False)
    detections = []
    for result in results:
        for box in result.boxes:
            cls_id = int(box.cls[0])
            conf = float(box.conf[0])
            damage_type = DAMAGE_CLASSES.get(cls_id, f"class_{cls_id}")
            detections.append(Detection(damage_type=damage_type, confidence=round(conf, 4)))
    return detections
