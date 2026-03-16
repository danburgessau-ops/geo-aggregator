"""
Fetch historical daily rainfall from Open-Meteo for a grid covering the given bbox,
compute rolling 14-day totals, and load into PostGIS.

Usage:
    python rainfall.py --bbox "150.98,-33.87,151.10,-33.80" --days 30
"""
import argparse
from datetime import date, timedelta
import sys
import os

import geopandas as gpd
import numpy as np
import openmeteo_requests
import pandas as pd
import requests_cache
from retry_requests import retry
from shapely.geometry import Point

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from base import load_to_postgis

GRID_STEP = 0.1  # degrees (~10km)
RISK_THRESHOLDS = {"high": 50.0, "medium": 20.0}  # mm over 14 days


def build_grid(minx: float, miny: float, maxx: float, maxy: float) -> list[tuple[float, float]]:
    lons = np.arange(minx, maxx + GRID_STEP, GRID_STEP)
    lats = np.arange(miny, maxy + GRID_STEP, GRID_STEP)
    return [(round(lon, 2), round(lat, 2)) for lon in lons for lat in lats]


def risk_from_mm(mm: float) -> str:
    if mm >= RISK_THRESHOLDS["high"]:
        return "high"
    if mm >= RISK_THRESHOLDS["medium"]:
        return "medium"
    return "low"


def fetch_rainfall(lon: float, lat: float, start: date, end: date) -> pd.DataFrame:
    cache_session = requests_cache.CachedSession(".openmeteo_cache", expire_after=3600)
    retry_session = retry(cache_session, retries=3, backoff_factor=0.3)
    client = openmeteo_requests.Client(session=retry_session)

    params = {
        "latitude": lat,
        "longitude": lon,
        "daily": "precipitation_sum",
        "start_date": start.isoformat(),
        "end_date": end.isoformat(),
        "timezone": "UTC",
    }
    responses = client.weather_api("https://archive-api.open-meteo.com/v1/archive", params=params)
    resp = responses[0]
    daily = resp.Daily()
    dates = pd.date_range(start=start, end=end, freq="D")
    return pd.DataFrame({"date": dates, "rainfall_mm": daily.Variables(0).ValuesAsNumpy(), "lon": lon, "lat": lat})


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--bbox", required=True, help="minx,miny,maxx,maxy")
    parser.add_argument("--days", type=int, default=30)
    args = parser.parse_args()

    minx, miny, maxx, maxy = map(float, args.bbox.split(","))
    end = date.today() - timedelta(days=1)
    start = end - timedelta(days=args.days - 1)

    grid = build_grid(minx, miny, maxx, maxy)
    print(f"Fetching rainfall for {len(grid)} grid points, {start} to {end}...")

    all_rows = []
    for lon, lat in grid:
        df = fetch_rainfall(lon, lat, start, end)
        df["rolling_14d_mm"] = df["rainfall_mm"].rolling(14, min_periods=1).sum()
        all_rows.append(df)

    combined = pd.concat(all_rows, ignore_index=True)
    combined["risk_level"] = combined["rolling_14d_mm"].apply(risk_from_mm)
    combined["geometry"] = combined.apply(lambda r: Point(r["lon"], r["lat"]), axis=1)
    gdf = gpd.GeoDataFrame(combined[["geometry", "date", "rainfall_mm", "rolling_14d_mm", "risk_level"]], crs="EPSG:4326")

    load_to_postgis(gdf, "rainfall_grid")
    print(f"Loaded {len(gdf)} rainfall records")


if __name__ == "__main__":
    main()
