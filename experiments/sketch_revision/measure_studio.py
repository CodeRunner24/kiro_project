"""Replay the archived five-sketch benchmark through the Studio interpretation path."""

import argparse
import hashlib
import json
from pathlib import Path
import shutil
import sys
import threading
from timeit import default_timer
from unittest.mock import patch

from tqdm import tqdm


ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "apps/studio"))
import pipeline as studio  # noqa: E402


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def progress(sess, start, stop):
    while not stop.wait(15):
        route_path = sess.path("route.json")
        try:
            route = read(route_path)
            note = f"route {route['status']}, {len(route['route_m'])} points"
        except (FileNotFoundError, ValueError):
            note = "route pending"
        tqdm.write(f"{sess.id} | {default_timer() - start:.1f}s | {note}", file=sys.stdout)


def measure(source, row, mode, archives):
    label = row["id"]
    image = source / "inputs" / f"{label}.png"
    digest = hashlib.sha256(image.read_bytes()).hexdigest()
    if digest != row["input_sha256"]:
        raise ValueError(f"{label}: input SHA-256 differs from the baseline")
    baseline = next((folder / "sessions" / label for folder in archives
                     if (folder / "sessions" / label / "drawing.png").is_file()), None)
    if baseline is None and "session" in row:
        baseline = source / "sessions" / row["session"]
    sess = studio.Session(label)
    drawing, _ = studio.load_drawing(sess, image)
    if baseline is not None and drawing.read_bytes() != (baseline / "drawing.png").read_bytes():
        raise ValueError(f"{label}: rectified drawing differs from the baseline")
    result = dict(id=label, mode=mode, session=sess.id, input_sha256=digest, scale_m=row["scale_m"])
    start = default_timer()
    stop = threading.Event()
    reporter = threading.Thread(target=progress, args=(sess, start, stop), daemon=True)
    reporter.start()
    tqdm.write(f"{label} | start | {sess.id}", file=sys.stdout)
    try:
        if mode == "cached":
            def replay_masks(_drawing, output, _route):
                if baseline is None or not any((baseline / "hybrid").glob("final_*.png")):
                    raise ValueError(f"{label}: no archived masks")
                shutil.copytree(baseline / "hybrid", output)

            with patch.object(studio, "_run_hybrid", replay_masks):
                scene = studio.interpret(sess, drawing, row["scale_m"], "hybrid")
        else:
            scene = studio.interpret(sess, drawing, row["scale_m"], "hybrid")
        result.update(scene=True, types=[e["type"] for e in scene["entities"]],
                      water_pending=scene.get("water_needs_confirmation", False),
                      time_of_day=scene.get("time_of_day", "day"),
                      crossings=read(sess.path("crossing_checks.json"))["crossings"])
    except (ValueError, OSError) as exc:
        result.update(scene=False, error=str(exc))
    finally:
        stop.set()
        reporter.join()
    route = read(sess.path("route.json"))
    result.update(route_status=route["status"], route_points=len(route["route_m"]),
                  route_wall_s=route["wall_s"], wall_s=round(default_timer() - start, 2),
                  warnings=read(sess.path("scene_diagnostics.json"))["warnings"])
    tqdm.write(f"{label} | {result['wall_s']}s | {result['route_points']} route points | scene {result['scene']} "
               f"| {result.get('types', result.get('error'))}", file=sys.stdout)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("cached", "live"))
    parser.add_argument("source", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--only", nargs="+")
    parser.add_argument("--size-m", type=float, nargs=2, metavar=("WIDTH", "HEIGHT"),
                        help="Read new PNGs from source/inputs with a declared world size")
    parser.add_argument("--mask-archive", type=Path, nargs="+", default=[],
                        help="Reuse model masks saved by earlier measured Studio runs")
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    studio.SESSIONS = args.output / "sessions"
    if args.size_m:
        if args.mode != "live" and not args.mask_archive:
            parser.error("Cached inference on new benchmark images requires --mask-archive")
        rows = [dict(id=p.stem, scale_m=args.size_m, input_sha256=hashlib.sha256(p.read_bytes()).hexdigest())
                for p in sorted((args.source / "inputs").glob("*.png"))]
    else:
        rows = read(args.source / "run_a.json")
    rows = [row for row in rows if not args.only or row["id"] in args.only]
    if not rows:
        parser.error("No benchmark cases selected")
    results = []
    for row in tqdm(rows, desc=args.mode, unit="sketch", file=sys.stdout):
        results.append(measure(args.source, row, args.mode, args.mask_archive))
        (args.output / "results.json").write_text(json.dumps(results, indent=2, ensure_ascii=False), encoding="utf-8")
    return int(not all(result["scene"] for result in results))


if __name__ == "__main__":
    raise SystemExit(main())
