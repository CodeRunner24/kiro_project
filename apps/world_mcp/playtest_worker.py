"""One MCP playtest: effective scene + route -> real Unreal run with frozen controllers.

Reuses the existing sensor environment, PPO policy (experiments/rl_sensor) and transport
(experiments/rl_path). Nothing is trained and no model file is written.
"""
import hashlib
import json
import math
import sys
import time
import timeit
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "experiments/rl_sensor"))
sys.path.insert(0, str(ROOT / "experiments/rl_path"))
from train import SensorEnv, ReactiveSensor  # noqa: E402
from pilot import UnrealTransport  # noqa: E402
import gymnasium as gym  # noqa: E402
import numpy as np  # noqa: E402
import torch  # noqa: E402
from stable_baselines3 import PPO  # noqa: E402
import matplotlib  # noqa: E402
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.patches import Rectangle, Ellipse, Polygon  # noqa: E402

sys.path.insert(0, str(HERE))
from world_store import write_json, river_x_at, river_bank_polygon, scene_sha256  # noqa: E402
from playtest_summary import aggregate, fall_point  # noqa: E402
from route_obstacles import stalled_at_obstacle  # noqa: E402

POLICY = ROOT / "experiments/rl_sensor/artifacts/policy.zip"
POLICY_JUMP = ROOT / "experiments/rl_worlds/artifacts/jump_bc/policy_bc_ppo.zip"  # R-17: BC + PPO jump policy (frozen)
KINDS = {"ppo": "learned PPO policy (frozen)",
         "reactive": "hand-written reactive sensor controller (reference, not RL)",
         "ppo_jump": "learned BC+PPO policy with jump (frozen)",
         "reactive_jump": "hand-written reactive sensor controller with jump rule (reference, not RL)",
         "ppo_jump_level": "BC+PPO jump policy fine-tuned on this world (trained and tested on the same world, not generalization)"}


class Cancelled(Exception):
    pass


def expand_controllers(name):
    """Request name -> controllers run in this order. 'both' keeps its meaning (ppo + reactive)."""
    return {"both": ["ppo", "reactive"], "both_jump": ["ppo_jump", "reactive_jump"],
            "both_level": ["ppo_jump", "ppo_jump_level"]}.get(name, [name])


class JumpFlag:
    """Same idea as experiments/rl_worlds/jump_rl.JumpProxy: adds the jump flag to 'action' commands.
    jump=None (walking controllers) sends the command unchanged."""
    def __init__(self, transport):
        self.t = transport; self.jump = None

    def request(self, cmd):
        if cmd["op"] == "action" and self.jump is not None:
            cmd = {**cmd, "jump": self.jump}
        return self.t.request(cmd)


def reactive_jump_action(rx, obs):
    """Copy of experiments/rl_worlds/bc_jump.reactive_jump (not imported: bc_jump mutates sys.argv).
    Jump when grounded and the ground ray in the move direction finds no support."""
    mv = rx.action(obs[:31]); idx = int(round(math.atan2(mv[1], mv[0]) / (math.pi / 4))) % 8
    return np.r_[mv, 1.0 if obs[6] > .5 and obs[7 + idx] < .5 else -1.0].astype(np.float32)


class InlineSceneEnv(SensorEnv):
    """SensorEnv on a caller-provided scene document; no fixture obstacle is injected."""
    def __init__(self, transport, route, waypoints, scene_json):
        super().__init__(transport, route)
        self.transport = transport  # bypass ObstacleProxy (obstacles are part of the scene)
        self.scene_json = scene_json
        self.user_waypoints = waypoints
        self.training = False

    def reset(self, seed=None, options=None):
        gym.Env.reset(self, seed=seed)
        self.route = self.base_route.copy()
        self.waypoints = self.user_waypoints.copy()
        self.index = 1; self.steps = 0; self.episode_return = 0.0
        self.deviations = []; self.trace = []
        # R-17 report v2: an optional jittered start (planned in playtest.plan_runs); default is the drawn start.
        self.start = np.array((options or {}).get("start", self.route[0]), dtype=float)
        self.spec = dict(x=0, y=0, width=0, depth=0)
        self.state = self.transport.request(dict(op="reset", scene="inline", scene_json=self.scene_json,
                                                 x=float(self.start[0]), y=float(self.start[1])))
        if not self.state["grounded"]:
            raise RuntimeError(f"Start point did not settle on ground in Unreal: {self.state['position']}")
        self.previous_distance = np.linalg.norm(self.waypoints[1] - self.start)
        self.initial_frame = self.state["frame"]
        self.trace.append(self.state)
        return self.obs(self.state), {}


def floor_sequence(trace):
    seq = []
    for s in trace:
        f = s.get("floor_source_id") if s.get("grounded") else ""
        if f and (not seq or seq[-1] != f):
            seq.append(f)
    return seq


def bridge_crossings(trace, scene):
    """R-06: entry (land) -> deck (bridge floor) -> exit (land on the opposite bank)."""
    rivers = [e for e in scene["entities"] if e["type"] == "river"]
    out = []
    decks = {e["id"] for e in scene["entities"] if e["type"] == "bridge"}  # another deck is not land (gap bridges, R-17)
    for b in (e for e in scene["entities"] if e["type"] == "bridge"):
        on = [i for i, s in enumerate(trace) if s.get("grounded") and s.get("floor_source_id") == b["id"]]
        row = dict(bridge=b["id"], stepped_on_deck=bool(on), crossed=False)
        if on and rivers:
            by = b["center_m"][1]
            r = min(rivers, key=lambda r: abs(river_x_at(r, by) - b["center_m"][0]))
            land = lambda s: s.get("grounded") and s.get("floor_source_id") not in decks | {""}
            before = next((trace[i] for i in range(on[0], -1, -1) if land(trace[i])), None)
            after = next((trace[i] for i in range(on[-1], len(trace)) if land(trace[i])), None)
            cx = river_x_at(r, by)  # local center for a curved river (R-12)
            row.update(entry_position=before["position"][:2] if before else None,
                       exit_position=after["position"][:2] if after else None,
                       crossed=bool(before and after and (before["position"][0] - cx) * (after["position"][0] - cx) < 0))
        out.append(row)
    return out


def plot(folder, scene, request, results):
    W, H = scene["world_size_m"]
    fig, ax = plt.subplots(figsize=(12, 12 * H / W + 1)); ax.set_facecolor("#dce6cb")
    colors = dict(river="#96c9dc", bridge="#ac8962", house="#936c5e")
    for e in scene["entities"]:
        if e["type"] == "terrain":
            continue
        (x, y, _), (w, h, _) = e["center_m"], e["size_m"]
        if e["type"] == "river" and river_bank_polygon(e):
            ax.add_patch(Polygon(river_bank_polygon(e), closed=True, color=colors["river"], zorder=1))
        elif e.get("outline_m"):  # schema 3 forest/lake polygon (R-13)
            ax.add_patch(Polygon(e["outline_m"], closed=True, color="#6aa84f" if e["type"] == "forest" else colors["river"], alpha=.8, zorder=2))
        elif e["type"] == "road":
            ax.plot(*np.array(e["path_m"]).T, color="#9a6b3c", lw=max(2, e["width_m"] * 6), alpha=.8, zorder=2, solid_capstyle="round")
        elif e["type"] == "forest":
            ax.add_patch(Ellipse((x, y), w, h, color="#6aa84f", alpha=.8, zorder=2))
        else:
            ax.add_patch(Rectangle((x - w / 2, y - h / 2), w, h, angle=e.get("yaw_deg", 0), rotation_point="center",
                                   color=colors.get(e["type"], "#888"), zorder=1 if e["type"] == "river" else 2))
        ax.text(x, y, e["id"], ha="center", va="center", fontsize=8, zorder=5)
    ax.plot(*np.array(request["points_m"]).T, "--", color="#ce4f48", lw=3, label="requested route", zorder=3)
    names = list(dict.fromkeys(r["controller"] for r in results))
    palette = dict(zip(names, ["#205c89", "#7a4898", "#2f7d4f", "#b0632a"]))
    many = len(results) > len(names)
    for c in names:
        g = [r for r in results if r["controller"] == c]
        k = sum(r["result"] == "success" for r in g)
        label = f"{c}: {k}/{len(g)} success" if many else f"{c}: {g[0]['result']}"
        for i, r in enumerate(g):
            p = np.array([s["position"] for s in r["trace"]])
            ax.plot(*p[:, :2].T, color=palette[c], lw=1.2 if many else 2, alpha=.45 if many else 1, label=label if i == 0 else None, zorder=4)
            if r["result"] != "fall":
                ax.scatter(*p[-1, :2], color=palette[c], s=30, marker="o", zorder=6)
    falls = [r["fall_point"]["last_support_m"] for r in results if r.get("fall_point") and r["fall_point"]["last_support_m"]]
    if falls:  # R-17 report v2: last support position before each fall
        ax.scatter(*np.array(falls).T, color="#d62020", s=110, marker="x", linewidths=3, label=f"fall point ({len(falls)})", zorder=7)
    stalls = [r["stalled_at"]["position_m"] for r in results if r.get("stalled_at")]
    if stalls:
        ax.scatter(*np.array(stalls).T, color="#ce7014", s=130, marker="X", label=f"observed obstacle ({len(stalls)})", zorder=7)
    missed = next((r["missed_checkpoint"] for r in results if r.get("missed_checkpoint")), None)
    if missed:
        ax.scatter(*missed["position_m"], color="#d62020", s=145, marker="x", linewidths=3,
                   label=f"missed {missed['id']}", zorder=8)
    runs = f", {len(results) // max(len(names), 1)} runs per controller, seed {request.get('seed', 0)}" if many else ""
    ax.set(xlim=(0, W), ylim=(H, 0), xlabel="X (m)", ylabel="Y (m)",
           title=f"{request['world']} r{request['world_revision']} — recorded Unreal movement{runs}")
    ax.set_aspect("equal"); ax.legend(loc="lower right"); fig.tight_layout()
    fig.savefig(folder / "result.png", dpi=120); plt.close(fig)


def main(folder):
    t0 = timeit.default_timer()
    created = json.loads((folder / "status.json").read_text(encoding="utf-8"))["created_at"]
    transport, results = None, []

    def status(phase, message, **extra):
        write_json(folder / "status.json", dict(phase=phase, message=message, created_at=created,
                                                elapsed_s=round(time.time() - created, 2), **extra))
        print("STATUS", phase, message, flush=True)

    def cancel():
        if (folder / "cancel").exists():
            raise Cancelled()
    try:
        req = json.loads((folder / "request.json").read_text(encoding="utf-8"))
        scene = req["scene"]
        case = req.get("map_test")
        runtime_scene, marker = scene, None
        if case is not None:
            checkpoint = case.get("checkpoint_id")
            marker = next((e for e in scene["entities"] if e["id"] == checkpoint), None)
            # Authored checkpoints are trigger-only actors. Scope them per test instead of changing
            # the saved scene or requiring unrelated triggers in the Unreal checkpoint counter.
            runtime_scene = {**scene, "entities": [e for e in scene["entities"]
                                                   if e["type"] != "checkpoint" or e["id"] == checkpoint]}
        scene_json = json.dumps(runtime_scene, separators=(",", ":"))
        policy_hash = hashlib.sha256(POLICY.read_bytes()).hexdigest()
        controllers = expand_controllers(req["controller"])
        jump_hash = hashlib.sha256(POLICY_JUMP.read_bytes()).hexdigest() if "ppo_jump" in controllers else None
        torch.set_num_threads(2)
        model = PPO.load(POLICY, device="cpu") if "ppo" in controllers else None
        jump_model = PPO.load(POLICY_JUMP, device="cpu") if "ppo_jump" in controllers else None
        level_model = None
        if "ppo_jump_level" in controllers:  # R-17 'train on this level' policy of the job in request.level_job
            if hashlib.sha256(Path(req["level_policy"]).read_bytes()).hexdigest() != req["level_policy_sha256"]:
                raise RuntimeError("Level policy file does not match its recorded sha256")
            level_model = PPO.load(req["level_policy"], device="cpu")
        jump_models = dict(ppo_jump=jump_model, ppo_jump_level=level_model)
        cancel(); status("starting", "Starting Unreal (NullRHI)", progress=0)
        transport = UnrealTransport(output_dir=folder); cancel()
        env = InlineSceneEnv(transport, np.array(req["points_m"]), np.array(req["waypoints_m"]), scene_json)
        flag = env.transport = JumpFlag(transport)
        required_markers = sum(e['type'] == 'checkpoint' for e in runtime_scene['entities'])
        plan = req.get("run_plan") or [dict(run=0, seed=0, jitter_m=[0.0, 0.0], start_m=req["points_m"][0], draws=0)]
        trials = [(c, p) for c in controllers for p in plan]
        for k, (controller, run) in enumerate(trials):
            obs, _ = env.reset(seed=0, options=dict(start=run["start_m"])); reactive = ReactiveSensor(); jumps = 0
            while True:
                cancel()
                if controller == "ppo":
                    action = model.predict(obs, deterministic=True)[0]
                elif controller == "reactive":
                    action = reactive.action(obs)
                else:  # 3-dim action: move x, move y, jump
                    a = (jump_models[controller].predict(obs, deterministic=True)[0] if controller in jump_models
                         else reactive_jump_action(reactive, obs))
                    flag.jump = 1.0 if a[2] > 0 else 0.0; jumps += int(a[2] > 0); action = a[:2]
                obs, _, done, truncated, info = env.step(action)
                if env.steps % 16 == 0 or done or truncated:
                    status("running", f"{controller} walking (run {run['run'] + 1}/{len(plan)})", controller=controller,
                           run=run["run"], trial=k + 1, trials=len(trials),
                           progress=round(env.index / (len(env.waypoints) - 1), 3), simulation_s=info["simulation_s"])
                if done or truncated:
                    break
            last = env.trace[-1]["position"]
            authored_reached = env.trace[-1].get('authored_checkpoints', 0)
            if required_markers and 'authored_checkpoints' not in env.trace[-1]:
                raise RuntimeError('The Unreal build does not report authored checkpoint triggers.')
            outcome = 'missed_checkpoint' if info['success'] and authored_reached < required_markers else info['result']
            flag.jump = None
            case_result = {}
            if marker and outcome == "missed_checkpoint":
                case_result["missed_checkpoint"] = dict(id=marker["id"], position_m=marker["center_m"][:2])
            results.append(dict(controller=controller, controller_kind=KINDS[controller],
                                run=run["run"], seed=run["seed"], jitter_m=run["jitter_m"], start_m=run["start_m"],
                                fall_point=fall_point(env.trace, scene) if info["fell"] else None,
                                stalled_at=stalled_at_obstacle(env.trace) if info["result"] == "timeout" else None,
                                result=outcome, jumps=jumps, success=outcome == 'success', fell=info["fell"],
                                authored_checkpoints=authored_reached, required_authored_checkpoints=required_markers,
                                collected_items=env.trace[-1].get('collected_items', 0),
                                checkpoints_reached=info["checkpoints"], total_checkpoints=len(env.waypoints) - 1,
                                simulation_s=round(info["simulation_s"], 3), actions=info["steps"],
                                mean_deviation_m=round(info["mean_deviation_m"], 3), final_position_m=[round(v, 3) for v in last],
                                floor_sequence=floor_sequence(env.trace), bridge_crossings=bridge_crossings(env.trace, scene),
                                trace=env.trace, **case_result))
        status("finishing", "Writing results", progress=1)
        transport.close(); transport = None
        if hashlib.sha256(POLICY.read_bytes()).hexdigest() != policy_hash or (
                jump_hash and hashlib.sha256(POLICY_JUMP.read_bytes()).hexdigest() != jump_hash):
            raise RuntimeError("Policy file changed during the test")
        meta = dict(world=req["world"], world_revision=req["world_revision"], scene_sha256=req["scene_sha256"],
                    policy_sha256=policy_hash, jump_policy_sha256=jump_hash, level_job=req.get("level_job"),
                    level_policy_sha256=req.get("level_policy_sha256"), training=False, wall_s=round(timeit.default_timer() - t0, 3),
                    startup_s=None, physics="Unreal CharacterMovement, 4 × 1/30 s frames per action, NullRHI",
                    checkpoint_radius_m=1.25, limit="300 actions / 40 simulated s",
                    note="A failed run is evidence about this controller in this scene, not proof the route is impossible.")
        meta.update(runs=len(plan), seed=req.get("seed", 0), jitter_radius_m=req.get("jitter_radius_m", 0.0),
                    yaw_jitter=req.get("yaw_jitter"), rate_wording="report rates as 'k/N runs, seed s' for this world and route only")
        if case is not None:
            meta.update(map_test=case, run_plan=plan, runtime_scene_sha256=scene_sha256(runtime_scene))
        summary = aggregate(results, meta["seed"])
        write_json(folder / "result.json", dict(metadata=meta, route=dict(points_m=req["points_m"], length_m=req["length_m"], input_m=req["route_input_m"]),
                                                summary=summary, results=results))
        plot(folder, scene, req, results)
        status("completed", "Playtest completed", progress=1,
               summary=[{k: r[k] for k in ("controller", "run", "result", "simulation_s")} for r in results],
               aggregate=[{k: s[k] for k in ("controller", "label", "falls", "timeouts")} for s in summary])
    except Cancelled:
        status("cancelled", "Cancelled", progress=0)
    except Exception as error:
        import traceback
        traceback.print_exc()
        status("failed", f"{type(error).__name__}: {error}", progress=0)
    finally:
        if transport:
            transport.close()


if __name__ == "__main__":
    main(Path(sys.argv[1]))
