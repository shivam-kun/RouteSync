"""
Data loader for traffic data (Parquet > CSV).

Reads the optimized Parquet file if available (50x faster), otherwise
falls back to the legacy CSV. Filters to a local region, deduplicates,
and exposes a clean list of delivery points.
"""

from __future__ import annotations

import os
import random
from typing import List, Dict, Any, Optional

import pandas as pd

# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------

_BASE_DIR = os.path.join(os.path.dirname(__file__), "data")
_CSV_PATH = os.path.join(_BASE_DIR, "traffic_data.csv")
_PARQUET_PATH = os.path.join(_BASE_DIR, "traffic_data.parquet")

# Default bounding box: Bristol, UK (~51.40–51.50 lat, -2.70–-2.50 lng)
DEFAULT_BOUNDS = {
    "lat_min": 51.40,
    "lat_max": 51.52,
    "lng_min": -2.70,
    "lng_max": -2.50,
}

# Columns we actually need
_USECOLS = [
    "count_point_id",
    "latitude",
    "longitude",
    "road_name",
    "road_type",
    "local_authority_name",
    "all_motor_vehicles",
]

# ---------------------------------------------------------------------------
# Internal loader
# ---------------------------------------------------------------------------

_cached_points: Optional[List[Dict[str, Any]]] = None


def load_traffic_data(
    bounds: Optional[Dict[str, float]] = None,
) -> pd.DataFrame:
    """Load traffic data, clean columns, filter to *bounds*, and aggregate.
    
    Prioritizes Parquet for speed.
    """
    if bounds is None:
        bounds = DEFAULT_BOUNDS

    # 1. Try Loading Parquet (Fast)
    if os.path.exists(_PARQUET_PATH):
        try:
            print(f"Loading cached Parquet: {_PARQUET_PATH}")
            df = pd.read_parquet(_PARQUET_PATH, columns=_USECOLS)
        except Exception as e:
            print(f"Error loading parquet: {e}. Falling back to CSV.")
            df = None
    else:
        df = None

    # 2. Fallback to CSV (Slow)
    if df is None:
        if os.path.exists(_CSV_PATH):
            print(f"Loading legacy CSV: {_CSV_PATH}")
            df = pd.read_csv(_CSV_PATH, usecols=_USECOLS)
            # Clean column names (Parquet is pre-cleaned by our script, CSV isn't)
            df.columns = df.columns.str.strip().str.lower()
        else:
            print("No traffic data file found.")
            return pd.DataFrame(columns=_USECOLS)

    # Filter to bounding box
    # Ensure column names are lower case if parquet loading skipped cleaning
    # (Our converter script cleans them, so parquet should be clean)
    
    mask = (
        (df["latitude"] >= bounds["lat_min"])
        & (df["latitude"] <= bounds["lat_max"])
        & (df["longitude"] >= bounds["lng_min"])
        & (df["longitude"] <= bounds["lng_max"])
    )
    df_filtered = df.loc[mask].copy()

    if df_filtered.empty:
        # Return empty DF with correct columns
        return pd.DataFrame(columns=_USECOLS + ["traffic_volume"])

    # Aggregate: one row per count_point_id
    # We rename 'all_motor_vehicles' -> 'traffic_volume' during agg if we want,
    # or just rename after.
    
    # Check if 'all_motor_vehicles' exists (it should)
    if "all_motor_vehicles" not in df_filtered.columns:
         # Handle potential column name mismatch if parquet saved differently
         pass

    agg = (
        df_filtered.groupby("count_point_id", as_index=False)
        .agg(
            latitude=("latitude", "first"),
            longitude=("longitude", "first"),
            road_name=("road_name", "first"),
            road_type=("road_type", "first"),
            local_authority_name=("local_authority_name", "first"),
            traffic_volume=("all_motor_vehicles", "mean"),
        )
    )
    agg["traffic_volume"] = agg["traffic_volume"].round(0).astype(int)

    return agg


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------


def get_delivery_points(
    bounds: Optional[Dict[str, float]] = None,
) -> List[Dict[str, Any]]:
    """Return cached list of delivery‑point dicts."""
    global _cached_points

    if _cached_points is None or bounds is not None:
        df = load_traffic_data(bounds)
        points = []
        if not df.empty:
            for _, row in df.iterrows():
                points.append(
                    {
                        "count_point_id": int(row["count_point_id"]),
                        "lat": float(row["latitude"]),
                        "lng": float(row["longitude"]),
                        "road_name": str(row["road_name"]),
                        "road_type": str(row["road_type"]),
                        "local_authority_name": str(row["local_authority_name"]),
                        "traffic_volume": int(row["traffic_volume"]),
                    }
                )
        
        if bounds is None:
            _cached_points = points  # cache only for default bounds
        return points

    return _cached_points


def sample_delivery_points(
    n: int = 8,
    bounds: Optional[Dict[str, float]] = None,
) -> List[Dict[str, Any]]:
    """Return *n* randomly sampled delivery points from the dataset."""
    all_points = get_delivery_points(bounds)
    if not all_points:
        return []
    n = min(n, len(all_points))
    return random.sample(all_points, n)
