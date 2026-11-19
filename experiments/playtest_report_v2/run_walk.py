"""Comparison for report v2: the walking-only pair 'both' (ppo + reactive), 10 runs, seed 0, on the two cases where
the jump pair had to deal with a gap (drawing_rev_b r2, gap_bridge). Writes artifacts/summary_walk.json.

    python -u experiments/playtest_report_v2/run_walk.py
"""
import json
import time

import run as R

CASES = [c for c in R.CASES if c[0] in ("drawing_rev_b_r2", "gap_bridge_r1")]


def main():
    t0 = time.time(); rows = []
    for label, world, rev, load in CASES:
        scene, _ = load()
        jobs = R.Playtests(str(R.OUT / f"{label}_walk"))
        job = jobs.start(world, rev, scene, scene["route_m"], "both", runs=R.RUNS, seed=R.SEED)
        while (st := jobs.status(job))["phase"] not in ("completed", "failed", "cancelled"):
            time.sleep(3)
        print(label, st["phase"], st.get("message"), flush=True)
        if st["phase"] != "completed":
            rows.append(dict(case=label, job=job, phase=st["phase"], message=st.get("message"))); continue
        res = st["result"]
        rows.append(dict(case=label, world=world, revision=rev, job=job, phase="completed", wall_s=res["metadata"]["wall_s"],
                         summary=res["summary"],
                         runs=[{k: r[k] for k in ("controller", "run", "start_m", "result", "simulation_s", "floor_sequence", "fall_point")}
                               for r in res["results"]]))
        for s in res["summary"]:
            print("  ", s["controller"], s["label"], "falls", s["falls"], "timeouts", s["timeouts"], "time", s["success_sim_s"], flush=True)
    (R.OUT / "summary_walk.json").write_text(json.dumps(dict(runs_per_controller=R.RUNS, seed=R.SEED, controller="both",
                                                             total_wall_s=round(time.time() - t0, 1), cases=rows), indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
