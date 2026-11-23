"""R-31 training time-lapse: real saved training checkpoints, in order, on the code-written fixture gap_bridge.json.

For each checkpoint: 10 NullRHI runs (seed 0, playtest start plan: run 0 at the drawn start, runs 1..9 jittered inside
0.5 m) with the same env, jump flag and fall point as the MCP playtests; then one rendered run (run 0, chase camera,
experiments/rl_video RenderTransport) for the video. Clips are stitched with a label per checkpoint into
artifacts/timelapse.mp4 (2x speed). Nothing is trained here.
    python -u experiments/training_timelapse/run.py
"""
import hashlib
import json
import re
import subprocess
import sys
import time
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
for p in ("experiments/rl_video", "apps/world_mcp"):
    sys.path.insert(0, str(ROOT / p))
from record import RenderTransport, FFMPEG  # noqa: E402  (also puts rl_sensor / rl_path on sys.path)
import playtest_worker as PW  # noqa: E402
from playtest import validate_route, start_problem  # noqa: E402
from playtest_summary import plan_runs, fall_point  # noqa: E402
from world_store import scene_sha256  # noqa: E402
from pilot import UnrealTransport  # noqa: E402
from train import ReactiveSensor  # noqa: E402,F401
from stable_baselines3 import PPO  # noqa: E402

A = HERE / "artifacts"
FIXTURE = ROOT / "unreal/SketchWorld/Content/Scenes/gap_bridge.json"
FONT = "apps/studio/assets/fonts/Fredoka-wdth-wght.ttf"  # relative to ROOT (ffmpeg runs with cwd=ROOT)
RUNS, SEED, SPEED = 10, 0, 2
S, W = "experiments/rl_sensor/artifacts/", "experiments/rl_worlds/artifacts/"
# (file, name in the video, how it was trained). Walk-only checkpoints were trained on the rl_sensor worlds, not gap_bridge.
CHECKPOINTS = [
    (S + "sensor_initial.zip", "walk-only PPO, untrained", "rl_sensor initial weights, walk only (2-dim action)"),
    (S + "checkpoint_32768.zip", "walk-only PPO", "rl_sensor PPO checkpoint, walk only"),
    (S + "checkpoint_65536.zip", "walk-only PPO", "rl_sensor PPO checkpoint, walk only"),
    (S + "checkpoint_98304.zip", "walk-only PPO", "rl_sensor PPO checkpoint, walk only"),
    (S + "checkpoint_131072.zip", "walk-only PPO", "rl_sensor PPO checkpoint, walk only"),
    (S + "policy.zip", "walk-only PPO, final", "rl_sensor final policy (the MCP 'ppo' tester), walk only"),
    (W + "jump_v2/policy_jump.zip", "PPO + jump, no demos", "rl_worlds jump_v2: PPO with a jump action, no demonstrations"),
    (W + "jump_bc/policy_bc.zip", "behaviour cloning", "rl_worlds jump_bc: BC from 240 demos of the hand-written reactive_jump reference (not RL)"),
    (W + "jump_bc/policy_bc_ppo.zip", "BC + PPO (product tester)", "rl_worlds jump_bc: BC then PPO; the MCP 'ppo_jump' tester"),
]


def load(path):
    model = PPO.load(ROOT / path, device="cpu")
    jump = model.action_space.shape[0] == 3
    return model, jump


def episode(env, flag, model, jump, start):
    obs, _ = env.reset(seed=0, options=dict(start=start)); jumps = 0
    while True:
        a = model.predict(obs, deterministic=True)[0]
        if jump:  # 3-dim action: move x, move y, jump (playtest_worker ppo_jump path)
            flag.jump = 1.0 if a[2] > 0 else 0.0; jumps += int(a[2] > 0); a = a[:2]
        obs, _, done, trunc, info = env.step(a)
        if done or trunc:
            flag.jump = None
            return info, jumps


def env_for(transport, route, scene_json):
    env = PW.InlineSceneEnv(transport, np.array(route["points_m"]), np.array(route["waypoints_m"]), scene_json)
    flag = env.transport = PW.JumpFlag(transport)
    return env, flag


def measure(scene, scene_json, route, plan):
    """10 NullRHI runs per checkpoint in one Unreal process."""
    t0 = time.time(); tr = UnrealTransport(output_dir=A / "nullrhi"); rows = []
    try:
        env, flag = env_for(tr, route, scene_json)
        for path, name, how in CHECKPOINTS:
            model, jump = load(path); t = time.time(); runs = []
            for p in plan:
                info, jumps = episode(env, flag, model, jump, p["start_m"])
                runs.append(dict(run=p["run"], start_m=p["start_m"], result=info["result"], jumps=jumps,
                                 simulation_s=round(info["simulation_s"], 3), checkpoints_reached=info["checkpoints"],
                                 bridge_crossings=PW.bridge_crossings(env.trace, scene),
                                 fall_point=fall_point(env.trace, scene) if info["fell"] else None))
            k = sum(r["result"] == "success" for r in runs)
            rows.append(dict(file=path, name=name, trained=how, sha256=hashlib.sha256((ROOT / path).read_bytes()).hexdigest(),
                             num_timesteps=int(model.num_timesteps), jump_action=jump, runs=len(runs), seed=SEED, successes=k,
                             falls=sum(r["result"] == "fall" for r in runs), timeouts=sum(r["result"] == "timeout" for r in runs),
                             jumps=sum(r["jumps"] for r in runs), label=f"{k}/{len(runs)} runs, seed {SEED}",
                             wall_s=round(time.time() - t, 1), results=runs))
            print(f"{name} ({path.split('/')[-1]}): {k}/{len(runs)} crossed, seed {SEED}", flush=True)
    finally:
        tr.close()
    return rows, round(time.time() - t0, 1)


def render_once(scene_json, route, start):
    """One rendered Unreal process: run 0 of every checkpoint in order; frame ranges per checkpoint."""
    out = A / "rendered"; tr = RenderTransport(out); clips = []
    try:
        env, flag = env_for(tr, route, scene_json)
        count = lambda: len(list(tr.frames.glob("frame_*.png")))
        for path, name, _ in CHECKPOINTS:
            model, jump = load(path)
            info, jumps = episode(env, flag, model, jump, start)
            for _ in range(15):  # let the camera settle on the final state (2 s of simulation)
                env.step(np.zeros(2))
            clips.append(dict(file=path, result=info["result"], jumps=jumps, simulation_s=round(info["simulation_s"], 3), end_frame=count()))
    finally:
        try:
            tr.close()
        except Exception:
            pass
        time.sleep(2)
    return tr, clips


def main():
    A.mkdir(parents=True, exist_ok=True)
    fixture = json.loads(FIXTURE.read_text(encoding="utf-8"))
    scene = {k: v for k, v in fixture.items()}
    scene_json = json.dumps(scene, separators=(",", ":"))
    route = validate_route(fixture["route_m"], scene)
    plan = plan_runs(route["points_m"][0], RUNS, SEED, lambda p: start_problem(p, scene))
    rows, measure_wall = measure(scene, scene_json, route, plan)
    t = time.time(); crashes = []
    for attempt in range(1, 4):
        try:
            tr, clips = render_once(scene_json, route, plan[0]["start_m"])
            break
        except (ConnectionError, OSError, RuntimeError) as exc:
            # rendered UE 5.8 sometimes hits a RenderGraph assertion mid-run: keep that log and retry (record.py pattern)
            log = A / "rendered" / "engine.log"
            if log.exists():
                log.replace(A / "rendered" / f"engine_crash_attempt{attempt}.log")
            crashes.append(dict(attempt=attempt, error=repr(exc))); print(f"render attempt {attempt} failed: {exc!r}", flush=True)
    else:
        (A / "summary.json").write_text(json.dumps(dict(checkpoints=rows, render="failed", crashes=crashes), indent=2), encoding="utf-8")
        sys.exit("all rendered attempts crashed")
    render_wall = round(time.time() - t, 1)
    frames = sorted(tr.frames.glob("frame_*.png"))
    # Clip i: frames after the previous clip's end (+2: frames written before reset returned show the previous state).
    starts = [2] + [c["end_frame"] + 2 for c in clips[:-1]]
    lists = []
    for i, (row, clip, s) in enumerate(zip(rows, clips, starts)):
        steps = f"{row['num_timesteps']:,} PPO steps" if row["num_timesteps"] else ("0 steps" if "initial" in row["file"] else "no PPO steps")
        label = f"{row['name']}, {steps}: {row['successes']}/{row['runs']} crossed, seed {SEED}"
        clip.update(label=label, start_frame=s, frames=max(0, clip["end_frame"] - s), measured_run0=row["results"][0]["result"])
        (A / f"label_{i}.txt").write_text(label, encoding="utf-8", newline="\n")
        lst = A / f"clip_{i}.txt"
        lst.write_text("".join(f"file '{f.as_posix()}'\nduration {1 / (15 * SPEED):.6f}\n" for f in frames[s:clip["end_frame"]]), encoding="utf-8", newline="\n")
        lists.append((lst, A / f"label_{i}.txt", A / f"clip_{i}.mp4"))
    note = A / "note.txt"
    note.write_text(f"Real training checkpoints, run 0 of {RUNS} each, {SPEED}x speed - gap_bridge (code-written, not a drawing)", encoding="utf-8", newline="\n")
    rel = lambda p: p.relative_to(ROOT).as_posix()
    for lst, lab, mp4 in lists:
        vf = (f"crop=960:720:160:0,drawtext=fontfile='{FONT}':textfile='{rel(lab)}':fontsize=30:fontcolor=0x1f5f3a:box=1:boxcolor=white@0.85:"
              f"boxborderw=12:x=(w-tw)/2:y=24,drawtext=fontfile='{FONT}':textfile='{rel(note)}':fontsize=17:fontcolor=0x2b2b2b:box=1:"
              "boxcolor=white@0.8:boxborderw=8:x=(w-tw)/2:y=h-th-20,fps=30,format=yuv420p")
        p = subprocess.run([FFMPEG, "-y", "-f", "concat", "-safe", "0", "-i", str(lst), "-vf", vf, "-c:v", "libx264", "-crf", "20", str(mp4)],
                           capture_output=True, text=True, cwd=ROOT)
        if p.returncode:
            sys.exit("ffmpeg clip failed: " + p.stderr[-600:])
    cat = A / "clips.txt"
    cat.write_text("".join(f"file '{mp4.as_posix()}'\n" for _, _, mp4 in lists), encoding="utf-8", newline="\n")
    video = A / "timelapse.mp4"
    p = subprocess.run([FFMPEG, "-y", "-f", "concat", "-safe", "0", "-i", str(cat), "-c", "copy", str(video)], capture_output=True, text=True)
    if p.returncode:
        sys.exit("ffmpeg concat failed: " + p.stderr[-600:])
    err = subprocess.run([FFMPEG, "-i", str(video)], capture_output=True, text=True).stderr
    m = re.search(r"Duration: (\d+):(\d+):([\d.]+)", err)
    summary = dict(world="gap_bridge.json fixture (code-written, not a drawing)", scene_sha256=scene_sha256(scene), route_m=fixture["route_m"],
                   runs_per_checkpoint=RUNS, seed=SEED, start_plan=plan, measure_wall_s=measure_wall,
                   physics="Unreal CharacterMovement, 4 x 1/30 s frames per action, NullRHI (measure) / rendered (video run 0)",
                   checkpoints=rows, video=rel(video), video_speed=SPEED, video_duration_s=round(int(m[1]) * 3600 + int(m[2]) * 60 + float(m[3]), 2) if m else None,
                   render=dict(wall_s=render_wall, frames=len(frames), clips=clips, engine_crashes_before_success=crashes),
                   note=("k/N are for this world and route only. Walk-only checkpoints were trained on the rl_sensor worlds, not gap_bridge; "
                         "the jump came from behaviour cloning of the hand-written reactive_jump reference (not RL), then PPO. "
                         "The rendered run 0 is a separate run and can differ from the measured run 0."))
    (A / "summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    for f in list(A.glob("clip_*.txt")) + list(A.glob("clip_*.mp4")) + [cat]:  # intermediate files; timelapse.mp4 is kept
        f.unlink()
    print(json.dumps({r["name"] + " " + r["file"].split("/")[-1]: r["label"] for r in rows}, indent=1))
    print(json.dumps(dict(video=summary["video"], duration_s=summary["video_duration_s"], render_wall_s=render_wall, measure_wall_s=measure_wall)))


if __name__ == "__main__":
    main()
