"""Hybrid masks (drawing 2) -> validated scene -> Unreal fixture drawing_hybrid_2.json + overlay.

    python experiments/hybrid_geometry/build_scene.py
"""
import json
import sys
from pathlib import Path

import cv2
import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "apps/sketch_to_world"))
sys.path.insert(0, str(ROOT / "scripts"))
from extract import entities_from_masks, extract, merge_semantics  # noqa: E402
from kiro_checks import validate_scene  # noqa: E402

D2 = HERE / "artifacts/drawing_2"
SRC = ROOT / "experiments/report_drawing_2/artifacts"
img = cv2.imread(str(SRC / "drawing.png"))
masks = {}
for f in sorted(D2.glob("final_*.png")):
    masks.setdefault(f.stem.split("_")[1], []).append((cv2.imread(str(f), 0) > 127).astype(np.uint8) * 255)
world = [60.0, 40.0]  # Gemma read "60 m x 40 m" (verify step and report_drawing_2 run)
ents = entities_from_masks(masks, world, img.shape)
_, route, _ = extract(img, world)  # red route stays CV
parsed = json.loads((SRC / "gemma.parsed.json").read_text(encoding="utf-8"))
merge_semantics(ents, [dict(type=o.get("type"), description=o.get("description", ""), material_key=o.get("material_key"), color_hex=o.get("color_hex"))
                       for o in parsed["objects"]])
scene = dict(schema_version=2, scene_revision=1, base_revision=0, units="meters", world_size_m=world,
             image_mapping=dict(image_size_px=[img.shape[1], img.shape[0]], origin="top_left", image_x_to_world="X", image_y_to_world="Y",
                                height_axis="Z", preserve_aspect_ratio=False),
             scale_source="model_read_written_note", original_prompt="", description="Hybrid geometry: SAM 3.1 + CV candidates verified by Gemma.",
             source_image=dict(file="experiments/report_drawing_2/artifacts/drawing.png", synthetic_image=True, made_by="code"), entities=ents, route_m=route)
err = validate_scene(scene)
assert not err, err
(ROOT / "unreal/SketchWorld/Content/Scenes/drawing_hybrid_2.json").write_text(json.dumps(scene, indent=2, ensure_ascii=False), encoding="utf-8")
(HERE / "artifacts/scene_hybrid_2.json").write_text(json.dumps(scene, indent=2, ensure_ascii=False), encoding="utf-8")
ov = img.copy(); W, H = world; px = lambda p: (int(p[0] / W * img.shape[1]), int(p[1] / H * img.shape[0]))
colors = dict(river=(200, 60, 0), bridge=(0, 0, 230), house=(200, 0, 200), forest=(0, 120, 0), road=(0, 80, 160))
for typ, ms in masks.items():
    for mk in ms:
        cnts, _ = cv2.findContours(mk, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
        cv2.drawContours(ov, cnts, -1, colors.get("forest" if typ == "tree" else typ, (0, 0, 0)), 3)
for e in ents:
    for p in e.get("tree_points_m", []):
        cv2.drawMarker(ov, px(p), (0, 0, 0), cv2.MARKER_CROSS, 18, 3)
cv2.imwrite(str(HERE / "artifacts/hybrid_overlay.png"), ov)
for e in ents:
    print(e["id"], e["center_m"], e["size_m"], e.get("yaw_deg", 0), len(e.get("tree_points_m", [])))
