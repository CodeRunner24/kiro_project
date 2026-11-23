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
import imageio_ffmpeg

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
from tqdm import tqdm  # noqa: E402
from capture_display import find_display, verify_window  # noqa: E402

FFMPEG = imageio_ffmpeg.get_ffmpeg_exe()


class RenderTransport(UnrealTransport):
    """UnrealTransport with rendering on, a window, and chase-camera frame capture."""
    def __init__(self, out, width, height, fps):
        self.frames = out / "frames"; self.frames.mkdir(parents=True, exist_ok=True)
        self.engine_hz = 60 if fps == 60 else 30
        self.frames_per_action = 8 if fps == 60 else 4
        self.extension = "bmp" if fps == 60 else "png"
        for extension in ("png", "bmp"):
            for old in self.frames.glob(f"frame_*.{extension}"):
                old.unlink()  # this script's own frames from a previous run
        device = os.environ.get("RL_VIDEO_ASUS")
        display = find_display(device, "AUS") if device else None
        if display and display[2:] != (width, height):
            raise RuntimeError(f"ASUS desktop is {display[2]}x{display[3]}; the recording needs {width}x{height}")
        x, y = display[:2] if display else (60, 60)
        cmd = pilot.ENGINE
        pilot.ENGINE = Path(str(cmd).replace("UnrealEditor-Cmd.exe", "UnrealEditor.exe"))
        orig = pilot.subprocess.Popen

        def popen(args, **kw):
            args = [a for a in args if a != "-NullRHI"] + ["-windowed", f"-ResX={width}", f"-ResY={height}", f"-WinX={x}", f"-WinY={y}",
                                                           "-ForceRes", f"-SketchRecordDir={self.frames}"]
            if display:
                args.extend(["-ini:Game:[/Script/EngineSettings.GeneralProjectSettings]:bUseBorderlessWindow=True",
                             "-ini:Engine:[/Script/Engine.UserInterfaceSettings]:bAllowHighDPIInGameMode=True,"
                             "[/Script/Engine.UserInterfaceSettings]:bAllowHighDpiWhenUnattended=True"])
            if fps == 60:
                args[args.index("-fps=30")] = "-fps=60"
                args.extend(["-SketchRecord60", "-ExecCmds=r.ScreenPercentage 100"])
                print("CAPTURE COMMAND:", subprocess.list2cmdline(args), flush=True)
            return orig(args, **kw)
        pilot.subprocess.Popen = popen
        try:
            super().__init__(output_dir=out)
        finally:
            pilot.subprocess.Popen = orig; pilot.ENGINE = cmd
        if display:
            try:
                verify_window(self.process.pid, display)
            except Exception:
                self.close()
                raise
            print(f"ASUS {device}: borderless viewport {display} in physical pixels", flush=True)



def run_once(out, scene, route, ctrl, width, height, fps):
    from pilot import resample
    tr = RenderTransport(out, width, height, fps)
    try:
        env = PW.InlineSceneEnv(tr, route, np.array(resample(route)), json.dumps(scene, separators=(",", ":")))
        model = PPO.load(ROOT / "experiments/rl_sensor/artifacts/policy.zip", device="cpu") if ctrl == "ppo" else None
        obs, _ = env.reset(seed=0); rx = ReactiveSensor()
        start_sim = env.state["simulation_time_s"]
        # frames written before reset returned still show the default baseline map, not this world
        start = len(list(tr.frames.glob(f"frame_*.{tr.extension}"))) + 2
        with tqdm(desc="Recording Unreal", unit="action", disable=fps != 60) as progress:
            while True:
                a = model.predict(obs, deterministic=True)[0] if model else rx.action(obs)
                obs, _, done, trunc, info = env.step(a)
                simulated = env.state["simulation_time_s"] - start_sim
                progress.set_postfix_str(f"{simulated:.2f}s simulated", refresh=False)
                progress.update()
                if done or trunc:
                    break
        info["simulation_s"] = simulated
        for _ in range(8 if fps == 60 else 20):  # let the camera settle on the final state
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
    width, height = map(int, os.environ.get("RL_VIDEO_SIZE", "1280x720").lower().split("x"))
    fps = int(os.environ.get("RL_VIDEO_FPS", "15"))
    if fps not in (15, 60):
        raise ValueError("RL_VIDEO_FPS must be 15 or 60")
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
            tr, start, info = run_once(out, scene, route, ctrl, width, height, fps)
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
    frames = sorted(tr.frames.glob(f"frame_*.{tr.extension}"))[start:]
    if not frames:
        raise RuntimeError("Unreal did not produce any frames after the scene reset")
    if fps == 60 and len(frames) < round(info["simulation_s"] * fps) - 8:
        raise RuntimeError("Frame count is too low for a native 60 fps capture")
    mp4 = out / f"{label}.mp4"
    video_options = (["-c:v", "h264_nvenc", "-preset", "p5", "-tune", "hq", "-rc", "vbr", "-cq", "16", "-b:v", "0"]
                     if fps == 60 else ["-c:v", "libx264", "-threads", "4", "-crf", "14"])
    print(f"Encoding {len(frames)} captured frames using {video_options[1]}", flush=True)
    subprocess.run([FFMPEG, "-y", "-v", "error", "-framerate", str(fps), "-start_number", str(start),
                    "-i", str(tr.frames / f"frame_%05d.{tr.extension}"), "-vf", "format=yuv420p",
                    *video_options, "-movflags", "+faststart", str(mp4)], check=True)
    res = dict(world=world, revision=rev or store.revision(world), controller=ctrl, result=info["result"], simulation_s=round(info["simulation_s"], 2),
               frames=len(frames), fps=fps, wall_s=round(time.time() - t, 1), engine_crashes_before_success=crashes,
               video=(str(mp4.relative_to(ROOT)) if mp4.is_relative_to(ROOT) else str(mp4)) if mp4.exists() else None,
               note=("60 Hz rendered run with the same frozen controller and action duration as the benchmark"
                     if fps == 60 else "rendered run for video; same frozen controller and physics step as the NullRHI playtests"))
    (out / "record.json").write_text(json.dumps(res, indent=2), encoding="utf-8")
    print(json.dumps(res))


if __name__ == "__main__":
    main()
