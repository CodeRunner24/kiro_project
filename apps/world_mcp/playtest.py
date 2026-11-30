"""Playtest jobs for the MCP server: validate a route, run worker.py in its own process.

One job at a time (Unreal + policy share the GPU/CPU). Job folders: runs/<32-hex>/
  request.json  effective scene, route, controllers, hashes
  status.json   phase/progress written by the worker
  result.json   summary (k/N per controller, fall points) + per-run outcome, floor sequence, bridge crossing, trace
  result.png    top-down plot, terminal.log, engine.log
"""
import json
import math
import os
import re
import subprocess
import sys
import threading
import time
import uuid

from world_store import ROOT, HERE, ToolError, write_json, scene_sha256, river_x_at, river_half_width
from playtest_summary import plan_runs, MAX_RUNS, JITTER_RADIUS_M, YAW_NOTE

TERMINAL = {"completed", "cancelled", "failed"}
CONTROLLERS = ("ppo", "reactive", "both", "ppo_jump", "reactive_jump", "both_jump", "ppo_jump_level", "both_level")
LEVEL_CONTROLLERS = ("ppo_jump_level", "both_level")  # need level_job: a 'train on this level' job for this exact scene
POLICY = os.path.join(ROOT, "experiments", "rl_sensor", "artifacts", "policy.zip")
POLICY_JUMP = os.path.join(ROOT, "experiments", "rl_worlds", "artifacts", "jump_bc", "policy_bc_ppo.zip")  # R-17
ENGINE_LIMIT = dict(x=(1.0, 99.0), y=(1.0, 74.0))  # reset bounds in SketchRLComponent


def simplify(points, tolerance=0.20):
    """Same order-preserving RDP and checkpoint spacing as apps/route_lab/route_contract.py."""
    def seg(p, a, b):
        dx, dy = b[0] - a[0], b[1] - a[1]
        t = max(0.0, min(1.0, ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / (dx * dx + dy * dy))) if dx or dy else 0.0
        return math.hypot(p[0] - a[0] - t * dx, p[1] - a[1] - t * dy)
    keep, stack = {0, len(points) - 1}, [(0, len(points) - 1)]
    while stack:
        first, last = stack.pop()
        if last - first < 2:
            continue
        i = max(range(first + 1, last), key=lambda k: seg(points[k], points[first], points[last]))
        if seg(points[i], points[first], points[last]) > tolerance:
            keep.add(i)
            stack += [(first, i), (i, last)]
    return [points[i] for i in sorted(keep)]


def checkpoints(points, spacing=4.0):
    out = [points[0]]
    for a, b in zip(points, points[1:]):
        n = max(1, math.ceil(math.dist(a, b) / spacing))
        out += [[a[0] + (b[0] - a[0]) * i / n, a[1] + (b[1] - a[1]) * i / n] for i in range(1, n + 1)]
    return out


def start_problem(p, scene):
    w, h = scene["world_size_m"]
    if not (ENGINE_LIMIT["x"][0] <= p[0] <= min(ENGINE_LIMIT["x"][1], w - 1) and ENGINE_LIMIT["y"][0] <= p[1] <= min(ENGINE_LIMIT["y"][1], h - 1)):
        return "start must be at least 1 m inside the world (and inside the engine's 1..99 × 1..74 m reset area)"
    def inside(e, margin):
        return all(abs(p[i] - e["center_m"][i]) <= e["size_m"][i] / 2 + margin for i in (0, 1))
    def on_water(r):  # curved river (R-12): local channel, not the bounding box
        if r.get("path_m"):
            return abs(p[0] - river_x_at(r, p[1])) <= river_half_width(r) + 0.4
        return inside(r, 0.4)
    on_bridge = any(e["type"] == "bridge" and inside(e, -0.4) for e in scene["entities"])
    if any(e["type"] == "river" and on_water(e) for e in scene["entities"]) and not on_bridge:
        return "start is on water; the walker must start on land or on a bridge"
    if any(e["type"] == "house" and inside(e, 0.4) for e in scene["entities"]):
        return "start is inside or touching a house/obstacle"
    return None


def validate_route(route_m, scene):
    if not isinstance(route_m, list) or not 2 <= len(route_m) <= 500:
        raise ToolError("route_m must be a list of 2..500 [x, y] points in meters")
    pts = []
    for p in route_m:
        if not (isinstance(p, list) and len(p) == 2 and all(isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v) for v in p)):
            raise ToolError("each route point must be [x, y] finite meters")
        if not (0 <= p[0] <= scene["world_size_m"][0] and 0 <= p[1] <= scene["world_size_m"][1]):
            raise ToolError(f"route point {p} is outside the world {scene['world_size_m']} m")
        pts.append([float(p[0]), float(p[1])])
    length = sum(math.dist(a, b) for a, b in zip(pts, pts[1:]))
    if not 2 <= length <= 300:
        raise ToolError(f"route length must be 2..300 m (got {length:.1f})")
    problem = start_problem(pts[0], scene)
    if problem:
        raise ToolError("Route start: " + problem)
    simple = simplify(pts)
    steps = checkpoints(simple)
    if len(steps) > 180:
        raise ToolError("route is too detailed; use fewer points")
    return dict(points_m=simple, waypoints_m=steps, length_m=round(length, 2))


class Playtests:
    def __init__(self, folder=None):
        self.folder = folder or os.path.join(HERE, "runs")
        os.makedirs(self.folder, exist_ok=True)
        self.lock = threading.Lock()
        self.active = None  # (job_id, Popen)

    def path(self, job_id):
        if not isinstance(job_id, str) or not re.fullmatch(r"[a-f0-9]{32}", job_id):
            raise ToolError("Invalid job_id")
        p = os.path.join(self.folder, job_id)
        if not os.path.isdir(p):
            raise ToolError(f"Playtest {job_id} not found")
        return p

    def start(self, world, revision, scene, route_m, controller, launch=True, runs=1, seed=0, level_job=None,
              *, map_test=None, fixed_plan=None):
        if controller not in CONTROLLERS:
            raise ToolError(f"controller must be one of {CONTROLLERS}")
        if isinstance(runs, bool) or not isinstance(runs, int) or not 1 <= runs <= MAX_RUNS:
            raise ToolError(f"runs must be an integer 1..{MAX_RUNS}")
        if isinstance(seed, bool) or not isinstance(seed, int) or not 0 <= seed <= 2**31 - 1:
            raise ToolError("seed must be an integer 0..2147483647")
        if controller in ("ppo", "both") and not os.path.isfile(POLICY):
            raise ToolError("Trained sensor policy not found at experiments/rl_sensor/artifacts/policy.zip")
        if controller in ("ppo_jump", "both_jump", "both_level") and not os.path.isfile(POLICY_JUMP):
            raise ToolError("Jump policy not found at experiments/rl_worlds/artifacts/jump_bc/policy_bc_ppo.zip")
        level = self.level_policy(level_job, scene) if controller in LEVEL_CONTROLLERS else None
        if level_job is not None and not level:
            raise ToolError(f"level_job is only used with controller {LEVEL_CONTROLLERS}")
        route = validate_route(route_m, scene)
        try:  # R-17 report v2: run 0 at the drawn start, runs 1.. jittered inside 0.5 m (invalid starts redrawn)
            run_plan = (fixed_plan if fixed_plan is not None else
                        plan_runs(route["points_m"][0], runs, seed, lambda p: start_problem(p, scene)))
        except ValueError as error:
            raise ToolError(f"Route start: {error}")
        options = {}
        if map_test is not None:
            checkpoint = map_test.get("checkpoint_id")
            if checkpoint and not any(e["type"] == "checkpoint" and e["id"] == checkpoint for e in scene["entities"]):
                raise ToolError(f"Required checkpoint {checkpoint} is missing from this revision.")
            options["map_test"] = map_test
        return self._launch("playtest_worker.py", launch, dict(
            world=world, world_revision=revision, scene=scene, scene_sha256=scene_sha256(scene),
            controller=controller, route_input_m=route_m, runs=runs, seed=seed, jitter_radius_m=JITTER_RADIUS_M,
            yaw_jitter=YAW_NOTE, run_plan=run_plan, **(level or {}), **route, **options))

    def level_policy(self, level_job, scene):
        """A completed 'train on this level' job for exactly this scene (same sha256), else ToolError."""
        if level_job is None:
            raise ToolError("controller ppo_jump_level/both_level needs level_job (a completed train_on_level job_id)")
        folder = self.path(level_job)
        try:
            with open(os.path.join(folder, "result.json"), encoding="utf-8") as f:
                meta = json.load(f)["metadata"]
        except (OSError, ValueError, KeyError):
            raise ToolError(f"Job {level_job} has no finished training result")
        policy = os.path.join(folder, "policy_level.zip")
        if meta.get("kind") != "train_level" or not os.path.isfile(policy):
            raise ToolError(f"Job {level_job} is not a completed train_on_level job")
        if meta["scene_sha256"] != scene_sha256(scene):
            raise ToolError(f"The level policy of job {level_job} was trained on a different world revision "
                            f"(r{meta.get('world_revision')}); train again on this revision")
        return dict(level_job=level_job, level_policy=policy, level_policy_sha256=meta["level_policy_sha256"])

    def start_training(self, world, revision, scene, route_m, steps=65536, seed=31, launch=True):
        """'Train on this level' (R-17): fine-tune a copy of the frozen jump policy on this world + route (~2.5 s per 1,024 steps)."""
        if isinstance(steps, bool) or not isinstance(steps, int) or not 8192 <= steps <= 131072 or steps % 1024:
            raise ToolError("steps must be a multiple of 1024 in 8192..131072")
        if isinstance(seed, bool) or not isinstance(seed, int) or not 0 <= seed <= 2**31 - 1:
            raise ToolError("seed must be an integer 0..2147483647")
        if not os.path.isfile(POLICY_JUMP):
            raise ToolError("Jump policy not found at experiments/rl_worlds/artifacts/jump_bc/policy_bc_ppo.zip")
        route = validate_route(route_m, scene)
        return self._launch("level_train_worker.py", launch, dict(
            kind="train_level", world=world, world_revision=revision, scene=scene, scene_sha256=scene_sha256(scene),
            route_input_m=route_m, steps=steps, seed=seed, label="trained and tested on the same world, not generalization", **route))

    def _launch(self, script, launch, request):
        with self.lock:
            if self.active and self.active[1].poll() is None:
                # The worker writes "completed" just before it exits; give a finished job a moment to close.
                try:
                    with open(os.path.join(self.folder, self.active[0], "status.json"), encoding="utf-8") as f:
                        if json.load(f).get("phase") in TERMINAL:
                            self.active[1].wait(timeout=20)
                except (OSError, ValueError, subprocess.TimeoutExpired):
                    pass
            if self.active and self.active[1].poll() is None:
                raise ToolError(f"Playtest {self.active[0]} is still running; wait or cancel it")
            job = uuid.uuid4().hex
            folder = os.path.join(self.folder, job)
            os.makedirs(folder)
            write_json(os.path.join(folder, "request.json"), request)
            write_json(os.path.join(folder, "status.json"), dict(phase="queued", message="queued", created_at=time.time(), progress=0))
            if not launch:
                return job
            log = open(os.path.join(folder, "terminal.log"), "w", encoding="utf-8")
            try:
                proc = subprocess.Popen([sys.executable, "-u", os.path.join(HERE, script), folder], cwd=ROOT,
                                        stdout=log, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL,
                                        env=dict(os.environ, PYTHONIOENCODING="utf-8", PYTHONUTF8="1"),
                                        creationflags=subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0)
            finally:
                log.close()
            self.active = (job, proc)
            return job

    def status(self, job_id, include_trace=False):
        folder = self.path(job_id)
        with open(os.path.join(folder, "status.json"), encoding="utf-8") as f:
            data = json.load(f)
        if self.active and self.active[0] == job_id and self.active[1].poll() is not None and data["phase"] not in TERMINAL:
            data.update(phase="failed", message="Worker stopped unexpectedly; see terminal.log")
            write_json(os.path.join(folder, "status.json"), data)
        data["job_id"] = job_id
        if data["phase"] not in TERMINAL:
            data["elapsed_s"] = round(time.time() - data["created_at"], 2)
        result = os.path.join(folder, "result.json")
        if data["phase"] == "completed" and os.path.isfile(result):
            with open(result, encoding="utf-8") as f:
                res = json.load(f)
            if not include_trace:
                for r in res["results"]:
                    r.pop("trace", None)
            data["result"] = res
            data["files"] = {k: os.path.join(folder, v) for k, v in
                             dict(result="result.json", plot="result.png", terminal="terminal.log", engine="engine.log").items()}
        return data

    def cancel(self, job_id):
        folder = self.path(job_id)
        data = self.status(job_id)
        if data["phase"] not in TERMINAL:
            open(os.path.join(folder, "cancel"), "w").close()
        return dict(job_id=job_id, phase=data["phase"], message="Cancel requested; the engine closes at the next step.")
