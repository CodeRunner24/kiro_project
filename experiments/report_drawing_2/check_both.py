"""Regression check: the extractor on both test drawings (prints bridge/road/house geometry)."""
import sys
from pathlib import Path

import cv2

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "apps/sketch_to_world"))
from extract import extract  # noqa: E402

for f, w in [("experiments/combined_scene_route/artifacts/rectified.png", [50, 30]),
             ("experiments/report_drawing_2/artifacts/drawing.png", [60, 40])]:
    ents, route, rep = extract(cv2.imread(str(ROOT / f)), w)
    print(f.split("/")[1])
    for e in ents:
        if e["type"] in ("bridge", "road", "house", "river"):
            print("  ", e["id"], e["center_m"], e["size_m"], "yaw", e.get("yaw_deg", 0))
    print("   route", rep.get("route"))
