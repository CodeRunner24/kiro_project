"""Record a moving-camera tour of each demo world, built from the landmarks in its scene.

Every tour is generated from runtime/frankenstein-demo/presets/<world>/scene.json:
  establish  a crane shot that sinks from above the map toward its center,
  follow     a chase camera behind the frozen PPO tester walking the drawn route,
  landmark   a sideways dolly past each drawn landmark (bridge, houses, stalls, well, tents, ...).
The tester walks the route the whole time, so tracking shots show a real Unreal episode.

    python -u experiments/frankenstein_film/record_world_tour.py market camp river rocky parkour

Takes land in runtime/award-evidence/frankenstein-film/tours/<world>/take-N/take.mp4 with tour-<world>.json.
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

import record_unreal as R  # CinemaTransport, shot(), PPO policy, Unreal paths

ROOT = R.ROOT
PRESETS = ROOT / "runtime/frankenstein-demo/presets"
OUT = R.HERE / "tours"
sys.path.insert(0, str(ROOT / "experiments/world_showcase"))
from showcase import landmarks  # noqa: E402  same landmark choice as the still showcase


def inside(p, W, H, margin=1.5):
    return [min(max(p[0], margin), W - margin), min(max(p[1], margin), H - margin), p[2]]


def tour_plan(scene, limit=4):
    W, H = scene["world_size_m"]
    big = max(W, H)
    center = [W * .5, H * .5, 0]
    shots = [R.shot("establish", 3.4, 62, [W * .5, H * 1.22, big * .62], [W * .52, H * 1.02, big * .34],
                    [W * .5, H * .42, 0], center)]
    for e in landmarks(scene, limit):
        sx, sy = e.get("size_m", [4, 4])[:2]
        span = max(sx, sy)
        tx, ty = e["center_m"][:2]
        tz = max((e["size_m"][2] if len(e.get("size_m", [])) > 2 else 2) * .45, .8)
        dist = min(max(span * 1.4 + 6, 9), 26)
        height = min(max(span * .4 + 2.6, 3.2), 11)
        best = None
        for turn in (0, -40, 40, -90, 90, 180):
            a = math.radians(135 + turn)
            ex, ey = tx + math.cos(a) * dist, ty + math.sin(a) * dist
            margin = min(ex, ey, W - ex, H - ey)
            if best is None or margin > best[0]:
                best = (margin, a)
            if margin >= 3:
                best = (margin, a)
                break
        a = best[1]
        # Slide perpendicular to the view so the landmark turns in front of the lens (parallax).
        px, py = -math.sin(a), math.cos(a)
        slide = min(dist * .35, 6)
        base = [tx + math.cos(a) * dist, ty + math.sin(a) * dist]
        start = inside([base[0] - px * slide, base[1] - py * slide, height + 1.2], W, H)
        end = inside([base[0] + px * slide, base[1] + py * slide, height], W, H)
        shots.append(R.shot(f"landmark-{e['id']}", 2.6, 58, start, end, [tx, ty, tz]))
    # Chase camera behind and above the tester, second, while the tester is still walking the route.
    shots.insert(1, R.shot("follow", 3.6, 66, [-7.0, 3.0, 3.8], [-4.6, 1.6, 2.6], [2.4, .2, .6], track_tester=True))
    return shots


def record(key, tries):
    scene_doc = json.loads((PRESETS / key / "scene.json").read_text(encoding="utf-8"))
    scene = {**scene_doc, "scene_revision": 1, "base_revision": 0}
    shots = tour_plan(scene)
    duration = sum(s["seconds"] for s in shots)
    size = (1920, 1080)
    # SketchRLComponent rejects reset positions within 1 m of the map edge; sketches often start the red line at the border.
    W, H = scene["world_size_m"]
    route = np.clip(np.asarray(scene["route_m"], dtype=float), [1.5, 1.5], [W - 1.5, H - 1.5])
    model = R.PPO.load(R.POLICY, device="cpu")
    errors = []
    for attempt in range(1, tries + 1):
        out = OUT / key / f"take-{attempt}"
        if (out / "take.mp4").is_file():
            print(f"{key}: keeping {out / 'take.mp4'}", flush=True)
            return
        out.mkdir(parents=True, exist_ok=True)
        shot_file = out / "shot-plan.json"
        shot_file.write_text(json.dumps(shots, indent=2), encoding="utf-8")
        started = default_timer()
        try:
            tr = R.CinemaTransport(out, shot_file, size)
            try:
                env = R.InlineSceneEnv(tr, route, np.array(R.pilot.resample(route)), json.dumps(scene, separators=(",", ":")))
                obs, _ = env.reset(seed=0)
                done = False
                for _ in tqdm(range(int(np.ceil(duration / R.STEP)) + 2), desc=f"{key} tour", unit="policy step", file=sys.stdout):
                    action = np.zeros(2) if done else model.predict(obs, deterministic=True)[0]
                    obs, _, success, timeout, _ = env.step(action)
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
            data = dict(world=key, source=str(PRESETS / key / "scene.json"), scene_sha256=R.scene_sha256(scene_doc),
                        clip=str(mp4), clip_hash=digest, frames=len(frames), starts=marks, shots=shots,
                        controller="frozen PPO", wall_s=round(default_timer() - started, 2), errors=errors)
            (OUT / f"tour-{key}.json").write_text(json.dumps(data, indent=2), encoding="utf-8")
            for frame in frames:
                frame.unlink()
            print(f"{key}: {len(frames)} frames · {mp4}", flush=True)
            return
        except (OSError, RuntimeError, subprocess.CalledProcessError) as error:
            errors.append(repr(error))
            print(f"{key}: take {attempt} failed: {error!r}", flush=True)
    raise RuntimeError(f"{key}: {errors}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("worlds", nargs="+")
    parser.add_argument("--tries", type=int, default=2)
    parser.add_argument("--plan-only", action="store_true", help="print the generated shot plans and exit")
    args = parser.parse_args()
    for key in args.worlds:
        if args.plan_only:
            doc = json.loads((PRESETS / key / "scene.json").read_text(encoding="utf-8"))
            for s in tour_plan(doc):
                print(key, json.dumps(s))
            continue
        record(key, args.tries)
