from typing import Any
from pydantic import BaseModel


class LayerMeta(BaseModel):
    name: str
    label: str
    category: str
    description: str


class GeoJSONFeature(BaseModel):
    type: str = "Feature"
    geometry: dict[str, Any]
    properties: dict[str, Any]


class GeoJSONCollection(BaseModel):
    type: str = "FeatureCollection"
    features: list[GeoJSONFeature]
