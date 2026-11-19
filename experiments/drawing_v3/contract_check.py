"""R-12 contract check: one real Unreal playtest (both controllers) on the curved_river fixture.

    python experiments/drawing_v3/contract_check.py

Uses a temporary WorldStore and Playtests folder, then copies result.json / result.png /
request.json / engine.log into artifacts/contract_check/ and writes run_info.json.
The fixture is hand-written (not extracted from a drawing). Results are copied as returned.
"""
import json
import os
import shutil
import sys
import tempfile
import time

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(ROOT, "apps", "world_mcp"))
from world_store import WorldStore, fixture_path, bridge_checks  # noqa: E402
from playtest import Playtests  # noqa: E402

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "artifacts", "contract_check")


def main():
    if os.path.exists(os.path.join(OUT, "result.json")):
        sys.exit(f"{OUT} already has a result; start a new folder instead of overwriting")
    os.makedirs(OUT, exist_ok=True)
    with open(fixture_path("curved_river"), encoding="utf-8") as f:
        route = json.load(f)["route_m"]
    with tempfile.TemporaryDirectory() as tmp:
        store, jobs = WorldStore(os.path.join(tmp, "worlds")), Playtests(os.path.join(tmp, "runs"))
        info = store.create("curved_check", "curved_river")
        t0 = time.time()
        job = jobs.start("curved_check", info["revision"], store.effective("curved_check"), route, "both")
        while True:
            st = jobs.status(job)
            if st["phase"] in ("completed", "failed", "cancelled"):
                break
            time.sleep(3)
        wall = round(time.time() - t0, 1)
        folder = jobs.path(job)
        for name in ("request.json", "status.json", "result.json", "result.png", "engine.log", "terminal.log"):
            if os.path.isfile(os.path.join(folder, name)):
                shutil.copy2(os.path.join(folder, name), os.path.join(OUT, name))
        jobs.active[1].wait(timeout=60)
    summary = []
    if st["phase"] == "completed":
        with open(os.path.join(OUT, "result.json"), encoding="utf-8") as f:
            res = json.load(f)
        summary = [dict(controller=r["controller"], controller_kind=r["controller_kind"], result=r["result"],
                        success=r["success"], checkpoints=f"{r['checkpoints_reached']}/{r['total_checkpoints']}",
                        simulation_s=r["simulation_s"], floor_sequence=r["floor_sequence"],
                        bridge_crossings=r["bridge_crossings"]) for r in res["results"]]
    run = dict(fixture="curved_river (hand-written schema 3 fixture, not a drawing)", job_id=job, phase=st["phase"],
               message=st.get("message"), wall_s=wall, runs=1, reset_seed=0, ppo="deterministic=True",
               bridge_checks_2d=bridge_checks(info["entities"]), results=summary,
               time=time.strftime("%Y-%m-%d %H:%M:%S"))
    with open(os.path.join(OUT, "run_info.json"), "w", encoding="utf-8") as f:
        json.dump(run, f, ensure_ascii=False, indent=2)
    print(json.dumps(run, ensure_ascii=False, indent=2))
    return 0 if st["phase"] == "completed" else 1


if __name__ == "__main__":
    sys.exit(main())
