"""R-17: real Unreal playtests of the product controllers 'both' (ppo + reactive) and 'both_jump' (ppo_jump + reactive_jump).

One deterministic run per controller (frozen policies, seed 0, start = the drawn route start). Every job is a normal
apps/world_mcp Playtests job, so the files are exactly what run_playtest/get_playtest produce.

    python -u experiments/rl_product_jump/run.py
"""
import json
import os
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "apps/world_mcp"))
from world_store import fixture_path  # noqa: E402
from playtest import Playtests  # noqa: E402

OUT = HERE / "artifacts"
BASELINE_ROUTE = [[22.2, 31.1], [38, 37.5], [61.9, 37.5], [71.9, 43.85]]  # the route used by apps/world_mcp tests
WORLDS = ["baseline", "gap_bridge", "drawing_3", "drawing_report_2", "drawing_hybrid_2", "drawing_v3_a"]
DRAWING_WORLDS = ["drawing_3", "drawing_report_2", "drawing_hybrid_2", "drawing_v3_a"]  # Studio-default rule
RANK = dict(success=2, timeout=1, fall=1)  # success >= fall/timeout


def run(jobs, world, scene, route, controller):
    job = jobs.start(world, scene["scene_revision"], scene, route, controller)
    while True:
        time.sleep(2)
        st = jobs.status(job)
        if st["phase"] in ("completed", "failed", "cancelled"):
            print(world, controller, st["phase"], st.get("message"), flush=True)
            return job, st


def main():
    t0 = time.time(); rows, jobs_index = [], []
    for world in WORLDS:
        try:
            path = fixture_path(world)
        except Exception:
            print("skip (fixture not present):", world, flush=True); continue
        scene = json.loads(Path(path).read_text(encoding="utf-8"))
        route = scene.get("route_m") or (BASELINE_ROUTE if world == "baseline" else [])
        jobs = Playtests(str(OUT / world))
        for controller in ("both", "both_jump"):
            job, st = run(jobs, world, scene, route, controller)
            jobs_index.append(dict(world=world, controller=controller, job=job, phase=st["phase"], message=st.get("message"),
                                   folder=os.path.relpath(OUT / world / job, ROOT)))
            if st["phase"] != "completed":
                continue
            meta = st["result"]["metadata"]
            for r in st["result"]["results"]:
                rows.append(dict(world=world, request=controller, controller=r["controller"], kind=r["controller_kind"],
                                 result=r["result"], sim_s=r["simulation_s"], jumps=r.get("jumps", 0),
                                 bridge_crossed=any(c["crossed"] for c in r["bridge_crossings"]),
                                 floor_sequence=r["floor_sequence"], checkpoints=f"{r['checkpoints_reached']}/{r['total_checkpoints']}",
                                 job=job, wall_s=meta["wall_s"]))
    res = {(r["world"], r["controller"]): r["result"] for r in rows}
    compared = [dict(world=w, ppo=res.get((w, "ppo")), ppo_jump=res.get((w, "ppo_jump"))) for w in DRAWING_WORLDS
                if (w, "ppo") in res or (w, "ppo_jump") in res]
    ok = bool(compared) and all(c["ppo"] and c["ppo_jump"] and RANK[c["ppo_jump"]] >= RANK[c["ppo"]] for c in compared)
    decision = dict(rule="switch Studio default to both_jump only if ppo_jump outcome >= ppo outcome (success >= fall/timeout) on every drawing world",
                    drawing_worlds=compared, studio_default="both_jump" if ok else "both")
    summary = dict(note="One deterministic run per controller (seed 0, frozen policies, start = drawn route start). "
                        "Not a success rate; a failed run is not proof the route is impossible.",
                   wall_s=round(time.time() - t0, 1), rows=rows, jobs=jobs_index, decision=decision)
    (OUT / "summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(json.dumps(decision, indent=1), flush=True)


if __name__ == "__main__":
    main()
