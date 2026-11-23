"""R-31 ghost runners: replay the 10 recorded learned-PPO (ppo_jump) runs of drawing 2-B r2 and r3 at once in rendered Unreal.

A replay of recorded traces (playtest_report_v2 jobs), not a new run: Unreal shows ASketchGhostReplay ghosts
(-SketchGhosts=<json>) moving along the recorded positions; no physics and no controller run.
    python -u experiments/ghost_runners/ghosts.py [r2] [r3]
Outputs artifacts/<label>/: <label>.mp4, contact_sheet.png, ghosts.json (replay input), record.json, engine.log (git-ignored).
"""
import datetime
import json
import re
import subprocess
import sys
import time
from pathlib import Path

import cv2
import imageio_ffmpeg
import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "apps/world_mcp"))
from world_store import WorldStore, scene_sha256  # noqa: E402

ENGINE = Path("D:/epic/UE_5.8/Engine/Binaries/Win64/UnrealEditor.exe")
PROJECT = ROOT / "unreal/SketchWorld/SketchWorld.uproject"
SCENES = ROOT / "unreal/SketchWorld/Content/Scenes"
FONT = "apps/studio/assets/fonts/Fredoka-wdth-wght.ttf"  # OFL; relative to ROOT (ffmpeg runs with cwd=ROOT)
FFMPEG = imageio_ffmpeg.get_ffmpeg_exe()  # same binary as experiments/rl_video/record.py FFMPEG
PV2 = ROOT / "experiments/playtest_report_v2/artifacts"
JOBS = {"r2": ("drawing_rev_b", 2, PV2 / "drawing_rev_b_r2/db7f9b5deb644d6290c5066ee3e1e69c"),
        "r3": ("drawing_rev_b", 3, PV2 / "drawing_rev_b_r3/bc13ea0addc646198101b477b041df22")}
CONTROLLER = "ppo_jump"
START_DELAY_S = 2.0
CROP = "crop=960:720:160:0"
GHOST_LINE = re.compile(r"SketchGhost (run\d+) (success|fall|timeout) ([\d.]+)")


def scene_for(world, rev, expected_sha):
    """Rebuild the recorded scene (base revision + overrides, as record.py does); stop unless it is the recorded one."""
    store = WorldStore(); scene = store.base(world, rev)
    for e in scene["entities"]:
        e.update(store.overrides(world).get(e["id"], {}))
    if scene_sha256(scene) != expected_sha:
        sys.exit(f"{world} r{rev}: rebuilt scene sha256 {scene_sha256(scene)} != recorded {expected_sha}; not replaying")
    return scene


def camera_for(scene, rows):
    """Angled view from the south side (35 deg down) from 3 m before the first bridge to the end of the recorded paths
    (the goal), so falls and crossings are both in the 72 deg horizontal field of view of the builder camera."""
    pts = np.array([s["position"] for r in rows for s in r["trace"]])
    bridge = next((e for e in scene["entities"] if e["type"] == "bridge"), None)
    x0 = bridge["center_m"][0] - bridge["size_m"][0] / 2 - 3 if bridge else float(pts[:, 0].min()) - 2.5
    x1 = float(pts[:, 0].max()) + 2.5
    tx, half = (x0 + x1) / 2, (x1 - x0) / 2
    mid_y = float(pts[:, 1].min() + pts[:, 1].max()) / 2
    ty = (bridge["center_m"][1] + mid_y) / 2 if bridge else mid_y
    d = max(12.0, 1.25 * half / np.tan(np.radians(36)))  # 1.25: the near (south) end of the paths is narrower in view
    pitch = np.radians(35)
    return dict(eye_m=[round(tx, 2), round(ty + d * np.cos(pitch), 2), round(d * np.sin(pitch), 2)], target_m=[round(tx, 2), round(ty, 2), 0.0])


def ghost_doc(rows, frames, camera):
    ghosts = []
    for r in rows:
        t0 = r["trace"][0]["simulation_time_s"]
        ghosts.append(dict(label=f"run{r['run']}", learned=True, result=r["result"], samples=[
            [round(s["simulation_time_s"] - t0, 4), *s["position"], *s["velocity"], 1 if s["grounded"] else 0] for s in r["trace"]]))
    return dict(ghosts=ghosts, start_delay_s=START_DELAY_S, record_dir=str(frames), camera=camera)


def contact_sheet(frames, path):
    """8 evenly spaced frames, 4 x 2 (same layout as experiments/rl_video_character/contact_sheet.py)."""
    picks = [frames[round(i * (len(frames) - 1) / 7)] for i in range(8)]
    tiles = []
    for p in picks:
        im = cv2.resize(cv2.imread(str(p))[:, 160:1120], (400, 300))  # same 4:3 crop as the video
        cv2.putText(im, p.stem, (8, 22), cv2.FONT_HERSHEY_SIMPLEX, .6, (255, 255, 255), 3, cv2.LINE_AA)
        cv2.putText(im, p.stem, (8, 22), cv2.FONT_HERSHEY_SIMPLEX, .6, (20, 20, 20), 1, cv2.LINE_AA)
        tiles.append(im)
    cv2.imwrite(str(path), np.vstack([np.hstack(tiles[:4]), np.hstack(tiles[4:])]))


def duration_s(mp4):
    err = subprocess.run([FFMPEG, "-i", str(mp4)], capture_output=True, text=True).stderr
    m = re.search(r"Duration: (\d+):(\d+):([\d.]+)", err)
    return round(int(m[1]) * 3600 + int(m[2]) * 60 + float(m[3]), 2) if m else None


def esc(s):
    return s.replace("\\", "\\\\").replace(":", "\\:").replace("'", "\\'").replace("%", "\\%")


def encode(frames_dir, out, mp4, caption, ends):
    """Frames (15 per simulated second) -> mp4 with the caption and a crossed/fell counter from the recorded results."""
    (out / "caption.txt").write_text(caption, encoding="utf-8", newline="\n")  # '\r' would render as an extra line
    font = f"fontfile='{FONT}'"
    vf = [f"drawtext={font}:textfile='{esc(str((out / 'caption.txt').relative_to(ROOT)).replace(chr(92), '/'))}':fontsize=17:fontcolor=0x2b2b2b:"
          "box=1:boxcolor=white@0.8:boxborderw=10:line_spacing=6:x=(w-tw)/2:y=h-th-24"]
    marks = sorted([0.0] + [t for t, _ in ends])
    for i, a in enumerate(marks):
        b = marks[i + 1] if i + 1 < len(marks) else 1e6
        ok = sum(1 for t, r in ends if t <= a and r == "success"); fell = sum(1 for t, r in ends if t <= a and r == "fall")
        vf.append(f"drawtext={font}:text='crossed {ok}/{len(ends)}   fell {fell}':fontsize=34:fontcolor=0x1f5f3a:box=1:boxcolor=white@0.8:"
                  f"boxborderw=12:x=24:y=24:enable='between(t,{a:.3f},{b:.3f})'")
    # The builder camera keeps a 4:3 aspect ratio: crop the pillarbox bars of the 1280x720 window to the 960x720 view.
    p = subprocess.run([FFMPEG, "-y", "-framerate", "15", "-i", str(frames_dir / "frame_%05d.png"), "-vf", ",".join([CROP] + vf + ["format=yuv420p"]),
                        "-c:v", "libx264", "-crf", "20", str(mp4)], capture_output=True, text=True, cwd=ROOT)
    if p.returncode:
        raise RuntimeError("ffmpeg failed: " + p.stderr[-800:])


def run(label):
    world, rev, job = JOBS[label]
    result = json.loads((job / "result.json").read_text(encoding="utf-8"))
    meta = result["metadata"]; job_id = job.name
    if (meta["world"], meta["world_revision"]) != (world, rev):
        sys.exit(f"{job_id}: result is {meta['world']} r{meta['world_revision']}, expected {world} r{rev}")
    summary = next(s for s in result["summary"] if s["controller"] == CONTROLLER)
    rows = [r for r in result["results"] if r["controller"] == CONTROLLER]
    recorded = datetime.datetime.fromtimestamp(json.loads((job / "status.json").read_text(encoding="utf-8"))["created_at"]).strftime("%d %b %Y")
    scene = scene_for(world, rev, meta["scene_sha256"])
    out = HERE / "artifacts" / f"{label}_ghosts"; frames = out / "frames"
    frames.mkdir(parents=True, exist_ok=True)
    fix = f"ghost_runners_{label}"
    # A fresh -game process starts at revision 0 and rejects r2+/base>0 as stale: the same entities as r1/base 0 (as pipeline.render).
    (SCENES / f"{fix}.json").write_text(json.dumps({**scene, "scene_revision": 1, "base_revision": 0}, ensure_ascii=False), encoding="utf-8")
    camera = camera_for(scene, rows)
    doc = ghost_doc(rows, frames, camera)
    (out / "ghosts.json").write_text(json.dumps(doc, separators=(",", ":")), encoding="utf-8")
    t = time.time(); crashes = []; lines = []
    for attempt in range(1, 4):
        for old in frames.glob("frame_*.png"):
            old.unlink()
        log = out / "engine.log"
        cmd = [str(ENGINE), str(PROJECT), "/Game/SketchWorld/Maps/Demo", "-game", "-windowed", "-ResX=1280", "-ResY=720", "-WinX=60", "-WinY=60",
               "-ForceRes", "-unattended", "-nosound", "-nop4", "-nosplash", "-NoVSync", "-benchmark", "-fps=30",
               f"-SketchBaseline={fix}.json", f"-SketchRevision={fix}.json", f"-SketchGhosts={out / 'ghosts.json'}", f"-abslog={log}"]
        try:
            code = subprocess.run(cmd, timeout=300).returncode
            text = log.read_text(encoding="utf-8", errors="replace") if log.exists() else ""
            if "SketchGhost done" not in text:
                raise RuntimeError(f"no 'SketchGhost done' line (exit {code})")
            lines = [m.group(0) for m in GHOST_LINE.finditer(text)]
            break
        except (RuntimeError, subprocess.TimeoutExpired, OSError) as exc:
            # rendered UE 5.8 sometimes hits a RenderGraph assertion: keep that log and retry the identical replay (record.py pattern)
            if log.exists():
                log.replace(out / f"engine_crash_attempt{attempt}.log")
            crashes.append(dict(attempt=attempt, error=repr(exc))); print(f"attempt {attempt} failed: {exc!r}", flush=True)
    else:
        (out / "record.json").write_text(json.dumps(dict(job=job_id, result="recording_failed", crashes=crashes), indent=2), encoding="utf-8")
        sys.exit(f"{label}: all replay attempts failed")
    wall = round(time.time() - t, 1)
    got = sorted(frames.glob("frame_*.png"))
    k, n = summary["successes"], summary["runs"]
    caption = (f"Replay of {n} recorded runs - job {job_id[:8]} - learned PPO tester (ppo_jump) {k}/{n} crossed - seed {meta['seed']}\n"
               f"drawing 2-B r{rev} (code-drawn, not a hand drawing) - recorded {recorded} - a replay, not a new run")
    ends = [(g["samples"][-1][0], g["result"]) for g in doc["ghosts"]]
    mp4 = out / f"{label}_ghosts.mp4"
    encode(frames, out, mp4, caption, ends)
    contact_sheet(got, out / "contact_sheet.png")
    by = lambda res: sum(1 for ln in lines if f" {res} " in ln)
    rec = dict(job=job_id, world=world, revision=rev, scene_sha256=meta["scene_sha256"], recorded=recorded, controller=CONTROLLER,
               controller_kind=summary["controller_kind"], label=summary["label"], k=k, n=n, falls=summary["falls"], seed=meta["seed"],
               ghosts=len(doc["ghosts"]), frames=len(got), fps=15, wall_s=wall, video=str(mp4.relative_to(ROOT)).replace("\\", "/"),
               video_duration_s=duration_s(mp4), camera=camera, engine_ghost_lines=lines,
               engine_success_lines=by("success"), engine_fall_lines=by("fall"),
               log_matches_summary=by("success") == k and by("fall") == summary["falls"] and len(lines) == n,
               engine_crashes_before_success=crashes, caption=caption,
               note="replay of the recorded traces of this job, not a new run; Unreal renders the ghosts, nothing is simulated")
    (out / "record.json").write_text(json.dumps(rec, indent=2), encoding="utf-8")
    print(json.dumps({key: rec[key] for key in ("job", "label", "frames", "wall_s", "video_duration_s", "engine_success_lines",
                                                "engine_fall_lines", "log_matches_summary")}), flush=True)
    return rec


def main():
    recs = [run(label) for label in (sys.argv[1:] or ["r2", "r3"])]
    if not all(r["log_matches_summary"] for r in recs):
        sys.exit("engine ghost lines do not match the recorded summary")


if __name__ == "__main__":
    main()
