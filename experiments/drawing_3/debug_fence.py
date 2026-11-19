import sys
from pathlib import Path

import cv2
import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "apps/sketch_to_world"))
from extract import thin, prune  # noqa: E402
from photo_path import ordered_line  # noqa: E402

for f in sorted((Path(__file__).parent / "artifacts/hybrid").glob("final_fence_*.png")):
    mk = (cv2.imread(str(f), 0) > 127).astype(np.uint8) * 255
    joined = cv2.dilate(mk, np.ones((25, 25), np.uint8)); sk = prune(thin(joined > 0), 8)
    n, _ = cv2.connectedComponents(joined)
    try:
        _, pts = ordered_line(sk); print(f.name, "ok", len(pts))
    except Exception as e:
        print(f.name, "components", n - 1, "skeleton px", int(sk.sum()), "error", str(e)[:80])
