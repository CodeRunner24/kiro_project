"""Saved playtest definitions, comparable results and checkpoint repairs for Studio."""

import json
import math
from uuid import uuid4

import cv2
import numpy as np

import pipeline as P
from playtest import TERMINAL
from playtest_summary import plan_runs

CONTROLLER = "both_jump"
RUNS, SEED = 5, 41
SOLIDS = {"house", "rock", "tower", "fence", "windmill", "watermill", "well", "tent", "stall"}


def _scene(session, revision):
    scene = P.STORE.effective(P.world_name(session))
    if scene["scene_revision"] != revision:
        raise P.ToolError("The world version changed. Open the current revision and retry.")
    return scene


def _state(session):
    path = session.path("map_tests.json")
    return json.loads(path.read_text(encoding="utf-8")) if path.is_file() else {"tests": [], "jobs": {}}


def _occupied(point, entity):
    x, y = (p - q for p, q in zip(point, entity["center_m"]))
    angle = math.radians(entity.get("yaw_deg", 0))
    local = (x * math.cos(angle) + y * math.sin(angle), y * math.cos(angle) - x * math.sin(angle))
    return all(abs(v) <= size / 2 + .42 for v, size in zip(local, entity["size_m"]))


def _start_problem(point, scene):
    problem = P.start_problem(point, scene)
    if problem:
        return problem
    for entity in scene["entities"]:
        if entity["type"] in SOLIDS and _occupied(point, entity):
            return f"inside or touching {entity['id']}"
        if entity["type"] == "lake" and P.water_at(point, {**scene, "entities": [entity]}):
            return f"in {entity['id']}"
        if entity["type"] == "forest" and any(math.dist(point, tree[:2]) < .75 for tree in entity.get("tree_points_m", [])):
            return f"touching a tree in {entity['id']}"
    return None


def definitions(session):
    return _state(session)["tests"]


def save(session, revision, name, route, checkpoint="", goal=""):
    scene = _scene(session, revision)
    state = _state(session)
    name = name.strip()
    if not 1 <= len(name) <= 64 or any(test["name"].casefold() == name.casefold() for test in state["tests"]):
        raise P.ToolError("Choose a unique test name of 1–64 characters.")
    by_id = {e["id"]: e for e in scene["entities"]}
    if checkpoint and by_id.get(checkpoint, {}).get("type") != "checkpoint":
        raise P.ToolError("Choose an existing checkpoint on this map.")
    points = P.validate_route(route, scene)["points_m"]
    anchor = by_id.get(goal)
    if goal and (not anchor or anchor["type"] != "stall"):
        raise P.ToolError("Choose an existing stall or a fixed finish on the map.")
    if problem := _start_problem(points[0], scene):
        raise P.ToolError(f"Test start is blocked: {problem}.")
    if problem := _start_problem(points[-1], scene):
        raise P.ToolError(f"Test finish is blocked: {problem}.")
    test = dict(id=uuid4().hex, name=name, route_m=points, checkpoint_id=checkpoint or None, goal_id=goal or None,
                goal_offset_m=[round(p - q, 4) for p, q in zip(points[-1], anchor["center_m"])] if anchor else None,
                controller=CONTROLLER, seed=SEED,
                run_plan=plan_runs(points[0], RUNS, SEED, lambda p: _start_problem(p, scene)))
    state["tests"].append(test)
    P.write_json(session.path("map_tests.json"), state)
    return test


def _definition(state, test_id):
    test = next((t for t in state["tests"] if t["id"] == test_id), None)
    if test is None:
        raise P.ToolError("Map test not found.")
    return test


def start(session, revision, test_id):
    scene = _scene(session, revision)
    state = _state(session)
    test = _definition(state, test_id)
    for run in test["run_plan"]:
        if problem := _start_problem(run["start_m"], scene):
            raise P.ToolError(f"{test['name']}: saved start {run['run'] + 1} is blocked ({problem}). Comparison paused.")
    route = test["route_m"]
    if test["goal_id"]:
        goal = next((e for e in scene["entities"] if e["id"] == test["goal_id"] and e["type"] == "stall"), None)
        if goal is None:
            raise P.ToolError(f"{test['name']}: the finish stall is missing from this revision.")
        finish = [round(p + q, 4) for p, q in zip(goal["center_m"], test["goal_offset_m"])]
        if problem := _start_problem(finish, scene):
            raise P.ToolError(f"{test['name']}: the finish beside the stall is blocked ({problem}).")
        route = [*route[:-1], finish]
    metadata = dict(id=test_id, name=test["name"], checkpoint_id=test["checkpoint_id"],
                    definition_sha256=P.scene_sha256(test))
    job = P.JOBS.start(P.world_name(session), revision, scene, route, test["controller"], runs=len(test["run_plan"]),
                       seed=test["seed"], map_test=metadata, fixed_plan=test["run_plan"])
    state["jobs"].setdefault(test_id, {}).setdefault(str(revision), []).append(job)
    P.write_json(session.path("map_tests.json"), state)
    return job


def _job(session, test_id, revision, job_id="", traces=False):
    expected = _state(session)["jobs"].get(test_id, {}).get(str(revision), [])
    if not expected:
        return None
    if job_id and job_id not in expected:
        raise P.ToolError("That run does not belong to this test and revision.")
    return P.JOBS.status(job_id or expected[-1], include_trace=traces)


def _comparable(a, b):
    left, right = a["metadata"], b["metadata"]
    fields = ("map_test", "policy_sha256", "jump_policy_sha256", "run_plan", "physics")
    return all(left.get(k) == right.get(k) for k in fields)


def cards(session, revision):
    state = _state(session)
    cards = []
    for test in state["tests"]:
        test_id = test["id"]
        current = _job(session, test_id, revision)
        result = (current or {}).get("result")
        row = dict(id=test_id, name=test["name"], checkpoint=test["checkpoint_id"] or "", goal=test["goal_id"] or "",
                   status=(current or {}).get("phase", "ready"), summary="", previous="", missed=False)
        if result:
            row["summary"] = _scores(result)
            row["status"] = "pass" if all(s["successes"] == s["runs"] for s in result["summary"]) else "fail"
            row["missed"] = any(r.get("missed_checkpoint") for r in result["results"])
        history = state["jobs"].get(test_id, {})
        for older in sorted((int(r) for r in history if int(r) < revision), reverse=True):
            old = _job(session, test_id, older)
            if old and old.get("result"):
                row["previous"] = (f"r{older} · {_scores(old['result'])}" if not result or _comparable(old["result"], result)
                                   else "incomparable · changed test settings")
                break
        cards.append(row)
    return cards


def _scores(result):
    return " · ".join(f"{'PPO' if s['controller'] == 'ppo_jump' else 'Reactive'} {s['successes']}/{s['runs']}"
                      for s in result["summary"])


def result_for(session, test_id, revision):
    job = _job(session, test_id, revision, traces=True)
    if job is None or job["phase"] not in TERMINAL or "result" not in job:
        raise P.ToolError("Run this test on the current revision to see its recorded trace.")
    return job


def repair(session, test_id, revision):
    scene = _scene(session, revision)
    job = result_for(session, test_id, revision)
    result = job["result"]
    if result["metadata"]["scene_sha256"] != P.scene_sha256(scene):
        raise P.ToolError("Run the test again on the current map before previewing a repair.")
    traces = [r for r in result["results"] if r.get("missed_checkpoint")]
    if not traces:
        raise P.ToolError("This test has no recorded missed checkpoint to repair.")
    missed = traces[0]["missed_checkpoint"]
    before = missed["position_m"]
    paths = [[s["position"][:2] for s in r["trace"] if s.get("grounded")] for r in traces]
    candidate = sorted({tuple(p) for path in paths for p in path if .6 <= math.dist(p, before) <= 12},
                       key=lambda p: (math.dist(p, before), p))
    for point in candidate:
        if (_start_problem(point, scene) or P.water_at(point, scene)
                or any(e["type"] in P.GAMEPLAY_SYMBOLS and e["id"] != missed["id"]
                       and math.dist(point, e["center_m"][:2]) < .6 for e in scene["entities"])):
            continue
        if not all(any(math.dist(point, p) <= .8 for p in path) for path in paths):
            continue
        after = [round(v, 3) for v in point]
        return dict(test_id=test_id, job=job["job_id"], revision=revision, checkpoint_id=missed["id"], before=before, after=after)
    raise P.ToolError("The recorded traces have no shared walkable point near this checkpoint.")


def apply_repair(session, preview):
    current = repair(session, preview["test_id"], preview["revision"])
    if preview != current:
        raise P.ToolError("The repair preview is stale. Preview the latest run again.")
    result = P.apply_ops(session, [dict(op="update", id=preview["checkpoint_id"],
                                        set={"center_m": [*preview["after"], 0.0]})],
                         expected_revision=preview["revision"], origin="level_doctor_checkpoint")
    if not result["applied"]:
        raise P.ToolError(result.get("reason") or "The checkpoint repair could not be applied.")
    return result


def trace_image(session, revision, result, run_index, preview=None, *, scene=None):
    scene = _scene(session, revision) if scene is None else scene
    drawing = cv2.imread(str(P.world_drawing(session, revision)))
    out = session.path("map-test-trace.png")
    P.overlay(drawing, {**scene, "route_m": result["route"]["input_m"]}, out)
    image = cv2.imread(str(out))
    h, w = image.shape[:2]
    sx, sy = (n / v for n, v in zip((w, h), scene["world_size_m"]))

    def px(point):
        return round(point[0] * sx), round(point[1] * sy)

    run = result["results"][run_index]
    path = np.array([px(s["position"]) for s in run["trace"]], dtype=np.int32)
    cv2.polylines(image, [path], False, (255, 255, 255), 8, cv2.LINE_AA)
    cv2.polylines(image, [path], False, (154, 85, 13), 4, cv2.LINE_AA)
    cv2.circle(image, px(result["route"]["points_m"][-1]), 8, (35, 116, 12), 3, cv2.LINE_AA)
    if missed := run.get("missed_checkpoint"):
        cv2.drawMarker(image, px(missed["position_m"]), (28, 22, 218), cv2.MARKER_TILTED_CROSS, 29, 5, cv2.LINE_AA)
    if preview:
        cv2.arrowedLine(image, px(preview["before"]), px(preview["after"]), (35, 135, 16), 3, cv2.LINE_AA, tipLength=.26)
        cv2.circle(image, px(preview["after"]), 13, (35, 135, 16), 4, cv2.LINE_AA)
    cv2.imwrite(str(out), image)
    return out
