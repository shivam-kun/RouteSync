"""Quick test for data_loader module."""
import sys
import time
import traceback

try:
    print("Starting CSV load...", flush=True)
    start = time.time()
    from data_loader import get_delivery_points, sample_delivery_points
    pts = get_delivery_points()
    elapsed = time.time() - start
    print(f"Loaded {len(pts)} delivery points in {elapsed:.1f}s", flush=True)
    if pts:
        for p in pts[:3]:
            print(p, flush=True)
        print("---", flush=True)
        sampled = sample_delivery_points(5)
        print(f"Sampled {len(sampled)} points", flush=True)
        for p in sampled:
            print(p, flush=True)
    else:
        print("WARNING: No points found in bounding box!", flush=True)
except Exception as e:
    traceback.print_exc()
    sys.exit(1)
