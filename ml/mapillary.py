"""
Mapillary API v4 client.
Fetches image metadata (id, coords, timestamp, thumb URL) within a bounding box.
"""
import os
import time
from dataclasses import dataclass
from datetime import datetime
from typing import Generator

import requests

BASE_URL = "https://graph.mapillary.com"
PAGE_SIZE = 100
MAX_BBOX_AREA = 0.009  # Mapillary hard limit is 0.010 sq degrees; stay under it
TILE_STEP = 0.09       # ~0.0081 sq degrees per tile


@dataclass
class MapillaryImage:
    image_id: str
    lon: float
    lat: float
    captured_at: datetime | None
    thumb_url: str | None


def _get_token() -> str:
    token = os.environ.get("MAPILLARY_ACCESS_TOKEN")
    if not token:
        raise RuntimeError("MAPILLARY_ACCESS_TOKEN environment variable not set")
    return token


def _fetch_tile(token: str, minx: float, miny: float, maxx: float, maxy: float) -> Generator[MapillaryImage, None, None]:
    """Fetch all images for a single tile (must be within Mapillary area limit)."""
    bbox = f"{minx},{miny},{maxx},{maxy}"
    fields = "id,geometry,captured_at,thumb_2048_url"
    after = None

    while True:
        params: dict = {"access_token": token, "fields": fields, "bbox": bbox, "limit": PAGE_SIZE}
        if after:
            params["after"] = after

        resp = requests.get(f"{BASE_URL}/images", params=params, timeout=60)
        resp.raise_for_status()
        data = resp.json()

        for feature in data.get("data", []):
            coords = feature.get("geometry", {}).get("coordinates", [None, None])
            captured_raw = feature.get("captured_at")
            captured = datetime.fromtimestamp(captured_raw / 1000) if captured_raw else None
            yield MapillaryImage(
                image_id=feature["id"],
                lon=coords[0],
                lat=coords[1],
                captured_at=captured,
                thumb_url=feature.get("thumb_2048_url"),
            )

        cursor = data.get("paging", {}).get("cursors", {}).get("after")
        if not cursor:
            break
        after = cursor
        time.sleep(0.2)


def fetch_images(minx: float, miny: float, maxx: float, maxy: float) -> Generator[MapillaryImage, None, None]:
    """Yield MapillaryImage objects for all images within the bbox, tiling as needed."""
    token = _get_token()
    import math
    cols = max(1, math.ceil((maxx - minx) / TILE_STEP))
    rows = max(1, math.ceil((maxy - miny) / TILE_STEP))
    dx = (maxx - minx) / cols
    dy = (maxy - miny) / rows
    print(f"  Tiling into {cols}x{rows} grid ({cols * rows} tiles)...")
    for col in range(cols):
        for row in range(rows):
            tx0 = round(minx + col * dx, 6)
            ty0 = round(miny + row * dy, 6)
            tx1 = round(tx0 + dx, 6)
            ty1 = round(ty0 + dy, 6)
            try:
                yield from _fetch_tile(token, tx0, ty0, tx1, ty1)
            except Exception as e:
                print(f"  Skipping tile ({tx0},{ty0},{tx1},{ty1}): {e}")
            time.sleep(0.1)
