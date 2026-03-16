"""
Fetch OSM road network for a bounding box using OSMnx and load into PostGIS.

Usage:
    python roads.py --bbox "150.98,-33.87,151.10,-33.80"
"""
import argparse
import geopandas as gpd
import osmnx as ox
import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from base import load_to_postgis

HIGHWAY_TYPES = ["motorway", "trunk", "primary", "secondary", "tertiary", "residential", "unclassified"]


def fetch_roads(minx: float, miny: float, maxx: float, maxy: float) -> gpd.GeoDataFrame:
    graph = ox.graph_from_bbox(bbox=(miny, maxy, minx, maxx), network_type="drive", simplify=True)
    _, edges = ox.graph_to_gdfs(graph)

    gdf = edges[["geometry", "name", "highway", "osmid"]].copy()
    gdf = gdf.rename(columns={"osmid": "osm_id"})

    # Flatten list values (OSMnx sometimes returns lists for multi-type roads)
    gdf["name"] = gdf["name"].apply(lambda v: v[0] if isinstance(v, list) else v)
    gdf["highway"] = gdf["highway"].apply(lambda v: v[0] if isinstance(v, list) else v)
    gdf["osm_id"] = gdf["osm_id"].apply(lambda v: v[0] if isinstance(v, list) else v)

    gdf["damage_count"] = 0
    gdf["risk_level"] = "low"
    gdf = gdf.reset_index(drop=True)
    gdf = gdf.set_crs(epsg=4326)
    return gdf


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--bbox", required=True, help="minx,miny,maxx,maxy (longitude/latitude)")
    args = parser.parse_args()

    minx, miny, maxx, maxy = map(float, args.bbox.split(","))
    print(f"Fetching roads for bbox {args.bbox}...")
    gdf = fetch_roads(minx, miny, maxx, maxy)
    print(f"Found {len(gdf)} road segments")
    load_to_postgis(gdf[["geometry", "osm_id", "name", "highway", "damage_count", "risk_level"]], "roads")


if __name__ == "__main__":
    main()
