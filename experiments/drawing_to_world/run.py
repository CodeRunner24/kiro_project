"""Combined drawing -> scene JSON -> Unreal fixture (drawing_combined.json) + overlay.

Uses the existing combined experiment: rectified map, Gemma raw objects and the model-read 50 x 30 m note.
No model is called here. Re-run: python -u experiments/drawing_to_world/run.py
"""
import hashlib
import json
import sys
import time
from pathlib import Path

import cv2
import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "apps/sketch_to_world"))
from extract import build_scene  # noqa: E402

SRC = ROOT / "experiments/combined_scene_route/artifacts"
OUT = HERE / "artifacts"
FIXTURE = ROOT / "unreal/SketchWorld/Content/Scenes/drawing_combined.json"


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    combined = json.loads((SRC / "combined.json").read_text(encoding="utf-8"))
    img = cv2.imread(str(SRC / "rectified.png"))
    t = time.perf_counter()
    scene, report = build_scene(img, combined["world_size_m"], combined["scale_source"], combined["objects"], original_prompt="",
                                source=dict(file="experiments/combined_scene_route/artifacts/input.png", sha256=combined["source_image"]["sha256"],
                                            synthetic_image=True, real_phone_photo=False, map_corners="manually marked (recorded in combined.json)"))
    report["cv_seconds"] = round(time.perf_counter() - t, 3)
    FIXTURE.write_text(json.dumps(scene, indent=2, ensure_ascii=False), encoding="utf-8")
    (OUT / "scene.json").write_text(json.dumps(scene, indent=2, ensure_ascii=False), encoding="utf-8")
    (OUT / "report.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    # Overlay: generated geometry drawn back on the rectified map.
    ov = img.copy(); W, H = scene["world_size_m"]; px = lambda p: (int(p[0] / W * img.shape[1]), int(p[1] / H * img.shape[0]))
    for e in scene["entities"]:
        if e["type"] == "terrain":
            continue
        if e["type"] == "road":
            cv2.polylines(ov, [np.array([px(p) for p in e["path_m"]])], False, (0, 90, 160), 3)
            continue
        c, s = px(e["center_m"]), (e["size_m"][0] / W * img.shape[1], e["size_m"][1] / H * img.shape[0])
        box = cv2.boxPoints(((c[0], c[1]), s, e.get("yaw_deg", 0))).astype(int)
        cv2.polylines(ov, [box], True, (40, 40, 40), 3); cv2.putText(ov, e["id"], (c[0] - 40, c[1]), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 0, 0), 2)
    if scene["route_m"]:
        cv2.polylines(ov, [np.array([px(p) for p in scene["route_m"]])], False, (255, 0, 255), 2)
    cv2.imwrite(str(OUT / "overlay.png"), ov)
    print(json.dumps(dict(entities=[(e["id"], e["center_m"], e["size_m"], e.get("yaw_deg", 0)) for e in scene["entities"]],
                          route=report.get("route"), objects=report["objects"], unsupported=report["unsupported"],
                          cv_seconds=report["cv_seconds"], fixture=str(FIXTURE.relative_to(ROOT)),
                          fixture_sha256=hashlib.sha256(FIXTURE.read_bytes()).hexdigest()), indent=1))


if __name__ == "__main__":
    main()
