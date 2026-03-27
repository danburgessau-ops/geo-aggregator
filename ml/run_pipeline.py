"""
Road damage detection pipeline.
Fetches Mapillary images for a bbox, runs YOLOv8 inference, stores results in PostGIS.

Usage:
    python run_pipeline.py --bbox "150.98,-33.87,151.10,-33.80"
    python run_pipeline.py --bbox "150.98,-33.87,151.10,-33.80" --weights path/to/best.pt --limit 500
"""
import argparse
import os
import sys

import requests
from dotenv import load_dotenv
from shapely.geometry import Point
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

load_dotenv(os.path.join(os.path.dirname(__file__), "..", ".env"))

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "backend"))


def download_image_bytes(thumb_url: str) -> bytes | None:
    """Download image and return raw bytes, or None on failure."""
    try:
        resp = requests.get(thumb_url, timeout=15)
        resp.raise_for_status()
        return resp.content
    except Exception as e:
        print(f" [download failed: {e}]", end="")
        return None
from models import Base, RoadDamage

from detect import detect_damage
from mapillary import fetch_images


def get_session():
    engine = create_engine(os.environ["DATABASE_URL"])
    Base.metadata.create_all(bind=engine)
    return sessionmaker(bind=engine)()


def main():
    parser = argparse.ArgumentParser(description="Run pothole detection pipeline")
    parser.add_argument("--bbox", required=True, help="minx,miny,maxx,maxy")
    _default_weights = (
        "runs/detect/runs/detect/rdd2022/weights/best.pt"
        if os.path.exists("runs/detect/runs/detect/rdd2022/weights/best.pt")
        else "yolo11s.pt"
    )
    parser.add_argument("--weights", default=_default_weights, help="Path to YOLOv8 weights file")
    parser.add_argument("--limit", type=int, default=0, help="Max images to process (0 = unlimited)")
    parser.add_argument("--conf", type=float, default=0.4, help="Detection confidence threshold")
    parser.add_argument("--captured-after", default=None, help="Skip images captured before this date (YYYY-MM-DD)")
    args = parser.parse_args()

    from datetime import date
    captured_after = date.fromisoformat(args.captured_after) if args.captured_after else None

    minx, miny, maxx, maxy = map(float, args.bbox.split(","))
    session = get_session()

    processed = 0
    stored = 0

    print(f"Scanning bbox {args.bbox}...")
    if captured_after:
        print(f"  Skipping images captured before {captured_after}")
    image_stream = fetch_images(minx, miny, maxx, maxy)
    for img in image_stream:
        if not img.thumb_url:
            continue
        if captured_after and img.captured_at and img.captured_at.date() < captured_after:
            continue

        processed += 1
        if args.limit and processed > args.limit:
            break
        print(f"  [{processed}] image {img.image_id} @ ({img.lon:.5f}, {img.lat:.5f})", end=" ")

        detections = detect_damage(img.thumb_url, weights=args.weights, conf_threshold=args.conf)
        if detections:
            image_bytes = download_image_bytes(img.thumb_url)
            print(f"→ {len(detections)} detection(s) {'[image saved]' if image_bytes else '[no image]'}")
            for d in detections:
                point = f"SRID=4326;POINT({img.lon} {img.lat})"
                record = RoadDamage(
                    geometry=point,
                    damage_type=d.damage_type,
                    confidence=d.confidence,
                    mapillary_image_id=img.image_id,
                    image_data=image_bytes,
                    captured_at=img.captured_at,
                )
                session.add(record)
                stored += 1
            session.commit()
        else:
            print("→ clean")

    print(f"\nDone. Processed {processed} images, stored {stored} detections.")


if __name__ == "__main__":
    main()
