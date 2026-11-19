"""Drawing 3 hybrid masks -> validated scene (11 types) -> Unreal fixture drawing_3.json."""
import json
import sys
from pathlib import Path

import cv2
import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "apps/sketch_to_world")); sys.path.insert(0, str(ROOT / "scripts"))
from extract import entities_from_masks, extract  # noqa: E402
from kiro_checks import validate_scene  # noqa: E402

A = HERE / "artifacts"
img = cv2.imread(str(A / "drawing.png")); masks = {}
for f in sorted((A / "hybrid").glob("final_*.png")):
    masks.setdefault(f.stem.split("_")[1], []).append((cv2.imread(str(f), 0) > 127).astype(np.uint8) * 255)
world = [80.0, 60.0]  # Gemma read "WORLD: 80 m x 60 m" in the verify step
ents = entities_from_masks(masks, world, img.shape)
_, route, _ = extract(img, world)
scene = dict(schema_version=2, scene_revision=1, base_revision=0, units="meters", world_size_m=world, scale_source="model_read_written_note",
             original_prompt="", description="Drawing 3: symbol language with legend; hybrid SAM 3.1 + Gemma geometry.",
             source_image=dict(file="experiments/drawing_3/artifacts/drawing.png", synthetic_image=True, made_by="code"), entities=ents, route_m=route)
err = validate_scene(scene)
assert not err, err
(ROOT / "unreal/SketchWorld/Content/Scenes/drawing_3.json").write_text(json.dumps(scene, indent=2), encoding="utf-8")
(A / "scene.json").write_text(json.dumps(scene, indent=2), encoding="utf-8")
from collections import Counter
print(Counter(e["type"] for e in ents), "trees", sum(len(e.get("tree_points_m", [])) for e in ents), "route pts", len(route))
