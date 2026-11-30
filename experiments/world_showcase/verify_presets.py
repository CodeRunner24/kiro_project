"""Run the real Unreal playtest on each demo preset's drawn route (both jump controllers, seeded starts).

    python -u experiments/world_showcase/verify_presets.py camp river parkour [--runs 5]

Writes runtime/world-showcase/<world>/playtest.json with the job ID and per-controller successes.
"""
import argparse
import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "apps/world_mcp"), str(ROOT / "apps/sketch_to_world")]
from playtest import Playtests  # noqa: E402

PRESETS = ROOT / "runtime/frankenstein-demo/presets"
OUT = ROOT / "runtime/world-showcase"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("worlds", nargs="+")
    parser.add_argument("--runs", type=int, default=5)
    args = parser.parse_args()
    jobs = Playtests(str(OUT / "_jobs"))
    failed = False
    for key in args.worlds:
        scene = json.loads((PRESETS / key / "scene.json").read_text(encoding="utf-8"))
        started = time.perf_counter()
        job = jobs.start(f"preset_{key}", 1, scene, scene["route_m"], "both_jump", runs=args.runs, seed=0)
        print(f"{key}: job {job}", flush=True)
        last = ""
        while True:
            status = jobs.status(job)
            line = f"{key}: {status['phase']} {status.get('message', '')}"
            if line != last:
                print(line, flush=True)
                last = line
            if status["phase"] in ("completed", "failed", "cancelled"):
                break
            time.sleep(2)
        if status["phase"] != "completed":
            failed = True
            continue
        summary = [dict(controller=s["controller"], successes=s["successes"], runs=s["runs"], falls=s.get("falls"),
                        label=s.get("label")) for s in status["result"]["summary"]]
        record = dict(world=key, job=job, seed=0, scene_sha256=status["result"]["metadata"]["scene_sha256"], summary=summary,
                      wall_s=round(time.perf_counter() - started, 1))
        (OUT / key / "playtest.json").write_text(json.dumps(record, indent=2), encoding="utf-8")
        print(f"{key}: " + " · ".join(f"{s['controller']} {s['successes']}/{s['runs']}" for s in summary), flush=True)
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
