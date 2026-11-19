"""R-20.1: where does a bridge get shorter? Measure extraction (A), scene JSON / 2D precheck (B) and the Unreal build (C).

All drawings are code-drawn synthetic images (not hand drawings or phone photos). Fixtures are labelled by their own
description. Outputs go only to experiments/bridge_length_r20/artifacts/<phase>/.

    python experiments/bridge_length_r20/measure.py scenes   --phase before   # stage A + B, writes scenes/*.json
    python experiments/bridge_length_r20/measure.py unreal   --phase before   # stage C raw samples (editor closed)
    python experiments/bridge_length_r20/measure.py derive   --phase before   # measure.json from the raw samples
    python experiments/bridge_length_r20/measure.py playtest --phase before   # real Unreal playtests, both_jump 10 runs seed 0
    python experiments/bridge_length_r20/measure.py capture  --phase before   # editor sync + engine viewport capture
"""
import argparse
import hashlib
import json
import math
import shutil
import subprocess
import sys
import time
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
for sub in ("apps/world_mcp", "apps/sketch_to_world", "apps/studio", "scripts"):
    sys.path.insert(0, str(ROOT / sub))

import cv2  # noqa: E402

PROJECT = ROOT / "unreal/SketchWorld"
SCENES_DIR = PROJECT / "Content/Scenes"
EDITOR_EXE = r"D:\epic\UE_5.8\Engine\Binaries\Win64\UnrealEditor.exe"
UPROJECT = str(PROJECT / "SketchWorld.uproject")
THRESHOLD_M = 0.25      # a stage "shortens/changes" the bridge when it deviates from the previous stage by more
TIE_M = 0.001           # rendered tops within 1 mm count as coplanar (z-fighting, no defined winner)
SYNTH = "code-drawn synthetic"
RUNS, SEED, CONTROLLER = 10, 0, "both_jump"
REQ = dict(before="R-20.1", after="R-20")  # before: measurement before any fix; after: re-measurement with the R-20 fix


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def rel(p):
    return str(Path(p).resolve().relative_to(ROOT)).replace("\\", "/")


def out_dir(phase):
    d = HERE / "artifacts" / phase
    d.mkdir(parents=True, exist_ok=True)
    return d


def wjson(path, data):
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    Path(path).write_text(json.dumps(data, indent=1, ensure_ascii=False), encoding="utf-8")


def rjson(path):
    return json.loads(Path(path).read_text(encoding="utf-8-sig"))


# ---------------------------------------------------------------- truth
def tilted_len_m(length_px, yaw_deg, sx, sy):
    """Metric length of a deck drawn length_px long at yaw_deg in an image with per-axis scale sx, sy (m/px)."""
    a = math.radians(yaw_deg)
    return length_px * math.hypot(math.cos(a) * sx, math.sin(a) * sy)


def truth_px(center_px, length_px, yaw_deg, sx, sy, river_cx_px, river_w_px):
    a = math.radians(yaw_deg)
    hx = length_px / 2 * math.cos(a)
    return dict(length_m=round(tilted_len_m(length_px, yaw_deg, sx, sy), 3), center_m=[round(center_px[0] * sx, 3), round(center_px[1] * sy, 3)],
                yaw_deg=yaw_deg, west_end_x_m=round((center_px[0] - hx) * sx, 3), east_end_x_m=round((center_px[0] + hx) * sx, 3),
                river_left_m=round((river_cx_px - river_w_px / 2) * sx, 3), river_right_m=round((river_cx_px + river_w_px / 2) * sx, 3))


def truth_m(center_m, length_m, yaw_deg, river_left, river_right):
    a = math.radians(yaw_deg)
    hx = length_m / 2 * math.cos(a)
    return dict(length_m=length_m, center_m=list(center_m[:2]), yaw_deg=yaw_deg, west_end_x_m=round(center_m[0] - hx, 3),
                east_end_x_m=round(center_m[0] + hx, 3), river_left_m=round(river_left, 3), river_right_m=round(river_right, 3))


def finish_truth(t):
    if t.get("west_end_x_m") is not None:
        t["west_over_land_m"] = round(t["river_left_m"] - t["west_end_x_m"], 3)
        t["east_over_land_m"] = round(t["east_end_x_m"] - t["river_right_m"], 3)
        t["reaches_both_banks"] = t["west_over_land_m"] > 0 and t["east_over_land_m"] > 0
    return t


def path_x_at(path, y):
    for (x0, y0), (x1, y1) in zip(path, path[1:]):
        if y0 <= y <= y1:
            return x0 + (x1 - x0) * (y - y0) / max(y1 - y0, 1e-9)
    return path[-1][0]


def painted_case(name, **kw):
    from test_extract import painted, S_CURVE
    img = painted(**kw)
    sx, sy = 50.0 / 1000, 30.0 / 750
    half = kw.get("river_half", 60)
    if kw.get("river_curve"):
        cx, w = path_x_at(S_CURVE, 420), 120  # bridge row 420 lies on the vertical part x=500 of the S-curve
    else:
        cx, w = 500, 2 * half
    t = truth_px((500, 420), 240, kw.get("bridge_angle", 0.0), sx, sy, cx, w)
    t["source"] = f"apps/sketch_to_world/test_extract.painted({', '.join(f'{k}={v}' for k, v in kw.items())}): deck 240 px, river {w} px"
    return dict(case=name, img=img, world=[50.0, 30.0], truth=t, painted=kw)


def drawing_cases():
    """(case, image path or array, world, truth) for every code-drawn drawing with known bridge truth."""
    A = ROOT / "experiments"
    out = []
    d3 = rjson(A / "drawing_3/artifacts/truth.json")
    W, H = d3["world_size_m"]; sx, sy = W / 1000, H / 750   # truth.json world 80 x 60 m over 1000 x 750 px
    b = d3["bridge"]
    t = truth_px(b["center_px"], b["length_px"], b["yaw_deg"], sx, sy, d3["river"]["center_x_px"], d3["river"]["width_px"])
    t["source"] = "experiments/drawing_3/artifacts/truth.json (px, world_size_m from the same file)"
    out.append(dict(case="drawing_3", path=A / "drawing_3/artifacts/drawing.png", world=[W, H], truth=t))
    for case, img, tr in (("report_drawing_2_a", "drawing.png", "truth.json"), ("report_drawing_2_b", "drawing_b.png", "drawing_b.truth.json")):
        d = rjson(A / "report_drawing_2/artifacts" / tr)
        W, H = d["world_size_m"]; sx, sy = W / 1000, H / 750
        b = d["bridge"]
        t = truth_px(b["center_px"], b["length_px"], b["yaw_deg"], sx, sy, d["river"]["center_x_px"], d["river"]["width_px"])
        t["source"] = f"experiments/report_drawing_2/artifacts/{tr} (px)"
        out.append(dict(case=case, path=A / "report_drawing_2/artifacts" / img, world=[W, H], truth=t))
    v3 = rjson(A / "drawing_v3/artifacts/truth.json")
    for k in ("a", "b"):
        v = v3["versions"][k]; b = v["bridge"]
        cx = path_x_at(v["river"]["centerline_m"], b["center_m"][1]); hw = v["river"]["width_m"] / 2
        t = truth_m(b["center_m"], b["length_m"], b["yaw_deg"], cx - hw, cx + hw)
        t["source"] = f"experiments/drawing_v3/artifacts/truth.json versions.{k} (m; river x at the bridge row from centerline_m)"
        out.append(dict(case=f"drawing_v3_{k}", path=A / "drawing_v3/artifacts" / v["image"], world=list(v3["world_size_m"]), truth=t))
    vo = rjson(A / "drawing_vocab/artifacts/truth.json")
    bb = next(o for o in vo["objects"] if o["type"] == "bridge")["bbox_m"]
    rb = next(o for o in vo["objects"] if o["type"] == "river")["bbox_m"]
    t = truth_m([(bb[0] + bb[2]) / 2, (bb[1] + bb[3]) / 2], bb[2] - bb[0], 0, rb[0], rb[2])
    t["source"] = "experiments/drawing_vocab/artifacts/truth.json objects bridge/river bbox_m (axis-aligned)"
    out.append(dict(case="drawing_vocab", path=A / "drawing_vocab/artifacts/drawing_vocab.png", world=list(vo["world_size_m"]), truth=t))
    for k in ("a", "b"):
        g = rjson(A / f"sketch_revision/artifacts/drawing_{k}.ground_truth.json")
        t = dict(length_m=g["bridge_length_m"], river_width_m=g["river_width_m"], reaches_both_banks=g["bridge_spans_river"],
                 west_end_x_m=None, source=f"experiments/sketch_revision/artifacts/drawing_{k}.ground_truth.json (length and spans flag only; "
                                           "bridge center not recorded, so per-end over-land truth is unknown)")
        out.append(dict(case=f"sketch_revision_{k}", path=A / f"sketch_revision/artifacts/drawing_{k}.png", world=list(g["world_size_m"]),
                        truth=t, crop=g["map_frame_px"]))
    out += [painted_case("painted_default"), painted_case("painted_angle12", bridge_angle=12.0),
            painted_case("painted_half130", river_half=130), painted_case("painted_curve", river_curve=True)]
    for c in out:
        finish_truth(c["truth"])
    return out


# ---------------------------------------------------------------- stage A + B
def bridges_of(scene):
    return [e for e in scene["entities"] if e["type"] == "bridge"]


def yaw_ends(b):
    a = math.radians(b.get("yaw_deg", 0.0)); h = b["size_m"][0] / 2
    return round(b["center_m"][0] - h * math.cos(a), 3), round(b["center_m"][0] + h * math.cos(a), 3)


def nearest(bridges, truth):
    c = truth.get("center_m")
    if not bridges:
        return None
    if not c:
        return max(bridges, key=lambda b: b["size_m"][0])
    return min(bridges, key=lambda b: math.dist(b["center_m"][:2], c))


def b_rows(scene, check_fn):
    rows = []
    checks = {c["bridge"]: c for c in check_fn(scene["entities"])}
    for b in bridges_of(scene):
        c = checks.get(b["id"], {})
        we, ee = yaw_ends(b)
        rows.append(dict(id=b["id"], scene_length_m=b["size_m"][0], width_m=b["size_m"][1], yaw_deg=b.get("yaw_deg", 0.0),
                         center_m=b["center_m"], river_width_m=c.get("river_width_m"),
                         precheck_west_over_land_m=c.get("west_end_over_land_m"), precheck_east_over_land_m=c.get("east_end_over_land_m"),
                         precheck_min_length_m=c.get("min_length_to_reach_both_banks_m"), precheck_reaches_both_banks=c.get("reaches_both_banks"),
                         precheck_end_x_m=[round(b["center_m"][0] - b["size_m"][0] / 2, 3), round(b["center_m"][0] + b["size_m"][0] / 2, 3)],
                         yaw_aware_end_x_m=[we, ee], needs_confirmation=b.get("needs_confirmation", False),
                         confirmation_reason=b.get("confirmation_reason", ""),
                         # R-20 fields (present only when bridge_checks has them, i.e. the 'after' code)
                         precheck_bank_margin_m=c.get("bank_margin_m"), precheck_proposed_length_m=c.get("proposed_length_m"),
                         precheck_end_short_of_bank=c.get("end_short_of_bank"),
                         flag_bridge_end_short_of_bank="bridge_end_short_of_bank" in b.get("confirmation_reason", "")))
    return rows


EXT_SOURCE = "draw_report_drawing_2_b"  # drawing 2-B (as drawn: 2.5 m short per end) -> the user's 'extend to reach both banks'


def extended_2b(phase):
    """R-20 after: drawing 2-B's stage-B scene in a fresh temp WorldStore (runtime/r20_store_<phase>), the extension recorded as
    a size_m user_choice override with provenance (the Studio's built=True path), and the effective scene."""
    from world_store import WorldStore, bridge_checks
    folder = ROOT / "runtime" / f"r20_store_{phase}"
    shutil.rmtree(folder, ignore_errors=True)
    store = WorldStore(str(folder)); world = "r20_drawing_2b_extended"
    scene = rjson(out_dir(phase) / "scenes" / f"{EXT_SOURCE}.json")
    (folder / world).mkdir(parents=True)
    store._commit(world, scene, dict(source=f"experiments/bridge_length_r20 scenes/{EXT_SOURCE}.json", operations=[]))
    c = next(x for x in bridge_checks(scene["entities"]) if x["bridge"] == "bridge_1")
    b = next(e for e in scene["entities"] if e["id"] == "bridge_1")
    size = [c["proposed_length_m"], *b["size_m"][1:]]
    prov = dict(reason="bridge_end_short_of_bank", drawn_size_m=b["size_m"], proposed_length_m=c["proposed_length_m"],
                min_length_to_reach_both_banks_m=c["min_length_to_reach_both_banks_m"], bank_margin_m=c["bank_margin_m"], revision=1,
                note="recorded by experiments/bridge_length_r20/measure.py as the user's choice (same WorldStore call as the Studio)")
    store.record_manual_edit(world, "bridge_1", "size_m", size, source="user_choice", provenance=prov)
    eff = store.effective(world)
    return store, world, eff, dict(check_before=c, provenance=prov, inspect_bridge_checks=store.inspect(world)["bridge_checks"],
                                   override_sources=store.override_sources(world), store=rel(folder))


def normalized(scene):
    s = json.loads(json.dumps(scene))
    s["scene_revision"], s["base_revision"] = 1, 0
    return s


def fixture_label(desc):
    d = desc.lower()
    hand = ("manually authored", "hand-written", "code-written", "hand-edited", "hand written")
    return "hand-written fixture" if any(k in d for k in hand) else \
        "tracked fixture from a recorded extraction/model run on a code-drawn synthetic drawing"


def cmd_scenes(phase):
    import numpy as np  # noqa: F401
    import pipeline
    from extract import extract, DrawingError
    from world_store import bridge_checks
    out = out_dir(phase); scenes = out / "scenes"; inputs = out / "inputs"
    for d in (scenes, inputs):
        d.mkdir(exist_ok=True)
    pipeline.SESSIONS = ROOT / "runtime" / f"r20_sessions_{phase}"
    shutil.rmtree(pipeline.SESSIONS, ignore_errors=True)
    t_all = time.time(); cases = []
    for c in drawing_cases():
        t0 = time.time()
        if "img" in c:
            path = inputs / f"{c['case']}.png"; cv2.imwrite(str(path), c["img"])
            src = dict(input=rel(path), input_sha256=sha(path), input_note="written by this script from test_extract.painted")
        else:
            path = c["path"]; src = dict(input=rel(path), input_sha256=sha(path))
        img = cv2.imread(str(path))
        row = dict(case=c["case"], kind="drawing", label=SYNTH, world_size_m=c["world"], truth=c["truth"], **src)
        # Stage A: CV extraction alone (extract.extract on the image, or on the map frame crop).
        a_img = img[c["crop"][1]:c["crop"][3], c["crop"][0]:c["crop"][2]] if c.get("crop") else img
        try:
            ents, _, report = extract(a_img, c["world"])
            bs = [e for e in ents if e["type"] == "bridge"]
            b = nearest(bs, c["truth"])
            row["stage_a"] = dict(method="extract.extract (CV)" + (f" on map_frame_px crop {c['crop']}" if c.get("crop") else ""),
                                  bridges=[dict(id=e["id"], length_m=e["size_m"][0], width_m=e["size_m"][1], yaw_deg=e.get("yaw_deg", 0.0),
                                                center_m=e["center_m"], px=report["objects"].get(e["id"])) for e in bs],
                                  matched=b["id"] if b else None, extracted_length_m=b["size_m"][0] if b else None)
        except DrawingError as e:
            row["stage_a"] = dict(method="extract.extract (CV)", error=f"DrawingError: {e}")
        # Stage B: Studio path (load_drawing + interpret cv) -> scene JSON -> world_store.bridge_checks.
        try:
            sess = pipeline.Session(f"{phase}_{c['case']}")
            p, note = pipeline.load_drawing(sess, path)
            scene = normalized(pipeline.interpret(sess, p, c["world"], "cv"))
            name = f"draw_{c['case']}.json"; wjson(scenes / name, scene)
            rows = b_rows(scene, bridge_checks)
            b = nearest(bridges_of(scene), c["truth"])
            row["stage_b"] = dict(method="pipeline.load_drawing + pipeline.interpret(mode='cv'), world_store.bridge_checks",
                                  load_note=note, scene_file=f"scenes/{name}", scene_sha256=sha(scenes / name), bridges=rows,
                                  matched=b["id"] if b else None)
        except Exception as e:  # DrawingError or contract error: the error text is the result
            row["stage_b"] = dict(method="pipeline.load_drawing + pipeline.interpret(mode='cv')", error=f"{type(e).__name__}: {e}")
        row["wall_s"] = round(time.time() - t0, 2)
        cases.append(row); print(c["case"], row["stage_a"].get("extracted_length_m", row["stage_a"].get("error")),
                                 [r["scene_length_m"] for r in row["stage_b"].get("bridges", [])] or row["stage_b"].get("error"), flush=True)
    # Hybrid: recorded outputs only (SAM 3.1 + Gemma is not re-run here).
    for case, p, truth_case in (("hybrid_drawing_v3_a", ROOT / "experiments/drawing_v3/artifacts/scene_hybrid_a.checked.json", "drawing_v3_a"),
                                ("hybrid_report_drawing_2_a", SCENES_DIR / "drawing_hybrid_2.json", "report_drawing_2_a")):
        t0 = time.time(); scene = rjson(p)
        truth = next(r["truth"] for r in cases if r["case"] == truth_case)
        name = f"hyb_{case}.json"; wjson(scenes / name, normalized(scene))
        b = nearest(bridges_of(scene), truth)
        cases.append(dict(case=case, kind="hybrid_recorded", label=f"{SYNTH}; recorded run, not re-run", input=rel(p), input_sha256=sha(p),
                          source_image=scene.get("source_image"), world_size_m=scene["world_size_m"], truth=truth,
                          stage_a=dict(method="recorded hybrid output (SAM 3.1 + Gemma), not re-run", extracted_length_m=b["size_m"][0] if b else None,
                                       matched=b["id"] if b else None),
                          stage_b=dict(method="world_store.bridge_checks on the recorded scene", scene_file=f"scenes/{name}",
                                       scene_sha256=sha(scenes / name), bridges=b_rows(scene, bridge_checks), matched=b["id"] if b else None),
                          wall_s=round(time.time() - t0, 2)))
    # Every git-tracked fixture with a bridge (truth = the fixture itself).
    tracked = subprocess.check_output(["git", "ls-files", "unreal/SketchWorld/Content/Scenes/*.json"], cwd=ROOT, text=True).split()
    for f in sorted(tracked):
        p = ROOT / f; scene = rjson(p)
        if not bridges_of(scene):
            continue
        t0 = time.time(); name = f"fix_{p.stem}.json"; wjson(scenes / name, normalized(scene))
        rows = b_rows(scene, bridge_checks)
        cases.append(dict(case=f"fixture_{p.stem}", kind="fixture", label=fixture_label(scene.get("description", "")), input=f, input_sha256=sha(p),
                          original_revision=[scene["scene_revision"], scene["base_revision"]], world_size_m=scene["world_size_m"],
                          truth=dict(source="the fixture itself", bridges={r["id"]: dict(length_m=r["scene_length_m"],
                                                                                          reaches_both_banks=r["precheck_reaches_both_banks"]) for r in rows}),
                          stage_b=dict(method="tracked fixture (rev normalized to 1/0 for a fresh builder), world_store.bridge_checks",
                                       scene_file=f"scenes/{name}", scene_sha256=sha(scenes / name), bridges=rows),
                          wall_s=round(time.time() - t0, 2)))
    if phase == "after":  # the user's 'extend to reach both banks' on drawing 2-B, as a world-store user choice (R-20)
        t0 = time.time(); _, world, eff, info = extended_2b(phase)
        name = f"{EXT_SOURCE}_extended.json"; wjson(scenes / name, normalized(eff))
        src = next(r for r in cases if r["case"] == "report_drawing_2_b")
        cases.append(dict(case="report_drawing_2_b_extended", kind="user_choice_extension",
                          label=f"{SYNTH}; drawing 2-B with the user's 'extend to reach both banks' choice (size_m user_choice override), not a drawing",
                          input=f"scenes/{EXT_SOURCE}.json", input_sha256=sha(scenes / f"{EXT_SOURCE}.json"), world=world,
                          world_size_m=eff["world_size_m"], truth=src["truth"], extension=info,
                          stage_a=dict(method="same extraction as report_drawing_2_b", extracted_length_m=src["stage_a"].get("extracted_length_m"),
                                       matched="bridge_1"),
                          stage_b=dict(method="WorldStore.effective (base = drawn scene + size_m user_choice), world_store.bridge_checks",
                                       scene_file=f"scenes/{name}", scene_sha256=sha(scenes / name), bridges=b_rows(eff, bridge_checks),
                                       matched="bridge_1"),
                          wall_s=round(time.time() - t0, 2)))
    note = ("Drawings are code-drawn synthetic images, not hand drawings or phone photos. bridge_checks is a 2D precheck "
            + ("that ignores yaw_deg (precheck_end_x_m); yaw_aware_end_x_m is computed by this script." if phase == "before" else
               "with yaw-aware ends (R-20), bank margin 1.0 m and proposed_length_m; precheck_end_x_m is still the axis-aligned end, "
               "yaw_aware_end_x_m the rotated one."))
    wjson(out / "stage_ab.json", dict(requirement="R-20.1" if phase == "before" else "R-20", phase=phase, date=time.strftime("%Y-%m-%d %H:%M:%S"), runs=1,
                                      note=note,
                                      total_wall_s=round(time.time() - t_all, 1), cases=cases))
    print("stage_ab.json:", len(cases), "cases,", round(time.time() - t_all, 1), "s")


# ---------------------------------------------------------------- stage C (Unreal)
def editor_pids():
    ps = ("Get-CimInstance Win32_Process -Filter \"Name='UnrealEditor.exe'\" | "
          "Where-Object { $_.CommandLine -like '*SketchWorld.uproject*' } | ForEach-Object { $_.ProcessId }")
    out = subprocess.run(["powershell", "-NoProfile", "-Command", ps], capture_output=True, text=True).stdout
    return [int(x) for x in out.split() if x.strip().isdigit()]


def close_editor():
    """Close this project's editor gracefully (CloseMainWindow, wait up to 120 s); never kill."""
    for pid in editor_pids():
        ps = f"$p=Get-Process -Id {pid} -ErrorAction SilentlyContinue; if ($p) {{ [void]$p.CloseMainWindow(); [void]$p.WaitForExit(120000); $p.HasExited }}"
        res = subprocess.run(["powershell", "-NoProfile", "-Command", ps], capture_output=True, text=True).stdout.strip()
        print("closed SketchWorld editor", pid, res, flush=True)
    if editor_pids():
        raise SystemExit("SketchWorld editor did not close within 120 s; not killing it")


def cmd_unreal(phase):
    out = out_dir(phase); scenes = (out / "scenes").resolve()
    close_editor()
    for f in scenes.glob("*.unreal.json"):
        f.unlink()  # outputs of an earlier run of this same phase
    t0 = time.time()
    p = subprocess.run(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", str(PROJECT / "Scripts/mvp.ps1"),
                        "-Action", "BridgeMeasure", "-MeasureDir", str(scenes)], capture_output=True, text=True)
    wall = round(time.time() - t0, 1)
    (out / "bridge_measure_terminal.log").write_text(p.stdout + p.stderr, encoding="utf-8")
    shutil.copy(PROJECT / "Validation/bridge_measure.log", out / "bridge_measure.log")
    shutil.copy(PROJECT / "Validation/AutomationR20/index.json", out / "bridge_measure_automation_index.json")
    made = sorted(f.name for f in scenes.glob("*.unreal.json"))
    wjson(out / "unreal_run.json", dict(command="unreal/SketchWorld/Scripts/mvp.ps1 -Action BridgeMeasure -MeasureDir artifacts/%s/scenes" % phase,
                                        exit_code=p.returncode, wall_s=wall, outputs=len(made), date=time.strftime("%Y-%m-%d %H:%M:%S")))
    print("BridgeMeasure exit", p.returncode, wall, "s,", len(made), "unreal.json")
    if p.returncode:
        raise SystemExit(p.returncode)


# ---------------------------------------------------------------- derive
def runs_of(samples, pred):
    """Contiguous runs [(s0, s1, n)] of samples where pred holds."""
    out, cur = [], None
    for s in samples:
        if pred(s):
            cur = [s["s"], s["s"], 1] if cur is None else [cur[0], s["s"], cur[2] + 1]
        elif cur:
            out.append(tuple(cur)); cur = None
    if cur:
        out.append(tuple(cur))
    return out


def center_run(runs):
    return min(runs, key=lambda r: 0 if r[0] <= 0 <= r[1] else min(abs(r[0]), abs(r[1])), default=None)


def derive_bridge(b, terrain, step, scene_b):
    S = sorted(b["samples"], key=lambda s: s["s"]); bid = b["id"]
    yaw = math.radians(b["yaw_deg"]); cx = b["center_m"][0]
    x_of = lambda s: round(cx + s * math.cos(yaw), 3)
    # Deck collision extent: trace against the bridge's own colliding components (coplanar terrain cannot win it).
    deck = center_run(runs_of(S, lambda s: s["bridge_only_hit"]))
    on_deck = [s for s in S if deck and deck[0] <= s["s"] <= deck[1]]
    shared = center_run(runs_of(S, lambda s: s["hit"] == bid))
    land = lambda s: s["hit_without_bridge"] == terrain
    tie = lambda s: (s["top_owner"] == bid and s["second_owner"] not in ("", bid) and abs(s["top_z"] - s["second_z"]) < TIE_M) or \
                    (s["second_owner"] == bid and abs(s["top_z"] - s["second_z"]) < TIE_M)
    vis = lambda s: s["top_owner"] == bid and (s["second_owner"] == "" or s["top_z"] - s["second_z"] >= TIE_M)
    occ = Counter(s["top_owner"] for s in on_deck if s["top_owner"] != bid and not tie(s))
    vrun = center_run(runs_of(S, vis))
    L = lambda xs: round(len(xs) * step, 3)
    pre = scene_b or {}
    r = dict(id=bid, scene_length_m=b["size_m"][0], yaw_deg=b["yaw_deg"],
             collision_deck_s_m=[deck[0], deck[1]] if deck else None, collision_length_m=round(deck[2] * step, 3) if deck else 0.0,
             collision_end_x_m=[x_of(deck[0] - step / 2), x_of(deck[1] + step / 2)] if deck else None,
             deck_top_z_m=sorted({s["bridge_only_z"] for s in on_deck}),
             shared_trace_bridge_length_m=round(shared[2] * step, 3) if shared else 0.0,
             shared_trace_terrain_on_deck_m=L([s for s in on_deck if s["hit"] == terrain]),
             deck_over_land_m=dict(west=L([s for s in on_deck if s["s"] < 0 and land(s)]), east=L([s for s in on_deck if s["s"] > 0 and land(s)])),
             visible_length_m=L([s for s in on_deck if vis(s)]),
             visible_center_run_m=round(vrun[2] * step, 3) if vrun else 0.0,
             visible_over_land_m=dict(west=L([s for s in on_deck if s["s"] < 0 and land(s) and vis(s)]),
                                      east=L([s for s in on_deck if s["s"] > 0 and land(s) and vis(s)])),
             tie_length_m=L([s for s in on_deck if tie(s)]),
             tie_owners={k: round(v * step, 3) for k, v in Counter(s["second_owner"] if s["top_owner"] == bid else s["top_owner"]
                                                                    for s in on_deck if tie(s)).items()},
             occluded_by={k: round(v * step, 3) for k, v in occ.items()},
             precheck_end_x_m=pre.get("precheck_end_x_m"), yaw_aware_end_x_m=pre.get("yaw_aware_end_x_m"),
             precheck_over_land_m=dict(west=pre.get("precheck_west_over_land_m"), east=pre.get("precheck_east_over_land_m")),
             precheck_reaches_both_banks=pre.get("precheck_reaches_both_banks"), resolution_m=step)
    if deck and pre.get("precheck_end_x_m"):
        r["engine_minus_precheck_end_x_m"] = [round(r["collision_end_x_m"][0] - pre["precheck_end_x_m"][0], 3),
                                              round(r["collision_end_x_m"][1] - pre["precheck_end_x_m"][1], 3)]
    return r


def cmd_derive(phase):
    out = out_dir(phase); t0 = time.time()
    ab = rjson(out / "stage_ab.json"); by_file = {}
    for c in ab["cases"]:
        f = (c.get("stage_b") or {}).get("scene_file")
        if f:
            by_file[Path(f).stem] = c
    rows, stage_counts = [], Counter()
    for f in sorted((out / "scenes").glob("*.unreal.json")):
        raw = rjson(f); stem = f.name[:-len(".unreal.json")]
        scene = rjson(out / "scenes" / f"{stem}.json"); case = by_file.get(stem, {})
        terrain = next(e["id"] for e in scene["entities"] if e["type"] == "terrain")
        b_by_id = {r["id"]: r for r in case.get("stage_b", {}).get("bridges", [])}
        entry = dict(scene=f"scenes/{stem}.json", raw=f"scenes/{f.name}", raw_sha256=sha(f), case=case.get("case"), label=case.get("label"),
                     apply_success=raw["apply_success"], apply_error=raw["apply_error"], bridges=[])
        for b in raw["bridges"]:
            d = derive_bridge(b, terrain, raw["step_m"], b_by_id.get(b["id"]))
            truth = case.get("truth", {})
            if case.get("kind") == "fixture":
                tb = truth["bridges"].get(b["id"], {}); t_len, t_reach = tb.get("length_m"), tb.get("reaches_both_banks")
                a_len = None
            else:
                matched = case["stage_b"].get("matched") == b["id"]
                t_len, t_reach = (truth.get("length_m"), truth.get("reaches_both_banks")) if matched else (None, None)
                a_len = case.get("stage_a", {}).get("extracted_length_m") if matched else None
            chain = [("A extraction vs truth", a_len, t_len), ("B scene JSON vs A", d["scene_length_m"], a_len),
                     ("C engine collision vs B", d["collision_length_m"], d["scene_length_m"]),
                     ("C engine visible vs engine collision", d["visible_length_m"], d["collision_length_m"])]
            steps = [dict(stage=n, length_m=x, previous_m=p, delta_m=round(x - p, 3) if x is not None and p is not None else None) for n, x, p in chain]
            d.update(truth_length_m=t_len, truth_reaches_both_banks=t_reach, extracted_length_m=a_len, stages=steps,
                     deviating_stages=[s["stage"] for s in steps if s["delta_m"] is not None and abs(s["delta_m"]) > THRESHOLD_M])
            if t_reach:
                stage_counts.update(d["deviating_stages"])
            entry["bridges"].append(d)
        rows.append(entry)
    reach = [b for r in rows for b in r["bridges"] if b["truth_reaches_both_banks"]]
    n = len(reach)
    def deltas(stage):
        return sorted(st["delta_m"] for b in reach for st in b["stages"] if st["stage"] == stage and st["delta_m"] is not None)
    named = [dict(stage=s, bridges=k, of=n, measured=len(deltas(s)), median_delta_m=deltas(s)[len(deltas(s)) // 2],
                  min_delta_m=deltas(s)[0], max_delta_m=deltas(s)[-1]) for s, k in stage_counts.most_common()]
    wjson(out / "measure.json", dict(
        requirement=REQ[phase], phase=phase, date=time.strftime("%Y-%m-%d %H:%M:%S"), runs=1, step_m=0.05, threshold_m=THRESHOLD_M, tie_m=TIE_M,
        inputs=dict(stage_ab="stage_ab.json", raw=[r["raw"] for r in rows], unreal_run=rjson(out / "unreal_run.json")),
        definitions=dict(
            collision_length_m="contiguous samples around the deck center where a down trace against the bridge actor's colliding "
                               "components (LineTraceComponent) hits, x step",
            shared_trace_bridge_length_m="contiguous samples where the scene-wide trace (ECC_Visibility) reports the bridge; where the deck "
                                         "top is coplanar with the terrain top either actor may be reported",
            shared_trace_terrain_on_deck_m="deck samples where the scene-wide trace reports the terrain instead of the bridge (coplanar tops)",
            deck_over_land_m="collision-deck samples whose trace without the bridge hits the terrain (west: s<0, east: s>0)",
            visible_length_m=f"collision-deck samples where the bridge's rendered top face is the highest by >= {TIE_M} m",
            tie_length_m=f"collision-deck samples where the bridge top and another owner's top are within {TIE_M} m (coplanar, z-fighting)",
            occluded_by="owner of a rendered surface above the deck (not a tie)",
            rendered_top="top face of the mesh's local bounds box (exact for cube parts; bounds only for CC0 models)",
            stages="a stage is named when its length deviates from the previous stage by > threshold_m; counted on bridges whose truth reaches both banks"),
        bridges_truth_reaching_both_banks=n, shortening_stages=named,
        finding=(f"{named[0]['stage']}: {named[0]['bridges']}/{n} bridges, median delta {named[0]['median_delta_m']} m" if named else "no stage deviates"),
        wall_s=round(time.time() - t0, 2), scenes=rows))
    print("measure.json:", len(rows), "scenes,", n, "bridges reaching both banks; stages:", named)


# ---------------------------------------------------------------- playtests
def cmd_playtest(phase):
    from playtest import Playtests
    out = out_dir(phase) / "playtests"; t_all = time.time(); rows = []
    cases = [("fixture_drawing_3", "drawing_3", SCENES_DIR / "drawing_3.json"),
             ("fixture_drawing_v3_a", "drawing_v3_a", SCENES_DIR / "drawing_v3_a.json"),
             ("fixture_gap_bridge", "gap_bridge", SCENES_DIR / "gap_bridge.json"),
             ("drawing_2b_stage_b", "r20_drawing_2b", out.parent / "scenes/draw_report_drawing_2_b.json")]
    if phase == "after":  # effective scene of the temp store world with the size_m user choice (scenes/..._extended.json)
        _, world, eff, _ = extended_2b(phase)
        path = out.parent / "scenes" / f"{EXT_SOURCE}_extended.json"
        if rjson(path)["entities"] != normalized(eff)["entities"]:
            raise SystemExit(f"{path.name} differs from the store's effective scene; re-run 'scenes --phase after'")
        cases.append(("drawing_2b_user_extended", world, path))
    for label, world, path in cases:
        scene = rjson(path); jobs = Playtests(str(out / label)); t = time.time()
        job = jobs.start(world, 1, scene, scene["route_m"], CONTROLLER, runs=RUNS, seed=SEED)
        while (st := jobs.status(job))["phase"] not in ("completed", "failed", "cancelled"):
            time.sleep(3)
        print(label, job, st["phase"], round(time.time() - t, 1), "s", flush=True)
        row = dict(case=label, world=world, revision=1, input=rel(path), input_sha256=sha(path), job=job, phase=st["phase"],
                   message=st.get("message"), wall_s=round(time.time() - t, 1))
        if st["phase"] == "completed":
            res = st["result"]; md = res["metadata"]
            row.update(engine_wall_s=md.get("wall_s"), policy_sha256=md.get("policy_sha256"), jump_policy_sha256=md.get("jump_policy_sha256"),
                       summary=[{k: s.get(k) for k in ("controller", "controller_kind", "label", "runs", "successes", "falls", "timeouts",
                                                        "bridge_crossed_runs", "fall_points", "success_sim_s")} for s in res["summary"]])
            for s in res["summary"]:
                print("  ", s["controller"], s["label"], "falls", s["falls"], flush=True)
        rows.append(row)
    wjson(out / "summary.json", dict(requirement=REQ[phase], phase=phase, controller=CONTROLLER, runs_per_controller=RUNS, seed=SEED,
                                     note="both_jump = ppo_jump (learned BC+PPO, frozen) + reactive_jump (hand-written reference, not RL). "
                                          "A failed run is not proof that the route is impossible.",
                                     date=time.strftime("%Y-%m-%d %H:%M:%S"), total_wall_s=round(time.time() - t_all, 1), cases=rows))
    if any(r["phase"] != "completed" for r in rows):
        raise SystemExit("a playtest did not complete")


# ---------------------------------------------------------------- editor captures
def open_editor(timeout_s=900):
    from unreal_editor import UnrealEditor
    if not editor_pids():
        cmd = f'"{EDITOR_EXE}" "{UPROJECT}"'
        subprocess.run(["powershell", "-NoProfile", "-Command",
                        f"Invoke-CimMethod -ClassName Win32_Process -MethodName Create -Arguments @{{CommandLine='{cmd}'}} | Out-Null"], check=True)
        print("editor started", flush=True)
    t0 = time.time()
    while time.time() - t0 < timeout_s:
        try:
            UnrealEditor(timeout=10).call("editor_toolset.toolsets.scene.SceneTools", "get_current_level")
            return round(time.time() - t0, 1)
        except Exception:
            time.sleep(5)
    return None


def cmd_capture(phase):
    from editor_sync import EditorSync
    out = out_dir(phase) / "captures"; out.mkdir(exist_ok=True); t_all = time.time()
    ready = open_editor(); rows = []
    for case in ("drawing_v3_b", "drawing_3") + (("report_drawing_2_b_extended",) if phase == "after" else ()):
        path = out.parent / "scenes" / f"draw_{case}.json"; scene = rjson(path)
        row = dict(case=case, scene=rel(path), scene_sha256=sha(path), scene_revision=scene["scene_revision"], view="overview")
        if ready is None:
            row["error"] = "editor_unavailable"; rows.append(row); continue
        es = EditorSync(); t = time.time()
        row["sync"] = es.sync(scene); row["check"] = es.shows(scene)
        cap = es.capture(scene["world_size_m"], "overview", out_path=str(out / f"{case}_overview.png"))
        if "error" in cap:
            row["error"] = cap["error"]; row["capture"] = cap
        else:
            cap["path"] = rel(cap["path"]); row["capture"] = cap
        row["wall_s"] = round(time.time() - t, 1)
        wjson(out / f"{case}_overview.json", row); rows.append(row)
        print(case, row.get("error") or cap["sha256"], "shows_world", row["check"].get("shows_world"), flush=True)
    wjson(out / "summary.json", dict(requirement=REQ[phase], phase=phase, editor_ready_after_s=ready,
                                     note="Engine-rendered viewport captures (visual evidence only); a sync is not a playtest.",
                                     date=time.strftime("%Y-%m-%d %H:%M:%S"), total_wall_s=round(time.time() - t_all, 1), cases=rows))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("command", choices=["scenes", "unreal", "derive", "playtest", "capture"])
    ap.add_argument("--phase", choices=["before", "after"], required=True)
    a = ap.parse_args()
    dict(scenes=cmd_scenes, unreal=cmd_unreal, derive=cmd_derive, playtest=cmd_playtest, capture=cmd_capture)[a.command](a.phase)


if __name__ == "__main__":
    main()
