"""R-32 Kiroween experiment: moon -> night, legend 'haunted' -> haunted look, real Unreal renders and playtests.
Input: artifacts/drawing_kiroween.png (make_drawing.py; code-drawn, not a hand drawing or photo).
Stages (each writes its own artifacts; pass the stage names to run only those):
  cv       CV build_scene (moon -> time_of_day night) -> artifacts/scene.cv.json (code output)
  gemma    one Gemma legend read (legend.read_legend): raw artifacts/gemma/legend.gemma.json (never edited),
           derived artifacts/gemma/legend.checked.json (code mapping legend.map_label); then `ollama stop gemma4:12b`
  world    fixture Content/Scenes/kiroween_theme.json (the CV night scene), world store in artifacts/worlds with the
           haunted look recorded as user_choice overrides on forest_1 and terrain_1 (applied by this script on the user's behalf)
  render   Unreal -game perspective renders day / night / night_haunted (pipeline.render pattern, up to 3 attempts)
  playtest both_jump, 10 runs, seed 0 on day and on night_haunted (apps/world_mcp Playtests, job folders in artifacts/playtests)
Every number in RESULTS comes from these files.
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
ART = HERE / "artifacts"
for p in ("apps/sketch_to_world", "apps/world_mcp", "scripts"):
    sys.path.insert(0, str(ROOT / p))
from extract import build_scene  # noqa: E402
from legend import map_label, read_legend  # noqa: E402
from world_store import WorldStore, scene_sha256  # noqa: E402
from playtest import Playtests  # noqa: E402
from kiro_checks import validate_scene  # noqa: E402

SCENES = ROOT / "unreal/SketchWorld/Content/Scenes"
UE = Path(r"D:\epic\UE_5.8\Engine\Binaries\Win64\UnrealEditor.exe")
PROJECT = ROOT / "unreal/SketchWorld/SketchWorld.uproject"
DRAWING = ART / "drawing_kiroween.png"
WORLD_M = [60.0, 40.0]  # the drawing's written note "WORLD: 60 m x 40 m" (drawing 2)
FIXTURE = "kiroween_theme"
WORLD = "kiroween"
HAUNTED_IDS = ("forest_1", "terrain_1")
RUNS, SEED, CONTROLLER = 10, 0, "both_jump"


def write(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")


def stage_cv():
    t = time.perf_counter()
    scene, report = build_scene(cv2.imread(str(DRAWING)), WORLD_M, "drawing note 'WORLD: 60 m x 40 m' (code-drawn input)",
                                source=dict(file="experiments/kiroween_theme/artifacts/drawing_kiroween.png",
                                            kind="code-drawn, not a hand drawing or photo"))
    write(ART / "scene.cv.json", scene)
    out = dict(wall_s=round(time.perf_counter() - t, 3), time_of_day=scene.get("time_of_day", "day"),
               theme_provenance=scene.get("theme_provenance"), entities=sorted(e["id"] for e in scene["entities"]),
               houses=sum(e["type"] == "house" for e in scene["entities"]), route_points=len(scene["route_m"]))
    write(ART / "cv_summary.json", out)
    print("cv", out)


def stage_gemma():
    out = ART / "gemma"
    t = time.perf_counter()
    try:
        parsed = read_legend(DRAWING, out)
        error = None
    except Exception as e:  # recorded, never hidden
        parsed, error = None, repr(e)
    finally:
        stop = subprocess.run(["ollama", "stop", "gemma4:12b"], capture_output=True, text=True)
    entries = [dict(label=e.get("label"), symbol_bbox_grid=e.get("symbol_bbox"), map=map_label(e.get("label", "")))
               for e in (parsed or {}).get("entries", [])]
    themes = [e["map"]["theme"] for e in entries if e["map"]["status"] == "theme"]
    write(out / "legend.checked.json", dict(
        derived_from="gemma/legend.gemma.json (raw, unedited)", rule="legend.map_label (fixed synonym/theme table)",
        error=error, wall_s=round(time.perf_counter() - t, 2), entries=entries, theme_proposals=themes,
        haunted_proposed=any(t.get("variant") == "haunted" for t in themes),
        ollama_stop=dict(returncode=stop.returncode, stdout=stop.stdout.strip(), stderr=stop.stderr.strip())))
    print("gemma", error, entries)


def scenes():
    """day, night (CV base) and night_haunted (world store effective scene)."""
    night = json.loads((SCENES / f"{FIXTURE}.json").read_text(encoding="utf-8"))
    day = {k: v for k, v in night.items() if k not in ("time_of_day", "theme_provenance")}
    eff = WorldStore(str(ART / "worlds")).effective(WORLD)
    return dict(day=day, night=night, night_haunted=eff)


def stage_world():
    scene = json.loads((ART / "scene.cv.json").read_text(encoding="utf-8"))
    assert scene.get("time_of_day") == "night", "the CV stage did not find the moon"
    (SCENES / f"{FIXTURE}.json").write_text(json.dumps(scene, indent=2, ensure_ascii=False), encoding="utf-8")
    store = WorldStore(str(ART / "worlds"))
    if WORLD in store.list():
        shutil.rmtree(ART / "worlds" / WORLD)
    info = store.create(WORLD, FIXTURE)
    legend = json.loads((ART / "gemma/legend.checked.json").read_text(encoding="utf-8"))
    prov = dict(reason="legend row 'haunted' (Kiroween theme)", gemma_haunted_proposed=legend["haunted_proposed"],
                applied_by="experiments/kiroween_theme/run.py on the user's behalf")
    for eid in HAUNTED_IDS:
        store.record_manual_edit(WORLD, eid, "variant", "haunted", source="user_choice", provenance=prov)
    w = store.inspect(WORLD)
    out = dict(revision=info["revision"], time_of_day=w["time_of_day"], user_overrides=w["user_overrides"],
               user_override_sources=w["user_override_sources"], effective_scene_sha256=w["effective_scene_sha256"])
    write(ART / "world_summary.json", out)
    print("world", out)


def render(label, scene):
    fix = f"exp_kiroween_{label}"
    doc = {**scene, "scene_revision": 1, "base_revision": 0}
    assert validate_scene(doc) is None
    write(ART / "renders" / f"{label}.scene.json", doc)
    (SCENES / f"{fix}.json").write_text(json.dumps(doc, ensure_ascii=False), encoding="utf-8")
    attempts = []
    try:
        for attempt in range(1, 4):  # rendered UE 5.8 can hit a RenderGraph assertion: retry the identical render
            out = ART / "renders" / f"{label}_attempt{attempt}"
            shutil.rmtree(out, ignore_errors=True); out.mkdir(parents=True)
            t = time.perf_counter()
            p = subprocess.run([str(UE), str(PROJECT), "/Game/SketchWorld/Maps/Demo", "-game", "-windowed", "-ResX=1280", "-ResY=960",
                                "-WinX=60", "-WinY=60", "-ForceRes", "-unattended", "-nosound", f"-SketchBaseline={fix}.json",
                                f"-SketchRevision={fix}.json", "-SketchCaptureView=perspective", f"-SketchCaptureDir={out}",
                                f"-abslog={out / 'capture.log'}"], timeout=240)
            png = out / "baseline_unreal.png"
            for _ in range(20):
                if png.exists():
                    break
                time.sleep(1)
            log = (out / "capture.log").read_text(encoding="utf-8", errors="replace") if (out / "capture.log").exists() else ""
            tod = [ln.split("SketchWorld ")[-1] for ln in log.splitlines() if "SketchWorld time_of_day" in ln]
            attempts.append(dict(attempt=attempt, returncode=p.returncode, wall_s=round(time.perf_counter() - t, 1), png=png.exists(),
                                 time_of_day_log=tod))
            if png.exists():
                shutil.copy(png, ART / "renders" / f"{label}.png")
                break
    finally:
        (SCENES / f"{fix}.json").unlink(missing_ok=True)
    return attempts


def stage_render():
    res = {}
    for label, scene in scenes().items():
        res[label] = dict(attempts=render(label, scene), scene_sha256=scene_sha256(scene), time_of_day=scene.get("time_of_day", "day"),
                          variants={e["id"]: e.get("variant") for e in scene["entities"] if e.get("variant")})
        print("render", label, res[label])
    write(ART / "renders" / "renders.json", res)


def stage_playtest():
    jobs = Playtests(str(ART / "playtests"))
    res = {}
    for label in ("day", "night_haunted"):
        scene = scenes()[label]
        t = time.perf_counter()
        job = jobs.start(WORLD, scene["scene_revision"], scene, scene["route_m"], CONTROLLER, runs=RUNS, seed=SEED)
        while True:
            st = jobs.status(job)
            if st["phase"] in ("completed", "failed", "cancelled"):
                break
            time.sleep(5)
        res[label] = dict(job=job, phase=st["phase"], message=st.get("message"), wall_s=round(time.perf_counter() - t, 1),
                          scene_sha256=scene_sha256(scene), controller=CONTROLLER, runs=RUNS, seed=SEED,
                          summary=(st.get("result") or {}).get("summary"))
        print("playtest", label, res[label]["job"], res[label]["phase"], res[label]["wall_s"])
        write(ART / "playtests.json", res)


if __name__ == "__main__":
    stages = sys.argv[1:] or ["cv", "gemma", "world", "render", "playtest"]
    for s in stages:
        globals()[f"stage_{s}"]()
