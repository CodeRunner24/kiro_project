"""Export a recorded playtest and rerun it against the local Unreal installation."""

import argparse
import hashlib
import json
from pathlib import Path
import time

from playtest import CONTROLLERS, LEVEL_CONTROLLERS, POLICY, POLICY_JUMP, TERMINAL, Playtests
from world_store import ToolError, scene_sha256, validate_scene, write_json

FORMAT = "sketch-world-playtest-v1"
SETTINGS = ("controller", "route_m", "runs", "seed", "policies")
POLICY_FILES = {"policy_sha256": POLICY, "jump_policy_sha256": POLICY_JUMP}


def read_json(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def export_playtest(jobs, job):
    """Use the tested snapshot, including overrides, even after the live world changes."""
    status = jobs.status(job)
    if "result" not in status:
        raise ToolError("Only completed playtests can be exported")
    request = read_json(Path(jobs.path(job)) / "request.json")
    result = status["result"]
    meta = result["metadata"]
    bundle = dict(format=FORMAT, job_id=job, world=request["world"], revision=request["world_revision"],
                  scene=request["scene"], scene_sha256=request["scene_sha256"], controller=request["controller"],
                  route_m=request["route_input_m"], runs=request["runs"], seed=request["seed"],
                  policies={key: meta[key] for key in POLICY_FILES if meta.get(key)}, run_plan=request["run_plan"],
                  summary=result["summary"])
    if bundle["scene_sha256"] != meta["scene_sha256"]:
        raise ToolError("The playtest request and result refer to different scenes")
    validate_bundle(bundle)
    return bundle


def validate_bundle(bundle):
    if not isinstance(bundle, dict) or bundle.get("format") != FORMAT:
        raise ToolError(f"Expected {FORMAT}")
    scene = bundle["scene"]
    problem = validate_scene(scene)
    if problem:
        raise ToolError(f"Invalid playtest scene: {problem}")
    if scene_sha256(scene) != bundle["scene_sha256"] or scene["scene_revision"] != bundle["revision"]:
        raise ToolError("The scene does not match the exported hash and revision")
    if bundle["controller"] not in CONTROLLERS or bundle["controller"] in LEVEL_CONTROLLERS:
        raise ToolError("Replay supports frozen controllers. Level-trained policy files are local to their training job.")
    policies = bundle["policies"]
    expected = {"policy_sha256"}
    if bundle["controller"] in {"ppo_jump", "both_jump"}:
        expected.add("jump_policy_sha256")
    if not isinstance(policies, dict) or set(policies) != expected:
        raise ToolError("The exported policy fingerprints are incomplete")


def comparison(before, after):
    if any(before[key] != after[key] for key in SETTINGS):
        raise ToolError("Comparison requires the same route, controllers, run count, seed and policies")
    before_summary = {item["controller"]: item for item in before["summary"]}
    if not before_summary or set(before_summary) != {item["controller"] for item in after["summary"]}:
        raise ToolError("The recorded results must contain the same controllers")
    return [dict(controller=item["controller"], before=before_summary[item["controller"]]["successes"],
                 after=item["successes"], runs=item["runs"]) for item in after["summary"]]


def replay(jobs, bundle):
    for key, expected in bundle["policies"].items():
        policy = Path(POLICY_FILES[key])
        if not policy.is_file() or hashlib.sha256(policy.read_bytes()).hexdigest() != expected:
            raise ToolError(f"The local policy does not match the recording: {policy.name}")
    return jobs.start(bundle["world"], bundle["revision"], bundle["scene"], bundle["route_m"], bundle["controller"],
                      runs=bundle["runs"], seed=bundle["seed"])


def main():
    from tqdm import tqdm

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("bundle", type=Path, help="A JSON file downloaded using Export playtest")
    parser.add_argument("--compare", type=Path, help="An earlier exported playtest to use as the comparison baseline")
    args = parser.parse_args()
    jobs = Playtests()
    job = None
    try:
        bundle = read_json(args.bundle)
        baseline = read_json(args.compare) if args.compare else bundle
        validate_bundle(bundle)
        validate_bundle(baseline)
        comparison(baseline, bundle)
        start = time.perf_counter()
        job = replay(jobs, bundle)
        print(f"Unreal job {job} · r{bundle['revision']} · seed {bundle['seed']}", flush=True)
        with tqdm(total=100, desc="Unreal playtest", unit="%") as progress:
            while True:
                status = jobs.status(job)
                progress.n = round(100 * (status.get("progress") or 0))
                progress.set_postfix_str(status["phase"])
                if status["phase"] in TERMINAL:
                    break
                time.sleep(1)
        if status["phase"] != "completed":
            raise ToolError(f"{status['message']} (see {Path(jobs.path(job)) / 'terminal.log'})")
        result = export_playtest(jobs, job)
        changes = comparison(baseline, result)
        folder = Path(jobs.path(job))
        same_starts = baseline["run_plan"] == result["run_plan"]
        write_json(folder / "comparison.json", dict(before_job=baseline["job_id"], after_job=job,
                   seed=result["seed"], before_scene_sha256=baseline["scene_sha256"], after_scene_sha256=result["scene_sha256"],
                   same_sampled_starts=same_starts, controllers=changes))
        print(f"Sampled starts: {'matched' if same_starts else 'differed'}")
        for row in changes:
            print(f"{row['controller']}: {row['before']}/{row['runs']} -> {row['after']}/{row['runs']}")
        print(f"{time.perf_counter() - start:.1f} s · {folder / 'comparison.json'} · {folder / 'result.png'}")
    except (OSError, ValueError, KeyError, TypeError) as error:
        parser.exit(1, f"Playtest replay: {error}\n")
    except KeyboardInterrupt:
        if job:
            jobs.cancel(job)
        parser.exit(130, "Playtest replay interrupted\n")


if __name__ == "__main__":
    main()
