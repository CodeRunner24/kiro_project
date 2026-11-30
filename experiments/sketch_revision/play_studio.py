"""Play Studio benchmark scenes in Unreal with the Studio seed and controllers."""

import argparse
import json
import os
from pathlib import Path
import shutil
import sys
import time
from timeit import default_timer

from tqdm import tqdm

from measure_studio import read, studio
from playtest import Playtests, TERMINAL
from world_store import WorldStore


def play(spec, source, output, dry_confirmations):
    case, _, repair = spec.partition(":")
    sess = studio.Session(f"{case}_{repair}" if repair else case)
    for name in ("drawing.png", "scene.json"):
        shutil.copy2(source / case / name, sess.path(name))
    if case in dry_confirmations and studio._scene(sess).get("water_needs_confirmation"):
        studio.confirm_water(sess)
    info = studio.create_world(sess)
    if repair:
        options = studio.preview_crossing_repairs(sess)
        if repair not in {option["kind"] for option in options}:
            raise RuntimeError(f"{spec}: repair option is unavailable")
        applied = studio.apply_crossing_repair(sess, repair)
        if not applied["applied"]:
            raise RuntimeError(applied["reason"])
        info["revision"] = applied["new_revision"]
    job = studio.start_playtest(sess)
    folder = Path(studio.JOBS.path(job))
    tqdm.write(f"{spec} | Unreal r{info['revision']} | {job} | {folder}", file=sys.stdout)
    start, offset = default_timer(), 0
    log = folder / "terminal.log"
    while True:
        status = studio.playtest_status(job)
        if log.is_file():
            with log.open(encoding="utf-8", errors="replace") as stream:
                stream.seek(offset)
                lines = stream.read()
                if lines:
                    tqdm.write(lines.rstrip(), file=sys.stdout)
                offset = stream.tell()
        if status["phase"] in TERMINAL:
            break
        time.sleep(1)
    result = dict(job=job, phase=status["phase"], wall_s=round(default_timer() - start, 2),
                  plot=str((folder / "result.png").relative_to(output)),
                  result_path=str((folder / "result.json").relative_to(output)))
    if status["phase"] == "completed":
        result["summary"] = status["result"]["summary"]
        metrics = ", ".join(f"{s['controller']} {s['successes']}/{s['runs']}" for s in result["summary"])
    else:
        result["error"] = status["message"]
        metrics = result["error"]
    tqdm.write(f"{spec} | {result['phase']} | {result['wall_s']}s | {metrics}", file=sys.stdout)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("interpretation", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("cases", nargs="+", help="case or case:align, case:add, case:reroute")
    parser.add_argument("--confirm-dry", nargs="+", default=[], help="Cases the reviewer confirmed have no river")
    args = parser.parse_args()
    output = args.output.resolve()
    os.environ.setdefault("MPLCONFIGDIR", str(output / "matplotlib"))
    studio.SESSIONS = output / "sessions"
    studio.STORE = WorldStore(str(output / "worlds"))
    studio.JOBS = Playtests(str(output / "playtests"))
    output.mkdir(parents=True, exist_ok=True)
    index = output / "results.json"
    results = read(index) if index.is_file() else {}
    for case in tqdm(args.cases, desc="Unreal playtest", unit="scene", file=sys.stdout):
        results[case] = play(case, args.interpretation / "sessions", output, args.confirm_dry)
        index.write_text(json.dumps(results, indent=2), encoding="utf-8")
    return int(not all(results[case]["phase"] == "completed" for case in args.cases))


if __name__ == "__main__":
    raise SystemExit(main())
