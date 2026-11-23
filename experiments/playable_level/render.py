"""Real Unreal perspective render of a checked-in scene fixture, same -game command line as apps/studio/pipeline.render.

    python experiments/playable_level/render.py <fixture> <label>
Writes artifacts/<label>/baseline_unreal.png + capture.log + render.json (wall time). Refuses to overwrite.
"""
import json
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
UE = Path(r"D:\epic\UE_5.8\Engine\Binaries\Win64\UnrealEditor.exe")
PROJECT = ROOT / "unreal/SketchWorld/SketchWorld.uproject"
SCENES = ROOT / "unreal/SketchWorld/Content/Scenes"


def render(fixture, label):
    if not (SCENES / f"{fixture}.json").is_file():
        sys.exit(f"no fixture {fixture}.json")
    out = Path(__file__).resolve().parent / "artifacts" / label
    if out.exists():
        sys.exit(f"{out} exists; not overwriting")
    out.mkdir(parents=True)
    cmd = [str(UE), str(PROJECT), "/Game/SketchWorld/Maps/Demo", "-game", "-windowed", "-ResX=1280", "-ResY=960", "-WinX=60", "-WinY=60",
           "-ForceRes", "-unattended", "-nosound", f"-SketchBaseline={fixture}.json", f"-SketchRevision={fixture}.json",
           "-SketchCaptureView=perspective", f"-SketchCaptureDir={out}", f"-abslog={out / 'capture.log'}"]
    t = time.perf_counter()
    subprocess.run(cmd, timeout=180)
    png = out / "baseline_unreal.png"
    for _ in range(40):
        if png.exists():
            break
        time.sleep(1)
    info = dict(fixture=fixture, command=cmd, wall_s=round(time.perf_counter() - t, 1), png=png.exists())
    (out / "render.json").write_text(json.dumps(info, indent=2), encoding="utf-8")
    print(json.dumps(info))
    return png.exists()


if __name__ == "__main__":
    sys.exit(0 if render(sys.argv[1], sys.argv[2]) else 1)
