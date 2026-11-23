"""R-19b evidence: real Unreal renders of the variant fixtures and a drawing_3 playtest with look-only variants.

    python experiments/variants/run.py render <fixture> <label> [ortho]
    python experiments/variants/run.py playtest <label>
    python experiments/variants/run.py crops <label>      # per-group crops of an ortho render (variants_v1)
Outputs go to artifacts/<label>/ and are never overwritten.
"""
import json
import shutil
import subprocess
import sys
import time
from pathlib import Path

import cv2

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
A = HERE / "artifacts"
UE = Path(r"D:\epic\UE_5.8\Engine\Binaries\Win64\UnrealEditor.exe")
PROJECT = ROOT / "unreal/SketchWorld/SketchWorld.uproject"
SCENES = ROOT / "unreal/SketchWorld/Content/Scenes"
sys.path.insert(0, str(ROOT / "apps/world_mcp"))


def fresh(label):
    out = A / label
    if out.exists():
        sys.exit(f"{out} exists; not overwriting")
    out.mkdir(parents=True)
    return out


def render(fixture, label, ortho=False):
    out = fresh(label)
    cmd = [str(UE), str(PROJECT), "/Game/SketchWorld/Maps/Demo", "-game", "-windowed", "-ResX=1280", "-ResY=960", "-WinX=60", "-WinY=60",
           "-ForceRes", "-unattended", "-nosound", f"-SketchBaseline={fixture}.json", f"-SketchRevision={fixture}.json",
           f"-SketchCaptureDir={out}", f"-abslog={out / 'capture.log'}"] + ([] if ortho else ["-SketchCaptureView=perspective"])
    t = time.perf_counter(); subprocess.run(cmd, timeout=180)
    png = out / "baseline_unreal.png"
    for _ in range(40):
        if png.exists():
            break
        time.sleep(1)
    info = dict(fixture=fixture, view="ortho top-down" if ortho else "perspective", command=cmd, wall_s=round(time.perf_counter() - t, 1), png=png.exists())
    (out / "render.json").write_text(json.dumps(info, indent=2), encoding="utf-8"); print(json.dumps(info))


def playtest(label):
    from world_store import WorldStore
    from playtest import Playtests
    out = fresh(f"playtest_{label}")
    store, jobs, world = WorldStore(), Playtests(), "variants_d3"
    if world in store.list():
        shutil.rmtree(Path(store.folder) / world)
    store.create(world, "drawing_3_variants")
    scene = store.effective(world)
    route = json.loads((ROOT / "experiments/drawing_3/artifacts/scene.json").read_text(encoding="utf-8"))["route_m"]
    t0 = time.time(); job = jobs.start(world, scene["scene_revision"], scene, route, "both")
    while (st := jobs.status(job))["phase"] not in ("completed", "failed", "cancelled"):
        time.sleep(3)
    if jobs.active:
        jobs.active[1].wait(timeout=60)
    folder = Path(jobs.path(job))
    for name in ("request.json", "status.json", "result.json", "result.png", "terminal.log", "engine.log"):
        if (folder / name).is_file():
            shutil.copy2(folder / name, out / name)
    pick = lambda rs: [dict(controller=r["controller"], result=r["result"], simulation_s=r["simulation_s"], floor_sequence=r["floor_sequence"],
                            bridge_crossed=[c["crossed"] for c in r["bridge_crossings"]]) for r in rs]
    res = json.loads((out / "result.json").read_text(encoding="utf-8"))["results"] if st["phase"] == "completed" else []
    earlier = json.loads((ROOT / "experiments/drawing_3/artifacts/playtest_result.json").read_text(encoding="utf-8"))["results"]
    info = dict(job_id=job, world=world, fixture="drawing_3_variants", phase=st["phase"], wall_s=round(time.time() - t0, 1), runs=1,
                ppo="deterministic=True", controllers="both (ppo = frozen RL policy; reactive = hand-written reference, not RL)",
                results=pick(res), earlier=pick(earlier), earlier_source="experiments/drawing_3/artifacts/playtest_result.json (commit 188f9cb)")
    (out / "summary.json").write_text(json.dumps(info, indent=2), encoding="utf-8"); print(json.dumps(info, indent=1))


GROUPS = {  # variants_v1 world boxes (x0, y0, x1, y1) in meters
    "ground_regions": (2, 14, 37, 50), "forests": (1, 2, 37, 26), "houses": (44, 3, 76, 13), "towers_roads": (44, 15, 80, 41),
    "props": (2, 40, 37, 58), "props_east": (44, 43, 78, 54), "bridges": (30, 22, 50, 59)}


def crops(label):
    src = A / label / "baseline_unreal.png"; im = cv2.imread(str(src)); h, w = im.shape[:2]
    # Ortho camera (SketchWorldBuilder::ConfigureCamera): ortho width = max(W, H*4/3)*1.1 centered on the world, 4:3 aspect.
    W, H = 80.0, 60.0; ow = max(W, H * 4 / 3) * 1.1; ppm = w / ow; cx, cy = w / 2, h / 2
    out = A / label / "crops"; out.mkdir(exist_ok=True)
    for name, (x0, y0, x1, y1) in GROUPS.items():
        px = lambda x, y: (int(cx + (x - W / 2) * ppm), int(cy + (y - H / 2) * ppm))
        (a, b), (c, d) = px(x0, y0), px(x1, y1)
        crop = im[max(b, 0):d, max(a, 0):c]
        cv2.imwrite(str(out / f"{name}.png"), cv2.resize(crop, (crop.shape[1] * 2, crop.shape[0] * 2), interpolation=cv2.INTER_NEAREST))
    print("crops ->", out)


if __name__ == "__main__":
    cmd = sys.argv[1]
    if cmd == "render":
        render(sys.argv[2], sys.argv[3], len(sys.argv) > 4 and sys.argv[4] == "ortho")
    elif cmd == "playtest":
        playtest(sys.argv[2])
    elif cmd == "crops":
        crops(sys.argv[2])
