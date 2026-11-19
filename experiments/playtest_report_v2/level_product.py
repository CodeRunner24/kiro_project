"""Product path of 'train on this level' (R-17): Playtests.start_training (the MCP train_on_level code) on drawing_rev_b r2,
then the 10-run report run_playtest(controller='both_level', level_job, runs=10, seed=0). Writes artifacts/level_product.json.

train_level.py measured the idea first (6/10 -> 9/10); this run checks that the shipped job code gives a working option.

    python -u experiments/playtest_report_v2/level_product.py
"""
import json
import time

import run as R

CASE = "drawing_rev_b_r2"


def wait(jobs, job):
    while (st := jobs.status(job))["phase"] not in ("completed", "failed", "cancelled"):
        time.sleep(5)
    return st


def main():
    t0 = time.time()
    label, world, rev, load = next(c for c in R.CASES if c[0] == CASE)
    scene, _ = load()
    jobs = R.Playtests(str(R.OUT / "level_product"))
    train = jobs.start_training(world, rev, scene, scene["route_m"], steps=65536, seed=31)
    st = wait(jobs, train); print("train", st["phase"], st.get("message"), round(time.time() - t0, 1), flush=True)
    out = dict(case=CASE, train_job=train, train=st.get("result", {}).get("metadata"), train_phase=st["phase"])
    if st["phase"] == "completed":
        t = time.time()
        job = jobs.start(world, rev, scene, scene["route_m"], "both_level", runs=R.RUNS, seed=R.SEED, level_job=train)
        st = wait(jobs, job); print("playtest", st["phase"], st.get("message"), round(time.time() - t, 1), flush=True)
        out.update(playtest_job=job, playtest_phase=st["phase"])
        if st["phase"] == "completed":
            out.update(summary=st["result"]["summary"], playtest_wall_s=st["result"]["metadata"]["wall_s"])
            for s in st["result"]["summary"]:
                print("  ", s["controller"], s["label"], "falls", s["falls"], flush=True)
    out["total_wall_s"] = round(time.time() - t0, 1)
    (R.OUT / "level_product.json").write_text(json.dumps(out, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
