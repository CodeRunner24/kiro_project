"""Compare CV-only vs hybrid (SAM -> Gemma verify -> SAM refine) masks on drawing 2 against the known truth.

    python experiments/hybrid_geometry/compare.py
"""
import json
import sys
from pathlib import Path

import cv2
import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "apps/sketch_to_world"))
sys.path.insert(0, str(ROOT / "experiments/gemma_accuracy"))
from extract import extract  # noqa: E402
from run import truth_boxes, iou  # noqa: E402

D2 = HERE / "artifacts/drawing_2"
img = cv2.imread(str(ROOT / "experiments/report_drawing_2/artifacts/drawing.png")); H, W = img.shape[:2]
truth = truth_boxes()


def best(preds, boxes):
    vals, preds = [], list(preds)
    for tb in boxes:
        p = max(preds, key=lambda q: iou(q, tb), default=None)
        vals.append(round(iou(p, tb), 3) if p else 0.0)
        if p: preds.remove(p)
    return vals


# CV-only: entity rectangles in px
ents, _, _ = extract(img, [60, 40]); sx, sy = W / 60, H / 40; cvb = {}
for e in ents:
    if e["type"] == "terrain": continue
    if e["type"] == "road":
        p = np.array(e["path_m"]) * [sx, sy]; r = e["width_m"] * sx / 2
        cvb.setdefault("road", []).append([p[:, 0].min() - r, p[:, 1].min() - r, p[:, 0].max() + r, p[:, 1].max() + r]); continue
    c = (e["center_m"][0] * sx, e["center_m"][1] * sy); s = (e["size_m"][0] * sx, e["size_m"][1] * sy)
    box = cv2.boxPoints((c, s, e.get("yaw_deg", 0)))
    cvb.setdefault(e["type"], []).append([*box.min(0), *box.max(0)])

# Hybrid: final masks per type
hyb = {}
for f in sorted(D2.glob("final_*.png")):
    typ = f.stem.split("_")[1]; m = cv2.imread(str(f), 0); ys, xs = np.nonzero(m)
    hyb.setdefault("forest" if typ == "tree" else typ, []).append([xs.min(), ys.min(), xs.max(), ys.max()])
if "forest" in hyb and len(hyb["forest"]) > 1:   # trees + forest region -> one forest footprint
    a = np.array(hyb["forest"]); hyb["forest"] = [[a[:, 0].min(), a[:, 1].min(), a[:, 2].max(), a[:, 3].max()]]

rows = {}
for name, boxes in (("cv_only", cvb), ("hybrid", hyb)):
    per = {t: best(boxes.get(t, []), tb) for t, tb in truth.items()}
    flat = [v for vs in per.values() for v in vs]
    rows[name] = dict(per_type=per, mean_iou=round(float(np.mean(flat)), 3))
prev = json.loads((ROOT / "experiments/gemma_accuracy/artifacts/results.json").read_text(encoding="utf-8"))
rows["gemma_B2_grid_structured"] = {k: prev["B2_grid_structured"][k] for k in ("per_type", "mean_iou")}
rows["hybrid_log"] = json.loads((D2 / "hybrid_log.json").read_text(encoding="utf-8"))["steps"][-1]
(HERE / "artifacts/compare.json").write_text(json.dumps(rows, indent=2, ensure_ascii=False, default=float), encoding="utf-8")
for k in ("gemma_B2_grid_structured", "cv_only", "hybrid"):
    print(k, rows[k]["mean_iou"], rows[k]["per_type"])
print("hybrid kept", rows["hybrid_log"]["kept"], "missing", rows["hybrid_log"]["missing"], "refined", rows["hybrid_log"]["refined"])
