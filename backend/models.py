from datetime import datetime
from geoalchemy2 import Geometry
from sqlalchemy import BigInteger, Column, Float, Integer, String, DateTime, Date, JSON, LargeBinary
from database import Base


class Road(Base):
    __tablename__ = "roads"

    id = Column(Integer, primary_key=True)
    geometry = Column(Geometry("LINESTRING", srid=4326), nullable=False)
    osm_id = Column(BigInteger)
    name = Column(String)
    highway = Column(String)
    damage_count = Column(Integer, default=0)
    risk_level = Column(String, default="low")


class RoadDamage(Base):
    __tablename__ = "road_damage"

    id = Column(Integer, primary_key=True)
    geometry = Column(Geometry("POINT", srid=4326), nullable=False)
    damage_type = Column(String)
    confidence = Column(Float)
    mapillary_image_id = Column(String)
    image_data = Column(LargeBinary)        # raw JPEG bytes
    image_mime = Column(String, default="image/jpeg")
    captured_at = Column(DateTime)
    detected_at = Column(DateTime, default=datetime.utcnow)


class RainfallGrid(Base):
    __tablename__ = "rainfall_grid"

    id = Column(Integer, primary_key=True)
    geometry = Column(Geometry("POINT", srid=4326), nullable=False)
    date = Column(Date, nullable=False)
    rainfall_mm = Column(Float)
    rolling_14d_mm = Column(Float)
    risk_level = Column(String, default="low")
