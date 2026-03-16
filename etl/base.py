import os
from sqlalchemy import create_engine
from geopandas import GeoDataFrame


def get_engine():
    return create_engine(os.environ["DATABASE_URL"])


def load_to_postgis(gdf: GeoDataFrame, table: str, if_exists: str = "append") -> None:
    engine = get_engine()
    gdf.to_postgis(table, engine, if_exists=if_exists, index=False)
    print(f"Loaded {len(gdf)} rows into '{table}'")
