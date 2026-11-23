"""R-17 playtest report v2: 10 seeded start-jitter runs per controller in real Unreal, k/N, timings, fall points.

Controllers: both_jump = ppo_jump (learned BC+PPO, frozen) + reactive_jump (hand-written reference, not RL).
Every job is a normal apps/world_mcp Playtests job (runs=10, seed=0). Inputs are copied to artifacts/inputs/.

    python -u experiments/playtest_report_v2/run.py
"""
import hashlib
import json
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "apps/world_mcp"))
from world_store import WorldStore, fixture_path  # noqa: E402
from playtest import Playtests  # noqa: E402

OUT = HERE / "artifacts"
RUNS, SEED, CONTROLLER = 10, 0, "both_jump"


def store_scene(world, revision):
    """Effective scene of an older store revision: base revision + the world's user overrides (same as WorldStore.effective)."""
    store = WorldStore()
    scene = store.base(world, revision); ov = store.overrides(world)
    for e in scene["entities"]:
        e.update(ov.get(e["id"], {}))
    return scene, dict(source=f"apps/world_mcp/worlds/{world}/rev_{revision:04d}.json + overrides.json", overrides=ov)


def fixture_scene(name):
    p = Path(fixture_path(name))
    return json.loads(p.read_text(encoding="utf-8")), dict(source=str(p.relative_to(ROOT)).replace("\\", "/"),
                                                           file_sha256=hashlib.sha256(p.read_bytes()).hexdigest())


CASES = [  # (label, world name, revision, loader)
    ("drawing_3_r1", "drawing_3", 1, lambda: fixture_scene("drawing_3")),
    ("drawing_rev_b_r2", "drawing_rev_b", 2, lambda: store_scene("drawing_rev_b", 2)),  # wide river, short bridge
    ("drawing_rev_b_r3", "drawing_rev_b", 3, lambda: store_scene("drawing_rev_b", 3)),  # bridge lengthened to 24.5 m
    ("gap_bridge_r1", "gap_bridge", 1, lambda: fixture_scene("gap_bridge")),
]


def main():
    t0 = time.time(); rows = []
    (OUT / "inputs").mkdir(parents=True, exist_ok=True)
    for label, world, rev, load in CASES:
        scene, src = load()
        (OUT / "inputs" / f"{label}.json").write_text(json.dumps(dict(scene=scene, **src), indent=1, ensure_ascii=False), encoding="utf-8")
        jobs = Playtests(str(OUT / label))
        t = time.time()
        job = jobs.start(world, rev, scene, scene["route_m"], CONTROLLER, runs=RUNS, seed=SEED)
        while (st := jobs.status(job))["phase"] not in ("completed", "failed", "cancelled"):
            time.sleep(3)
        print(label, st["phase"], st.get("message"), round(time.time() - t, 1), "s", flush=True)
        if st["phase"] != "completed":
            rows.append(dict(case=label, job=job, phase=st["phase"], message=st.get("message"))); continue
        res = st["result"]
        rows.append(dict(case=label, world=world, revision=rev, job=job, phase="completed", wall_s=res["metadata"]["wall_s"],
                         policy_sha256=res["metadata"]["policy_sha256"], jump_policy_sha256=res["metadata"]["jump_policy_sha256"],
                         summary=res["summary"],
                         runs=[{k: r[k] for k in ("controller", "run", "seed", "jitter_m", "start_m", "result", "simulation_s", "jumps",
                                                  "checkpoints_reached", "total_checkpoints", "floor_sequence", "fall_point")} for r in res["results"]]))
        for s in res["summary"]:
            print("  ", s["controller"], s["label"], "falls", s["falls"], "timeouts", s["timeouts"], "time", s["success_sim_s"], flush=True)
    (OUT / "summary.json").write_text(json.dumps(dict(runs_per_controller=RUNS, seed=SEED, controller=CONTROLLER,
                                                      total_wall_s=round(time.time() - t0, 1), cases=rows), indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
