"""Record cinematic Unreal takes: a moving-camera tour of each demo world, and the bridge hook.

Camera plans are generated from the scene (SketchRLComponent film shots: Catmull-Rom paths, orbits, zooms and
heading-aware chase cameras) while the frozen PPO tester walks the drawn route, so every tracking shot is a real
Unreal episode.

    python -u experiments/frankenstein_film/record_world_tour.py market camp river rocky parkour
    python -u experiments/frankenstein_film/record_world_tour.py --bridge          # drawing_rev_b r2 fall, r3 crossing
    python -u experiments/frankenstein_film/record_world_tour.py market --plan-only

Takes land in runtime/award-evidence/frankenstein-film/tours/<name>/take-N/take.mp4 with tour-<name>.json.
"""
import argparse
import hashlib
import json
import math
import re
import subprocess
import sys
from timeit import default_timer

import numpy as np
from tqdm import tqdm

import record_unreal as R  # CinemaTransport, PPO policy, Unreal paths

ROOT = R.ROOT
R.BASE = ROOT / "unreal/SketchWorld/SketchWorld.uproject"  # the main project carries the cinematic camera and backdrop
PRESETS = ROOT / "runtime/frankenstein-demo/presets"
OUT = R.HERE / "tours"
sys.path.insert(0, str(ROOT / "experiments/world_showcase"))
from showcase import landmarks  # noqa: E402  same landmark choice as the still showcase


def shot(name, seconds, fov, **kw):
    """Film shot for SketchRLComponent. Positions in meters; eye_start/look_start are required by the loader."""
    eye = kw.get("eye_path", [kw.get("eye_start", [0, 0, 0])])
    look = kw.get("look_path", [kw.get("look_start", [0, 0, 0])])
    row = dict(name=name, seconds=seconds, fov=fov, eye_start=eye[0], eye_end=eye[-1], look_start=look[0], look_end=look[-1],
               track_tester=False)
    row.update(kw)
    return row


def size(e):
    s = e.get("size_m", [4, 4, 3])
    return max(s[0], s[1]), (s[2] if len(s) > 2 else 3)


def tour_plan(scene, limit=4):
    W, H = scene["world_size_m"]
    big = max(W, H)
    c = [W * .5, H * .5, 0]
    plan = [
        # Drone reveal: from beyond the south tree line, over the trees, sinking toward the map while the lens tightens.
        shot("establish", 4.2, 72, fov_end=58, ease="cubic",
             eye_path=[[W * .38, H + 46, big * .7], [W * .46, H + 14, big * .5], [W * .55, H * .95, big * .32], [W * .6, H * .82, big * .22]],
             look_path=[[W * .5, H * .3, 0], [W * .5, H * .4, 0], c, [W * .52, H * .52, 0]]),
        # Chase: behind the tester, turning with it, easing in from a high three-quarter angle.
        shot("follow", 3.8, 64, fov_end=58, track_tester=True, follow_heading=True,
             eye_path=[[-8.0, 3.5, 5.0], [-6.0, 1.8, 3.2], [-4.6, .6, 2.3]], look_path=[[3, 0, .4], [3.2, 0, .7]]),
    ]
    for i, e in enumerate(landmarks(scene, limit)):
        span, height = size(e)
        tx, ty = e["center_m"][:2]
        tz = max(height * .45, .8)
        start = math.degrees(math.atan2(H * .5 - ty, W * .5 - tx)) + 160  # start roughly from the outside of the map
        if i < 2:
            r = min(max(span * 1.7 + 7, 10), 28)
            plan.append(shot(f"landmark-{e['id']}", 3.2, 52, fov_end=46, ease="smooth",
                             orbit=dict(center=[tx, ty, tz], radius_start=r, radius_end=r * .78, height_start=r * .6 + 2.5,
                                        height_end=r * .35 + 2.5, angle_start=start, angle_end=start + 70)))
        else:
            r = min(max(span * 1.4 + 6, 9), 24)
            a0, a1 = math.radians(start), math.radians(start + 55)
            arc = [[tx + math.cos(a) * r * k, ty + math.sin(a) * r * k, h] for a, k, h in
                   ((a0, 1.15, 3.6), ((a0 + a1) / 2, 1.0, 2.8), (a1, 1.05, 3.4))]
            plan.append(shot(f"landmark-{e['id']}", 2.8, 56, fov_end=50, ease="smooth", eye_path=arc,
                             look_path=[[tx, ty, tz + .6], [tx, ty, tz]]))
    # Hero: low and in front of the tester, looking back up at it as it walks toward the lens.
    plan.append(shot("hero", 3.2, 48, fov_end=42, track_tester=True, follow_heading=True,
                     eye_path=[[7.0, -4.5, 1.6], [5.6, -3.4, 1.4]], look_path=[[0, 0, .9], [0, 0, .8]]))
    return plan


def bridge_plan(fall):
    """drawing_rev_b: the hook. Chase onto the bridge, then a side angle that shows the fall or the far bank."""
    plan = [shot("chase", 2.6 if fall else 3.0, 66, fov_end=60, track_tester=True, follow_heading=True,
                 eye_path=[[-7.5, 2.8, 4.2], [-5.2, 1.2, 2.8]], look_path=[[3.5, 0, .4], [3.5, 0, .6]]),
            shot("side", 2.4 if fall else 2.6, 58, fov_end=52, track_tester=True, follow_heading=True,
                 eye_path=[[1.5, -6.5, 2.2], [3.0, -5.5, 1.6]], look_path=[[1.5, 0, -.2], [2.5, 0, .3]])]
    if not fall:
        plan.append(shot("front", 2.4, 50, fov_end=44, track_tester=True, follow_heading=True,
                         eye_path=[[6.0, 2.5, .8], [4.5, 1.8, .9]], look_path=[[0, 0, 1.2]]))
    return plan


def record(name, scene, route, shots, tries=2):
    duration = sum(s["seconds"] for s in shots)
    size_px = (1920, 1080)
    model = R.PPO.load(R.POLICY, device="cpu")
    errors = []
    for attempt in range(1, tries + 1):
        out = OUT / name / f"take-{attempt}"
        if (out / "take.mp4").is_file():
            print(f"{name}: keeping {out / 'take.mp4'}", flush=True)
            return
        out.mkdir(parents=True, exist_ok=True)
        shot_file = out / "shot-plan.json"
        shot_file.write_text(json.dumps(shots, indent=2), encoding="utf-8")
        started = default_timer()
        result = None
        try:
            tr = R.CinemaTransport(out, shot_file, size_px)
            try:
                env = R.InlineSceneEnv(tr, route, np.array(R.pilot.resample(route)), json.dumps(scene, separators=(",", ":")))
                obs, _ = env.reset(seed=0)
                done = False
                for _ in tqdm(range(int(np.ceil(duration / R.STEP)) + 2), desc=f"{name}", unit="policy step", file=sys.stdout):
                    action = np.zeros(2) if done else model.predict(obs, deterministic=True)[0]
                    obs, _, success, timeout, info = env.step(action)
                    if (success or timeout) and not done:
                        result = info.get("result")
                    done = done or success or timeout
            finally:
                tr.close()
            log = (out / "engine.log").read_text(encoding="utf-8", errors="replace")
            marks = [(n, int(f)) for n, f in re.findall(r"SketchFilm ([-\w]+) starts at capture frame (\d+)", log)]
            frames = sorted((out / "frames").glob("frame_*.bmp"))
            if [s["name"] for s in shots] != [n for n, _ in marks]:
                raise RuntimeError(f"shot marks {marks}")
            if not frames or abs(len(frames) - duration * 60) > 3:
                raise RuntimeError(f"{len(frames)} frames for {duration:.2f} s")
            mp4 = out / "take.mp4"
            subprocess.run([R.FFMPEG, "-v", "error", "-y", "-framerate", "60", "-i", str(out / "frames/frame_%05d.bmp"),
                            "-c:v", "h264_nvenc", "-preset", "p6", "-tune", "hq", "-cq", "15", "-pix_fmt", "yuv420p", str(mp4)],
                           check=True)
            digest = hashlib.sha256(mp4.read_bytes()).hexdigest()
            data = dict(name=name, scene_sha256=R.scene_sha256(scene), clip=str(mp4), clip_hash=digest, frames=len(frames),
                        starts=marks, shots=shots, controller="frozen PPO", result=result,
                        wall_s=round(default_timer() - started, 2), errors=errors)
            (OUT / f"tour-{name}.json").write_text(json.dumps(data, indent=2), encoding="utf-8")
            for frame in frames:
                frame.unlink()
            print(f"{name}: {len(frames)} frames · result {result} · {mp4}", flush=True)
            return
        except (OSError, RuntimeError, subprocess.CalledProcessError) as error:
            errors.append(repr(error))
            print(f"{name}: take {attempt} failed: {error!r}", flush=True)
    raise RuntimeError(f"{name}: {errors}")


def preset(key):
    scene = json.loads((PRESETS / key / "scene.json").read_text(encoding="utf-8"))
    scene = {**scene, "scene_revision": 1, "base_revision": 0}
    W, H = scene["world_size_m"]
    route = np.clip(np.asarray(scene["route_m"], dtype=float), [1.5, 1.5], [W - 1.5, H - 1.5])
    return scene, route


def bridge_scene(revision):
    sys.path.insert(0, str(ROOT / "apps/world_mcp"))
    from world_store import WorldStore
    store = WorldStore()
    scene = store.base("drawing_rev_b", revision)
    for e in scene["entities"]:
        e.update(store.overrides("drawing_rev_b").get(e["id"], {}))
    fixture = ROOT / "unreal/SketchWorld/Content/Scenes/drawing_rev_b.json"
    route = json.loads(fixture.read_text(encoding="utf-8")).get("route_m") if fixture.is_file() else None
    return scene, np.array(route or scene["route_m"], dtype=float)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("worlds", nargs="*")
    parser.add_argument("--bridge", action="store_true", help="record the drawing_rev_b fall (r2) and crossing (r3)")
    parser.add_argument("--tries", type=int, default=2)
    parser.add_argument("--plan-only", action="store_true")
    args = parser.parse_args()
    for key in args.worlds:
        scene, route = preset(key)
        plan = tour_plan(scene)
        if args.plan_only:
            for s in plan:
                print(key, json.dumps(s))
            continue
        record(key, scene, route, plan, args.tries)
    if args.bridge:
        for revision, fall in ((2, True), (3, False)):
            scene, route = bridge_scene(revision)
            record(f"bridge-r{revision}", scene, route, bridge_plan(fall), args.tries)
