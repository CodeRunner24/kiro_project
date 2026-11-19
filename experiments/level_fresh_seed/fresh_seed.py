"""R-17 review follow-up: evaluate the shipped 'train on this level' policy on a fresh start seed.

The 6/10 -> 9/10 result in experiments/playtest_report_v2/artifacts/level_product.json was measured on the seed-0 starts
that motivated the training. This run uses the same level policy (job 6dffcc29..., copied read-only, sha256 checked)
and the same world revision (drawing_rev_b r2), but start seed 1, which was not looked at before. The seed-1 starts lie
in the same 0.5 m start disc that LevelEnv trains on, so this is a fresh in-distribution check, not a held-out world and
not generalization.

    python -u experiments/level_fresh_seed/fresh_seed.py
"""
import hashlib
import json
import shutil
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "apps/world_mcp"))
sys.path.insert(0, str(ROOT / "experiments/playtest_report_v2"))
import run as R  # noqa: E402  (CASES, store_scene; the same scene loader as level_product.py)
from playtest import Playtests  # noqa: E402
from world_store import scene_sha256  # noqa: E402

OUT = HERE / "artifacts"
TRAIN_JOB = "6dffcc299371488bbe125f67a1e3951b"
SRC = ROOT / "experiments/playtest_report_v2/artifacts/level_product" / TRAIN_JOB
CASE, RUNS, SEED = "drawing_rev_b_r2", 10, 1
COPY = ("policy_level.zip", "request.json", "result.json", "status.json")


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def main():
    if (OUT / "fresh_seed.json").exists():
        sys.exit("artifacts/fresh_seed.json exists; this experiment is not re-run over its own result")
    t0 = time.time()
    jobs_dir = OUT / "jobs"
    dst = jobs_dir / TRAIN_JOB
    dst.mkdir(parents=True, exist_ok=True)
    for f in COPY:  # read-only copy: the other experiment's folder is never written
        shutil.copy2(SRC / f, dst / f)
    copied = {f: dict(source_sha256=sha(SRC / f), copy_sha256=sha(dst / f)) for f in COPY}
    if any(v["source_sha256"] != v["copy_sha256"] for v in copied.values()):
        sys.exit("copy mismatch")
    label, world, rev, load = next(c for c in R.CASES if c[0] == CASE)
    scene, src = load()
    (OUT / "input_scene.json").write_text(json.dumps(dict(scene=scene, **src), indent=1, ensure_ascii=False), encoding="utf-8")
    jobs = Playtests(str(jobs_dir))
    job = jobs.start(world, rev, scene, scene["route_m"], "both_level", runs=RUNS, seed=SEED, level_job=TRAIN_JOB)
    while (st := jobs.status(job))["phase"] not in ("completed", "failed", "cancelled"):
        time.sleep(3)
    print("playtest", st["phase"], st.get("message"), round(time.time() - t0, 1), flush=True)
    out = dict(case=CASE, world=world, revision=rev, scene_sha256=scene_sha256(scene), train_job=TRAIN_JOB, copied=copied,
               playtest_job=job, phase=st["phase"], runs=RUNS, seed=SEED,
               note="fresh start seed 1, same world revision and same 0.5 m start disc as training: in-distribution, "
                    "not a held-out world, not generalization")
    if st["phase"] == "completed":
        res = st["result"]
        out.update(summary=res["summary"], playtest_wall_s=res["metadata"]["wall_s"],
                   level_policy_sha256=res["metadata"]["level_policy_sha256"],
                   starts=[{k: r[k] for k in ("controller", "run", "seed", "jitter_m", "start_m", "result", "simulation_s")}
                           for r in res["results"]])
        for s in res["summary"]:
            print("  ", s["controller"], s["label"], "falls", s["falls"], "timeouts", s["timeouts"], flush=True)
    else:
        out["message"] = st.get("message")
    out["total_wall_s"] = round(time.time() - t0, 1)
    (OUT / "fresh_seed.json").write_text(json.dumps(out, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
