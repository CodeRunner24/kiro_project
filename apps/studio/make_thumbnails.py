"""Variant card thumbnails for the Studio 'Your choices' step (R-19c).

Every thumbnail is a viewport capture rendered by the open SketchWorld Unreal Editor (5.8) through Unreal's own MCP server:
the hand-written fixture variants_v1.json is synced into the editor level (transient actors, apps/world_mcp/editor_sync.py),
the camera is moved to each variant's entity, and EditorAppToolset.CaptureViewport returns the engine image
(exception: the two tower cards, see GAME_CROPS).
Output: apps/studio/assets/variants/<group>_<variant>.png + thumbnails.json (camera pose, sha256 of every capture).
Needs the editor open (port 8001). The editor map is not saved.

    python apps/studio/make_thumbnails.py
"""
import hashlib
import json
import math
import sys
import time
from pathlib import Path

import cv2
import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "apps/world_mcp"))
from editor_sync import APP, NO_ANNOTATIONS, EditorSync  # noqa: E402

FIXTURE = ROOT / "unreal/SketchWorld/Content/Scenes/variants_v1.json"
OUT = HERE / "assets/variants"
# variant group -> {variant: entity id in variants_v1.json}. terrain and meadow share the ground variants.
SOURCES = {
    "ground": dict(lawn="meadow_lawn", meadow_flowers="meadow_flowers", dry_grass="meadow_dry", autumn="meadow_autumn"),
    "forest": dict(oak="forest_oak", pine="forest_pine", autumn="forest_autumn", mixed="forest_mixed"),
    "house": dict(wood="house_wood", stone="house_stone", brick="house_brick"),
    "bridge": dict(wood="bridge_wood", stone="bridge_stone"),
    "road": dict(dirt="road_dirt", cobble="road_cobble"),
    "tower": dict(stone_square="tower_square", hexagon="tower_hex"),
}
SIZE = 200
# The square tower does not appear in the editor viewport captures (its shadow does; cause not investigated), so both
# tower cards are pixel crops of the real -game perspective render of the same fixture (R-19b evidence, read-only).
GAME_RENDER = ROOT / "experiments/variants/artifacts/variants_v1_perspective/baseline_unreal.png"
GAME_CROPS = {"tower_stone_square.png": [705, 340, 815, 450], "tower_hexagon.png": [828, 340, 938, 450]}
STEEP = ("ground", "road", "bridge")   # flat things: look almost straight down; buildings and trees: 50 deg to show walls


def pose(e, group):
    """Camera looking at the entity from the south (larger y), in Unreal cm/deg."""
    (x, y, _), (sx, sy, sz) = e["center_m"], e["size_m"]
    span = sy if group == "road" else max(sx, sy)   # roads are long: frame their width
    d = span * 1.25 + (8.0 if group in ("tower", "road") else 3.0)
    pitch = 70.0 if group in STEEP else 35.0 if group == "tower" else 45.0
    tz = sz * (0.5 if group == "tower" else 0.4) if group in ("house", "tower", "forest") else 0.0
    eye = (x, y + d * math.cos(math.radians(pitch)), tz + d * math.sin(math.radians(pitch)))
    return dict(location=dict(x=eye[0] * 100, y=eye[1] * 100, z=eye[2] * 100),
                rotation=dict(pitch=-pitch, yaw=-90.0, roll=0.0), scale=dict(x=1.0, y=1.0, z=1.0))


def main():
    scene = json.loads(FIXTURE.read_text(encoding="utf-8"))
    by_id = {e["id"]: e for e in scene["entities"]}
    sync = EditorSync()
    t0 = time.perf_counter()
    res = sync.sync(scene)
    if "error" in res or not res.get("verified"):
        sys.exit(f"editor sync failed: {res}")
    OUT.mkdir(parents=True, exist_ok=True); index = {}
    for group, variants in SOURCES.items():
        for variant, eid in variants.items():
            name = f"{group}_{variant}.png"
            if name in GAME_CROPS:
                a, b, c, d = GAME_CROPS[name]; im = cv2.imread(str(GAME_RENDER))
                cv2.imwrite(str(OUT / name), cv2.resize(im[b:d, a:c], (SIZE, SIZE), interpolation=cv2.INTER_CUBIC))
                index[name] = dict(entity=eid, source=str(GAME_RENDER.relative_to(ROOT)).replace("\\", "/"), crop_px=[a, b, c, d],
                                   source_sha256=hashlib.sha256(GAME_RENDER.read_bytes()).hexdigest(),
                                   thumbnail_sha256=hashlib.sha256((OUT / name).read_bytes()).hexdigest())
                continue
            xf = pose(by_id[eid], group)
            sync.editor.call(APP, "SetCameraTransform", transform=xf)
            cap = sync.editor.call(APP, "CaptureViewport", captureTransform=xf, bShowUI=False, annotations=NO_ANNOTATIONS)
            raw = __import__("base64").b64decode(cap["image"]["data"])
            im = cv2.imdecode(np.frombuffer(raw, np.uint8), cv2.IMREAD_COLOR); h, w = im.shape[:2]; s = min(h, w)
            sq = im[(h - s) // 2:(h + s) // 2, (w - s) // 2:(w + s) // 2]
            cv2.imwrite(str(OUT / name), cv2.resize(sq, (SIZE, SIZE), interpolation=cv2.INTER_AREA))
            index[name] = dict(entity=eid, camera=xf, capture_px=[w, h], capture_sha256=hashlib.sha256(raw).hexdigest(),
                               thumbnail_sha256=hashlib.sha256((OUT / name).read_bytes()).hexdigest())
    meta = dict(fixture=str(FIXTURE.relative_to(ROOT)).replace("\\", "/"), sync=dict(verified=res["verified"], wall_s=res["wall_s"]),
                note="Unreal Editor viewport captures (EditorAppToolset.CaptureViewport) of a hand-written fixture, center-cropped to a "
                     "square; the two tower cards are crops of the -game perspective render of the same fixture",
                wall_s=round(time.perf_counter() - t0, 1), thumbnails=index)
    (OUT / "thumbnails.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")
    print(len(index), "thumbnails ->", OUT, meta["wall_s"], "s")


if __name__ == "__main__":
    main()
