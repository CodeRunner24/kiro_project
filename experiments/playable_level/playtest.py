"""Drawing 3 real Unreal playtest after the R-16 look changes (same functions as the MCP tools), both controllers.

    python experiments/playable_level/playtest.py <label>
Uses world 'playable_level_d3' (fixture drawing_3) and the drawn route from experiments/drawing_3/artifacts/scene.json (read-only),
the same route the earlier playtest (experiments/drawing_3/artifacts/playtest_result.json) used.
Copies the run folder files into artifacts/playtest_<label>/ and greps engine.log for 'SketchGoal reached'.
"""
import json
import shutil
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "apps/world_mcp"))
from world_store import WorldStore  # noqa: E402
from playtest import Playtests  # noqa: E402

A = Path(__file__).resolve().parent / "artifacts"
WORLD = "playable_level_d3"


def main(label):
    out = A / f"playtest_{label}"
    if out.exists():
        sys.exit(f"{out} exists; not overwriting")
    store, jobs = WorldStore(), Playtests()
    if WORLD in store.list():
        shutil.rmtree(Path(store.folder) / WORLD)
    store.create(WORLD, "drawing_3")
    scene = store.effective(WORLD)
    route = json.loads((ROOT / "experiments/drawing_3/artifacts/scene.json").read_text(encoding="utf-8"))["route_m"]
    t0 = time.time()
    job = jobs.start(WORLD, scene["scene_revision"], scene, route, "both")
    while (st := jobs.status(job))["phase"] not in ("completed", "failed", "cancelled"):
        time.sleep(3)
    wall = round(time.time() - t0, 1)
    if jobs.active:
        jobs.active[1].wait(timeout=60)
    out.mkdir(parents=True)
    folder = Path(jobs.path(job))
    for name in ("request.json", "status.json", "result.json", "result.png", "terminal.log", "engine.log"):
        if (folder / name).is_file():
            shutil.copy2(folder / name, out / name)
    goal_lines = []
    if (out / "engine.log").is_file():
        goal_lines = [l.strip() for l in (out / "engine.log").read_text(encoding="utf-8", errors="replace").splitlines() if "SketchGoal reached" in l]
    earlier = json.loads((ROOT / "experiments/drawing_3/artifacts/playtest_result.json").read_text(encoding="utf-8"))
    summary = []
    if st["phase"] == "completed":
        res = json.loads((out / "result.json").read_text(encoding="utf-8"))
        summary = [dict(controller=r["controller"], result=r["result"], simulation_s=r["simulation_s"], floor_sequence=r["floor_sequence"],
                        bridge_crossed=[c["crossed"] for c in r["bridge_crossings"]]) for r in res["results"]]
    info = dict(job_id=job, folder=f"apps/world_mcp/runs/{job}", phase=st["phase"], message=st.get("message"), wall_s=wall, runs=1,
                ppo="deterministic=True", controllers="both (ppo = frozen RL policy; reactive = hand-written reference, not RL)",
                results=summary, sketch_goal_lines=goal_lines,
                earlier=[dict(controller=r["controller"], result=r["result"], simulation_s=r["simulation_s"], floor_sequence=r["floor_sequence"],
                              bridge_crossed=[c["crossed"] for c in r["bridge_crossings"]]) for r in earlier["results"]],
                earlier_source="experiments/drawing_3/artifacts/playtest_result.json (commit 188f9cb)")
    (out / "summary.json").write_text(json.dumps(info, indent=2), encoding="utf-8")
    print(json.dumps(info, indent=1))


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "after")
