"""
Script to convert massive CSV traffic data to optimized Parquet format.
Run this once to enable fast backend startup.
"""
import os
import time
import pandas as pd

# Paths
BASE_DIR = os.path.dirname(__file__)
CSV_PATH = os.path.join(BASE_DIR, "data", "traffic_data.csv")
PARQUET_PATH = os.path.join(BASE_DIR, "data", "traffic_data.parquet")

# Columns to keep (same as data_loader.py)
USE_COLS = [
    "count_point_id",
    "latitude",
    "longitude",
    "road_name",
    "road_type",
    "local_authority_name",
    "all_motor_vehicles",
]

def convert():
    print(f"Reading CSV from: {CSV_PATH}")
    print("This might take 10-20 seconds...")
    
    start_time = time.time()
    
    # helper for chunk size if memory is tight, but 745MB is manageable on modern machines
    try:
        df = pd.read_csv(CSV_PATH, usecols=USE_COLS)
    except FileNotFoundError:
        print(f"ERROR: File not found at {CSV_PATH}")
        return

    # Clean columns
    df.columns = df.columns.str.strip().str.lower()
    
    print(f"CSV Loaded. Shape: {df.shape}. Converting to Parquet...")
    
    # Save as Parquet with Brotli compression (good balance of size/speed)
    df.to_parquet(PARQUET_PATH, engine="pyarrow", compression="brotli")
    
    elapsed = time.time() - start_time
    print(f"Conversion Complete! Saved to: {PARQUET_PATH}")
    print(f"Time taken: {elapsed:.2f} seconds")

if __name__ == "__main__":
    convert()
