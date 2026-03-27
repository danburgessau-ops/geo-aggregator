import json
from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import Response
from geoalchemy2.functions import ST_AsGeoJSON, ST_MakeEnvelope, ST_Intersects
from sqlalchemy.orm import Session

from database import get_db
from models import Road, RoadDamage, RainfallGrid
from schemas import GeoJSONCollection, GeoJSONFeature, LayerMeta

router = APIRouter(prefix="/api/layers", tags=["layers"])

LAYERS: list[LayerMeta] = [
    LayerMeta(name="roads", label="Roads", category="infrastructure", description="OSM road network styled by damage risk"),
    LayerMeta(name="road_damage", label="Road Damage", category="infrastructure", description="Pothole and road damage detections from Mapillary"),
    LayerMeta(name="rainfall", label="Rainfall (14-day)", category="environmental", description="14-day cumulative rainfall grid from Open-Meteo"),
]


def _parse_bbox(bbox: str) -> tuple[float, float, float, float]:
    try:
        minx, miny, maxx, maxy = map(float, bbox.split(","))
        return minx, miny, maxx, maxy
    except (ValueError, AttributeError):
        raise HTTPException(status_code=400, detail="bbox must be 'minx,miny,maxx,maxy'")


@router.get("", response_model=list[LayerMeta])
def list_layers():
    return LAYERS


@router.get("/roads", response_model=GeoJSONCollection)
def get_roads(bbox: str = Query(..., description="minx,miny,maxx,maxy"), db: Session = Depends(get_db)):
    minx, miny, maxx, maxy = _parse_bbox(bbox)
    envelope = ST_MakeEnvelope(minx, miny, maxx, maxy, 4326)
    rows = db.query(Road).filter(ST_Intersects(Road.geometry, envelope)).limit(2000).all()
    features = [
        GeoJSONFeature(
            geometry=json.loads(db.scalar(ST_AsGeoJSON(r.geometry))),
            properties={"id": r.id, "name": r.name, "highway": r.highway, "damage_count": r.damage_count, "risk_level": r.risk_level},
        )
        for r in rows
    ]
    return GeoJSONCollection(features=features)


@router.get("/road_damage/{feature_id}/image")
def get_damage_image(feature_id: int, db: Session = Depends(get_db)):
    row = db.query(RoadDamage).filter(RoadDamage.id == feature_id).first()
    if not row or not row.image_data:
        raise HTTPException(status_code=404, detail="Image not found")
    return Response(content=row.image_data, media_type=row.image_mime or "image/jpeg")


@router.get("/road_damage", response_model=GeoJSONCollection)
def get_road_damage(
    bbox: str = Query(..., description="minx,miny,maxx,maxy"),
    captured_from: str | None = Query(None, description="ISO date e.g. 2022-01-01"),
    captured_to: str | None = Query(None, description="ISO date e.g. 2024-12-31"),
    db: Session = Depends(get_db),
):
    from datetime import date
    minx, miny, maxx, maxy = _parse_bbox(bbox)
    envelope = ST_MakeEnvelope(minx, miny, maxx, maxy, 4326)
    q = db.query(RoadDamage).filter(ST_Intersects(RoadDamage.geometry, envelope))
    if captured_from:
        q = q.filter(RoadDamage.captured_at >= date.fromisoformat(captured_from))
    if captured_to:
        q = q.filter(RoadDamage.captured_at <= date.fromisoformat(captured_to))
    rows = q.limit(5000).all()
    features = [
        GeoJSONFeature(
            geometry=json.loads(db.scalar(ST_AsGeoJSON(r.geometry))),
            properties={
                "id": r.id,
                "damage_type": r.damage_type,
                "confidence": r.confidence,
                "mapillary_image_id": r.mapillary_image_id,
                "image_url": f"/api/layers/road_damage/{r.id}/image" if r.image_data else None,
                "captured_at": r.captured_at.isoformat() if r.captured_at else None,
            },
        )
        for r in rows
    ]
    return GeoJSONCollection(features=features)


@router.get("/rainfall", response_model=GeoJSONCollection)
def get_rainfall(bbox: str = Query(..., description="minx,miny,maxx,maxy"), db: Session = Depends(get_db)):
    minx, miny, maxx, maxy = _parse_bbox(bbox)
    envelope = ST_MakeEnvelope(minx, miny, maxx, maxy, 4326)
    rows = (
        db.query(RainfallGrid)
        .filter(ST_Intersects(RainfallGrid.geometry, envelope))
        .order_by(RainfallGrid.date.desc())
        .limit(10000)
        .all()
    )
    features = [
        GeoJSONFeature(
            geometry=json.loads(db.scalar(ST_AsGeoJSON(r.geometry))),
            properties={"id": r.id, "date": r.date.isoformat(), "rainfall_mm": r.rainfall_mm, "rolling_14d_mm": r.rolling_14d_mm, "risk_level": r.risk_level},
        )
        for r in rows
    ]
    return GeoJSONCollection(features=features)
