"""Drawing-B revision loop through the same functions the sketch-world MCP tools call (WorldStore + Playtests).

manual roof edit -> patch from drawing B (river widened on paper) -> playtest -> lengthen bridge -> playtest.
    python -u experiments/report_drawing_2/revision_loop.py
"""
import json
import shutil
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "apps/world_mcp"))
from world_store import WorldStore  # noqa: E402
from playtest import Playtests  # noqa: E402

A = HERE / "artifacts/revision_b"
A.mkdir(parents=True, exist_ok=True)
store, jobs = WorldStore(), Playtests()
WORLD = "drawing_rev_b"
log = []


def step(name, data):
    log.append(dict(step=name, result=data)); print(name, json.dumps(data, ensure_ascii=False)[:300], flush=True)
    return data


def playtest(label, route):
    s = store.effective(WORLD)
    job = jobs.start(WORLD, s["scene_revision"], s, route, "both")
    while True:
        time.sleep(3); st = jobs.status(job)
        if st["phase"] in ("completed", "failed", "cancelled"):
            break
    if st["phase"] != "completed":
        raise RuntimeError(st["message"])
    shutil.copy(st["files"]["plot"], A / f"{label}.png")
    return step(label, [{k: r[k] for k in ("controller", "result", "simulation_s", "floor_sequence", "final_position_m")} |
                        dict(crossed=any(c["crossed"] for c in r["bridge_crossings"])) for r in st["result"]["results"]])


if WORLD in store.list():
    shutil.rmtree(Path(store.folder) / WORLD)
step("create_world", store.create(WORLD, "drawing_report_2")["revision"])
step("record_manual_edit", store.record_manual_edit(WORLD, "house_1", "material_type", "stone")["user_overrides"])
rev = json.loads((HERE / "artifacts/revision_b.json").read_text())
route = rev["new_scene_route_m"]
playtest("1_drawing_a", route)
p = step("apply_patch_from_drawing_b", {k: v for k, v in store.patch(WORLD, 1, rev["operations"], "apply").items()
                                         if k in ("applied", "updated", "unchanged", "bridge_checks_after", "preserved_user_overrides", "new_revision")})
playtest("2_drawing_b_wide_river", route)
need = store.inspect(WORLD)["bridge_checks"][0]["min_length_to_reach_both_banks_m"]
fix = [dict(op="update", id="bridge_1", set=dict(size_m=[round(need + 5, 2), 2.28, 0.4]))]
step("fix_bridge", {k: v for k, v in store.patch(WORLD, 2, fix, "apply").items() if k in ("applied", "updated", "bridge_checks_after", "preserved_user_overrides")})
playtest("3_bridge_fixed", route)
step("final_house_material", next(e["material_type"] for e in store.effective(WORLD)["entities"] if e["id"] == "house_1"))
(A / "loop.json").write_text(json.dumps(log, indent=2, ensure_ascii=False), encoding="utf-8")
