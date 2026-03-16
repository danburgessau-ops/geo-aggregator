"""
YOLOv8 road damage detector.
Downloads a Mapillary image thumbnail and runs inference.
"""
from dataclasses import dataclass
from io import BytesIO

import requests
from PIL import Image
from ultralytics import YOLO

# RDD2022 damage class names as labelled in the dataset
DAMAGE_CLASSES = {0: "pothole", 1: "crack_longitudinal", 2: "crack_transverse", 3: "crack_alligator"}

_model: YOLO | None = None


def get_model(weights: str = "yolov8n.pt") -> YOLO:
    global _model
    if _model is None:
        _model = YOLO(weights)
    return _model


@dataclass
class Detection:
    damage_type: str
    confidence: float


def detect_damage(thumb_url: str, weights: str = "yolov8n.pt", conf_threshold: float = 0.4) -> list[Detection]:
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
