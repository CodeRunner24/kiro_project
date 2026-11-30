"""Capture each demo world from the player's height, one shot per drawn landmark.

For every preset in runtime/frankenstein-demo/presets/<world>/ this script:
  1. picks the landmarks the drawing shows (bridge, houses, stalls, well, tents, ...),
  2. places a camera 3/4 behind each landmark at eye/drone height, inside the map,
  3. renders the shot with the packaged Unreal player (-SketchCapturePose),
  4. crops the same region from the drawing so the page can show "drawn -> built".

    python -u experiments/world_showcase/showcase.py [world ...] [--res 1600x1200] [--force]

Outputs: runtime/world-showcase/<world>/{shots.json, <shot>.png, <shot>-drawing.png, compare.jpg}
"""
import argparse
import hashlib
import json
import math
import subprocess
import sys
import time
from pathlib import Path

import cv2
import numpy as np

ROOT = Path(__file__).resolve().parents[2]
PRESETS = ROOT / "runtime/frankenstein-demo/presets"
OUT = ROOT / "runtime/world-showcase"
PLAYER = ROOT / "runtime/player-win64-r3/Windows/SketchWorld"
EXE = PLAYER / "Binaries/Win64/SketchWorld.exe"
WORLDS = ("market", "camp", "river", "rocky", "parkour")

# Landmarks in the order a viewer looks for them. Ground cover (terrain, road, meadow) is context, not a subject.
PRIORITY = ("bridge", "house", "stall", "well", "windmill", "watermill", "tent", "campfire", "tower", "lake",
            "field", "hill", "rock", "fence", "forest", "checkpoint", "collectible", "lamp")
LABELS = dict(bridge="Bridge over the river", house="House", stall="Market stall", well="Well", windmill="Windmill",
              watermill="Watermill", tent="Tent", campfire="Campfire", tower="Tower", lake="Lake", field="Field",
              hill="Hill", rock="Rocks", fence="Fence", forest="Forest", checkpoint="Checkpoint",
              collectible="Collectible", lamp="Lamp")


def read(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def landmarks(scene, limit):
    """One entity per type first (so a world with 17 rocks still shows its houses), then repeats."""
    ents = [e for e in scene["entities"] if e["type"] in PRIORITY and e.get("center_m")]
    ents.sort(key=lambda e: (PRIORITY.index(e["type"]), -max(e.get("size_m", [1, 1])[:2])))
    first, rest, seen = [], [], set()
    for e in ents:
        (rest if e["type"] in seen else first).append(e)
        seen.add(e["type"])
    return (first + rest)[:limit]


def pose_for(entity, world, *, overview=False):
    """Camera (x, y, z, pitch, yaw) in meters/degrees. Map +y points down the drawing, like Unreal +Y."""
    W, H = world
    if overview:
        target = (W * .5, H * .48, 0.0)
        eye = (W * .5, H * 1.18, max(W, H) * .42)
    else:
        sx, sy = entity.get("size_m", [4, 4, 3])[:2]
        sz = entity.get("size_m", [4, 4, 3])[2] if len(entity.get("size_m", [])) > 2 else 3
        span = max(sx, sy)
        dist = min(max(span * 1.5 + 7, 10), 32)
        height = min(max(span * .45 + 3.5, 4), 14)
        tx, ty = entity["center_m"][:2]
        target = (tx, ty, max(sz * .45, .8))
        best = None
        # Prefer a south-west 3/4 view; rotate if that puts the camera outside the map.
        for turn in (0, -40, 40, -90, 90, 180, -135, 135):
            a = math.radians(135 + turn)  # from target toward +y (down the page) and -x
            ex, ey = tx + math.cos(a) * dist, ty + math.sin(a) * dist
            margin = min(ex, ey, W - ex, H - ey)
            if best is None or margin > best[0] + 4 or (margin >= 2 and best[0] < 2):
                best = (margin, (ex, ey))
            if margin >= 2:
                best = (margin, (ex, ey))
                break
        eye = (*best[1], height)
    dx, dy, dz = target[0] - eye[0], target[1] - eye[1], target[2] - eye[2]
    yaw = math.degrees(math.atan2(dy, dx))
    pitch = math.degrees(math.atan2(dz, math.hypot(dx, dy)))
    return [round(eye[0], 2), round(eye[1], 2), round(eye[2], 2), round(pitch, 2), round(yaw, 2)]


def drawing_crop(drawing, entity, world, out):
    h, w = drawing.shape[:2]
    W, H = world
    sx, sy = entity.get("size_m", [6, 6])[:2]
    half = max(sx, sy) * .5 + 6
    cx, cy = entity["center_m"][:2]
    x0, x1 = int(max(cx - half, 0) / W * w), int(min(cx + half, W) / W * w)
    y0, y1 = int(max(cy - half, 0) / H * h), int(min(cy + half, H) / H * h)
    crop = drawing[y0:max(y1, y0 + 8), x0:max(x1, x0 + 8)]
    cv2.imwrite(str(out), crop)


def capture(scene, pose, png_out, res, log_dir):
    """Render one pose with the packaged player. The scene goes in as a loose fixture next to the pak."""
    fixture = PLAYER / "Content/Scenes" / f"showcase_{hashlib.sha1(png_out.as_posix().encode()).hexdigest()[:10]}.json"
    work = log_dir / png_out.stem
    work.mkdir(parents=True, exist_ok=True)
    rx, ry = res
    command = [str(EXE), "-RenderOffscreen", "-Unattended", "-NoSound", "-NoScreenMessages", "-ForceRes",
               f"-ResX={rx}", f"-ResY={ry}", "-handleensurepercent=0", f"-SketchBaseline={fixture.name}",
               f"-SketchRevision={fixture.name}", "-SketchCaptureView=perspective",
               f"-SketchCapturePose={','.join(str(v) for v in pose)}",
               f"-SketchCaptureDir={work}", f"-abslog={work / 'engine.log'}"]
    fixture.write_text(json.dumps(scene), encoding="utf-8")
    try:
        subprocess.run(command, cwd=EXE.parent, timeout=120, check=True)
    finally:
        fixture.unlink(missing_ok=True)
    png = work / "baseline_unreal.png"
    if not png.is_file():
        raise RuntimeError(f"Unreal did not write {png}; see {work / 'engine.log'}")
    png.replace(png_out)


def label(img, text, sub=None):
    out = img.copy()
    h, w = out.shape[:2]
    band = int(h * .12)
    cv2.rectangle(out, (0, h - band), (w, h), (24, 28, 22), -1)
    cv2.putText(out, text, (int(w * .03), h - int(band * .45)), cv2.FONT_HERSHEY_DUPLEX, h / 900, (178, 255, 150), 2, cv2.LINE_AA)
    if sub:
        cv2.putText(out, sub, (int(w * .03), h - int(band * .1)), cv2.FONT_HERSHEY_SIMPLEX, h / 1500, (220, 230, 220), 1, cv2.LINE_AA)
    return out


def compare_sheet(folder, shots):
    rows = []
    for s in shots:
        ue = cv2.imread(str(folder / s["unreal"]))
        ue = cv2.resize(ue, (640, 480), interpolation=cv2.INTER_AREA)
        if s.get("drawing"):
            dr = cv2.imread(str(folder / s["drawing"]))
            scale = 480 / dr.shape[0]
            dr = cv2.resize(dr, (min(int(dr.shape[1] * scale), 640), 480), interpolation=cv2.INTER_AREA)
            pad = np.full((480, 640, 3), 245, np.uint8)
            x0 = (640 - dr.shape[1]) // 2
            pad[:, x0:x0 + dr.shape[1]] = dr
            dr = pad
        else:
            dr = np.full((480, 640, 3), 245, np.uint8)
        rows.append(np.hstack([label(dr, "Drawn", s["label"]), label(ue, "Built in Unreal", s["label"])]))
    cv2.imwrite(str(folder / "compare.jpg"), np.vstack(rows), [cv2.IMWRITE_JPEG_QUALITY, 85])


def run_world(key, res, limit, force):
    preset = PRESETS / key
    scene = read(preset / "scene.json")
    drawing = cv2.imread(str(preset / "drawing.png"))
    world = scene["world_size_m"]
    folder = OUT / key
    folder.mkdir(parents=True, exist_ok=True)
    plan = [dict(id="overview", type="overview", label="The whole map", entity=None,
                 pose=pose_for(None, world, overview=True))]
    for e in landmarks(scene, limit):
        plan.append(dict(id=e["id"], type=e["type"], label=f"{LABELS[e['type']]} ({e['id']})", entity=e,
                         pose=pose_for(e, world)))
    shots = []
    for i, s in enumerate(plan, 1):
        png = folder / f"{s['id']}.png"
        started = time.perf_counter()
        if force or not png.is_file():
            print(f"[{key} {i}/{len(plan)}] {s['id']:16} pose {s['pose']}", flush=True)
            capture(scene, s["pose"], png, res, OUT / "_work" / key)
            print(f"[{key} {i}/{len(plan)}] {s['id']:16} done in {time.perf_counter() - started:.1f} s", flush=True)
        else:
            print(f"[{key} {i}/{len(plan)}] {s['id']:16} kept", flush=True)
        row = dict(id=s["id"], type=s["type"], label=s["label"], pose=s["pose"], unreal=png.name)
        if s["entity"] is not None:
            drawing_crop(drawing, s["entity"], world, folder / f"{s['id']}-drawing.png")
        else:
            cv2.imwrite(str(folder / f"{s['id']}-drawing.png"), drawing)
        row["drawing"] = f"{s['id']}-drawing.png"
        shots.append(row)
    (folder / "shots.json").write_text(json.dumps(dict(world=key, scene_types=sorted({e["type"] for e in scene["entities"]}),
                                                       shots=shots), indent=2), encoding="utf-8")
    compare_sheet(folder, shots)
    print(f"[{key}] {len(shots)} shots · {folder / 'compare.jpg'}", flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("worlds", nargs="*", default=list(WORLDS))
    parser.add_argument("--res", default="1600x1200")
    parser.add_argument("--limit", type=int, default=4, help="landmark shots per world (plus one overview)")
    parser.add_argument("--force", action="store_true")
    args = parser.parse_args()
    if not EXE.is_file():
        sys.exit(f"Packaged player missing: {EXE}")
    res = tuple(int(v) for v in args.res.split("x"))
    t = time.perf_counter()
    for key in args.worlds:
        run_world(key, res, args.limit, args.force)
    print(f"All worlds done in {(time.perf_counter() - t) / 60:.1f} min", flush=True)


if __name__ == "__main__":
    main()
