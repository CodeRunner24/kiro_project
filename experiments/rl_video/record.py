"""Record the RL tester walking a world in real Unreal (rendered, chase camera) -> MP4 for the demo video.

Same frozen policy and env as the playtests; only the engine runs with rendering and -SketchRecordDir.
    python -u experiments/rl_video/record.py <world_name> <label> [ppo|reactive] [revision]
"""
import json
import os
import subprocess
import sys
import time
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
for p in ("apps/world_mcp", "experiments/rl_sensor", "experiments/rl_path"):
    sys.path.insert(0, str(ROOT / p))
import pilot  # noqa: E402
from pilot import UnrealTransport  # noqa: E402
from world_store import WorldStore  # noqa: E402
import playtest_worker as PW  # noqa: E402
from train import ReactiveSensor  # noqa: E402
from stable_baselines3 import PPO  # noqa: E402

FFMPEG = r"C:\Users\atak6\AppData\Local\Programs\Python\Python311\Lib\site-packages\imageio_ffmpeg\binaries\ffmpeg-win-x86_64-v7.1.exe"


class RenderTransport(UnrealTransport):
    """UnrealTransport with rendering on, a window, and chase-camera frame capture."""
    def __init__(self, out):
        self.frames = out / "frames"; self.frames.mkdir(parents=True, exist_ok=True)
        for old in self.frames.glob("frame_*.png"):  # this script's own frames from a previous run
            old.unlink()
        cmd = pilot.ENGINE
        pilot.ENGINE = Path(str(cmd).replace("UnrealEditor-Cmd.exe", "UnrealEditor.exe"))
        orig = pilot.subprocess.Popen

        def popen(args, **kw):
            # keep -benchmark: fixed 1/30 s physics step, same as the playtests
            args = [a for a in args if a != "-NullRHI"] + ["-windowed", "-ResX=1280", "-ResY=720", "-WinX=60", "-WinY=60",
                                                           "-ForceRes", f"-SketchRecordDir={self.frames}"]
            return orig(args, **kw)
        pilot.subprocess.Popen = popen
        try:
            super().__init__(output_dir=out)
        finally:
            pilot.subprocess.Popen = orig; pilot.ENGINE = cmd



def run_once(out, scene, route, ctrl):
    from pilot import resample
    tr = RenderTransport(out)
    try:
        env = PW.InlineSceneEnv(tr, route, np.array(resample(route)), json.dumps(scene, separators=(",", ":")))
        model = PPO.load(ROOT / "experiments/rl_sensor/artifacts/policy.zip", device="cpu") if ctrl == "ppo" else None
        obs, _ = env.reset(seed=0); rx = ReactiveSensor()
        # frames written before reset returned still show the default baseline map, not this world
        start = len(list(tr.frames.glob("frame_*.png"))) + 2
        while True:
            a = model.predict(obs, deterministic=True)[0] if model else rx.action(obs)
            obs, _, done, trunc, info = env.step(a)
            if done or trunc:
                break
        for _ in range(20):  # let the camera settle on the final state
            env.step(np.zeros(2))
    finally:
        try:
            tr.close()
        except Exception:
            pass
        time.sleep(2)
    return tr, start, info


def main():
    world, label = sys.argv[1], sys.argv[2]; ctrl = sys.argv[3] if len(sys.argv) > 3 else "ppo"
    rev = int(sys.argv[4]) if len(sys.argv) > 4 else None  # optional older revision (read-only; overrides still applied)
    # RL_VIDEO_OUT: callers like the studio keep their runs in their own runtime folder, not in this experiment's artifacts
    out = Path(os.environ["RL_VIDEO_OUT"]) if os.environ.get("RL_VIDEO_OUT") else HERE / "artifacts" / label
    out.mkdir(parents=True, exist_ok=True)
    store = WorldStore(); scene = store.base(world, rev)
    for e in scene["entities"]:
        e.update(store.overrides(world).get(e["id"], {}))
    fx = ROOT / "unreal/SketchWorld/Content/Scenes" / f"{world}.json"
    fixture = json.loads(fx.read_text(encoding="utf-8")) if fx.exists() else scene
    route = np.array(fixture.get("route_m") or scene.get("route_m"))
    t = time.time(); crashes = []
    for attempt in range(1, 4):
        try:
            tr, start, info = run_once(out, scene, route, ctrl)
            break
        except (ConnectionError, OSError, RuntimeError) as exc:
            # rendered UE 5.8 sometimes hits a RenderGraph assertion mid-run; keep that log and retry the identical run
            log = out / "engine.log"
            if log.exists():
                log.replace(out / f"engine_crash_attempt{attempt}.log")
            crashes.append(dict(attempt=attempt, error=repr(exc)))
            print(f"attempt {attempt} failed: {exc!r}", flush=True)
    else:
        (out / "record.json").write_text(json.dumps(dict(world=world, revision=rev, result="recording_failed", crashes=crashes), indent=2), encoding="utf-8")
        sys.exit("all recording attempts crashed")
    frames = sorted(tr.frames.glob("frame_*.png"))[start:]
    mp4 = out / f"{label}.mp4"
    subprocess.run([FFMPEG, "-y", "-framerate", "15", "-start_number", str(start), "-i", str(tr.frames / "frame_%05d.png"), "-vf", "scale=1280:-2,format=yuv420p",
                    "-c:v", "libx264", "-crf", "20", str(mp4)], capture_output=True)
    res = dict(world=world, revision=rev or store.revision(world), controller=ctrl, result=info["result"], simulation_s=round(info["simulation_s"], 2),
               frames=len(frames), wall_s=round(time.time() - t, 1), engine_crashes_before_success=crashes,
               video=(str(mp4.relative_to(ROOT)) if mp4.is_relative_to(ROOT) else str(mp4)) if mp4.exists() else None,
               note="rendered run for video; same frozen controller and physics step as the NullRHI playtests")
    (out / "record.json").write_text(json.dumps(res, indent=2), encoding="utf-8")
    print(json.dumps(res))


if __name__ == "__main__":
    main()
