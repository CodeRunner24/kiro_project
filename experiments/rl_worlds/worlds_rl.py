"""PPO on procedurally generated drawing-style worlds (R-05, R-06). Real Unreal CharacterMovement, inline scenes.

Each training episode samples a new world (size, river, bridge length/yaw, houses, trees) and a route that
must cross the bridge. Held-out worlds use a different seed range and are written + hashed BEFORE training.
The previous sensor policy (experiments/rl_sensor) is the starting point and is never overwritten.

    python -u experiments/rl_worlds/worlds_rl.py --steps 131072
    python -u experiments/rl_worlds/worlds_rl.py --eval-only
"""
import argparse
import hashlib
import json
import math
import sys
import time
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
OUT = HERE / "artifacts"
sys.path.insert(0, str(ROOT / "experiments/rl_sensor"))
sys.path.insert(0, str(ROOT / "experiments/rl_path"))
sys.path.insert(0, str(ROOT / "scripts"))
from train import SensorEnv, ReactiveSensor  # noqa: E402
from pilot import UnrealTransport, resample  # noqa: E402
from kiro_checks import validate_scene  # noqa: E402
import gymnasium as gym  # noqa: E402
import torch  # noqa: E402
from stable_baselines3 import PPO  # noqa: E402
from stable_baselines3.common.callbacks import BaseCallback  # noqa: E402

OLD_POLICY = ROOT / "experiments/rl_sensor/artifacts/policy.zip"
TRAIN_SEED, HELDOUT_SEEDS = 1000, range(900000, 900030)
DRAWING_WORLDS = ["drawing_world_2", "drawing_report_2", "drawing_hybrid_2"]


def sha(p): return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def make_world(rng, solvable=True):
    W = round(float(rng.uniform(50, 100)), 2); H = round(float(rng.uniform(32, 75)), 2)
    rx = float(rng.uniform(.38, .62) * W); rw = float(rng.uniform(5, 16))
    yb = float(rng.uniform(.3, .7) * H); yaw = float(rng.uniform(-12, 12))
    length = rw + float(rng.uniform(3, 9)) if solvable else rw - float(rng.uniform(1.5, 4))
    bw = float(rng.uniform(2, 4))
    c, s = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
    ents = [dict(id="terrain_1", type="terrain", center_m=[W / 2, H / 2, 0], size_m=[W, H, 1], material_type="grass"),
            dict(id="river_1", type="river", center_m=[rx, H / 2, 0], size_m=[rw, H, .2], material_type="water"),
            dict(id="bridge_1", type="bridge", center_m=[rx, yb, 0], size_m=[length, bw, .4], yaw_deg=round(yaw, 2), material_type="wood")]
    a = np.array([rx - c * (length / 2 - 1.2), yb - s * (length / 2 - 1.2)]); b = np.array([rx + c * (length / 2 - 1.2), yb + s * (length / 2 - 1.2)])
    start = np.array([rng.uniform(3, max(4, rx - rw / 2 - 8)), np.clip(yb + rng.uniform(-10, 10), 3, H - 3)])
    end = np.array([rng.uniform(min(W - 4, rx + rw / 2 + 8), W - 3), np.clip(yb + rng.uniform(-10, 10), 3, H - 3)])
    route = [start, a - [c * 3, s * 3], a, b, b + [c * 3, s * 3], end]
    # Houses and trees as obstacles, kept off the route corridor.
    def clear(p, r):
        return all(np.min(np.linalg.norm(np.linspace(q0, q1, 20) - p, axis=1)) > r for q0, q1 in zip(route, route[1:]))
    hid = 0
    for _ in range(int(rng.integers(0, 3))):  # houses
        p = np.array([rng.uniform(4, W - 4), rng.uniform(4, H - 4)])
        if clear(p, 6) and abs(p[0] - rx) > rw / 2 + 4:
            hid += 1; ents.append(dict(id=f"house_{hid}", type="house", center_m=[*p.round(2), 0], size_m=[5, 5, 3], material_type="brick"))
    trees = [list(np.round(p, 2)) for p in (np.array([rng.uniform(3, W - 3), rng.uniform(3, H - 3)]) for _ in range(12))
             if clear(p, 3.5) and abs(p[0] - rx) > rw / 2 + 2][:6]
    if trees:
        t = np.array(trees); lo, hi = t.min(0) - 1, t.max(0) + 1
        ents.append(dict(id="forest_1", type="forest", center_m=[*((lo + hi) / 2).round(2), 0], size_m=[*np.maximum(hi - lo, 2).round(2), 6],
                         material_type="grass", tree_points_m=trees))
    scene = dict(schema_version=2, scene_revision=1, base_revision=0, units="meters", world_size_m=[round(W, 2), round(H, 2)], entities=ents)
    err = validate_scene(scene)
    return (scene, np.array(route), solvable) if not err else None


def sample(rng, solvable=True):
    while True:
        w = make_world(rng, solvable)
        if w: return w


class WorldsEnv(SensorEnv):
    def __init__(self, transport):
        super().__init__(transport, np.zeros((2, 2)))
        self.transport = transport; self.rng = np.random.default_rng(TRAIN_SEED); self.fixed = None
        self.spec = dict(x=0, y=0, width=0, depth=0); self.training = True

    def reset(self, seed=None, options=None):
        gym.Env.reset(self, seed=seed)
        scene, route, _ = self.fixed if self.fixed else sample(self.rng)
        self.scene_doc, self.base_route, self.route = scene, route, route.copy()
        self.waypoints = resample(route); self.index = 1; self.steps = 0; self.episode_return = 0.
        self.deviations = []; self.trace = []; self.start = route[0].copy()
        self.state = self.transport.request(dict(op="reset", scene="inline", scene_json=json.dumps(scene, separators=(",", ":")),
                                                 x=float(self.start[0]), y=float(self.start[1])))
        if not self.state["grounded"]:
            raise RuntimeError("start not grounded")
        self.previous_distance = np.linalg.norm(self.waypoints[1] - self.start); self.initial_frame = self.state["frame"]
        self.trace.append(self.state)
        return self.obs(self.state), {}


class Progress(BaseCallback):
    def __init__(self, total): super().__init__(); self.total = total; self.eps = []; self.t0 = time.time()
    def _on_step(self):
        for info in self.locals["infos"]:
            if "episode" in info: self.eps.append(info["result"])
        if self.num_timesteps % 8192 == 0:
            recent = self.eps[-50:]
            print(json.dumps(dict(step=self.num_timesteps, elapsed_s=round(time.time() - self.t0, 1), episodes=len(self.eps),
                                  recent_success=round(sum(r == "success" for r in recent) / max(len(recent), 1), 3))), flush=True)
        return True


def heldout():
    rows = []
    for s in HELDOUT_SEEDS:
        rng = np.random.default_rng(s); solvable = s % 6 != 5  # 5 of 30 have a too-short bridge (expected fall)
        scene, route, ok = sample(rng, solvable); rows.append(dict(seed=s, solvable=ok, scene=scene, route=route.tolist()))
    sys.path.insert(0, str(ROOT / "apps/world_mcp")); from world_store import WorldStore  # noqa: E402
    for name in DRAWING_WORLDS:
        sc = WorldStore().effective(name); req = json.loads((ROOT / "unreal/SketchWorld/Content/Scenes" / f"{'drawing_combined' if name == 'drawing_world_2' else name}.json").read_text(encoding="utf-8"))
        rows.append(dict(seed=name, solvable=True, scene=sc, route=req["route_m"]))
    return rows


def evaluate(env, models, worlds):
    res = []
    for w in worlds:
        env.fixed = (w["scene"], np.array(w["route"]), w["solvable"])
        for name, m in models.items():
            obs, _ = env.reset(); reactive = ReactiveSensor()
            while True:
                act = reactive.action(obs) if m == "reactive" else m.predict(obs, deterministic=True)[0]
                obs, _, done, trunc, info = env.step(act)
                if done or trunc: break
            crossed = any(s.get("floor_source_id") == "bridge_1" and s["grounded"] for s in env.trace)
            res.append(dict(world=w["seed"], solvable=w["solvable"], controller=name, result=info["result"], crossed_deck=crossed,
                            sim_s=round(info["simulation_s"], 2), mean_dev_m=round(info["mean_deviation_m"], 3)))
        print(w["seed"], [(r["controller"], r["result"]) for r in res[-len(models):]], flush=True)
    env.fixed = None
    return res


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--steps", type=int, default=131072); ap.add_argument("--eval-only", action="store_true")
    a = ap.parse_args(); OUT.mkdir(parents=True, exist_ok=True); torch.set_num_threads(2)
    worlds = heldout()
    split = json.dumps(dict(train_seed=TRAIN_SEED, heldout=[dict(seed=w["seed"], solvable=w["solvable"], scene=w["scene"], route=w["route"]) for w in worlds]), sort_keys=True)
    (OUT / "heldout.json").write_text(split, encoding="utf-8")
    meta = dict(heldout_sha256=hashlib.sha256(split.encode()).hexdigest(), old_policy_sha256=sha(OLD_POLICY))
    transport = UnrealTransport(output_dir=OUT); env = WorldsEnv(transport)
    old = PPO.load(OLD_POLICY, device="cpu")
    new_path = OUT / "policy_worlds.zip"
    t0 = time.time()
    if not a.eval_only:
        model = PPO.load(OLD_POLICY, env=env, device="cpu", custom_objects=dict(learning_rate=2e-4, ent_coef=.01))
        model.learn(a.steps, callback=Progress(a.steps), reset_num_timesteps=False); model.save(new_path)
        meta.update(train_steps=a.steps, train_wall_s=round(time.time() - t0, 1))
    new = PPO.load(new_path, device="cpu")
    meta.update(new_policy_sha256=sha(new_path), old_policy_unchanged=sha(OLD_POLICY) == meta["old_policy_sha256"])
    t1 = time.time()
    rows = evaluate(env, dict(old_sensor_ppo=old, worlds_ppo=new, reactive="reactive"), worlds)
    meta["eval_wall_s"] = round(time.time() - t1, 1); transport.close()
    summary = {}
    for r in rows:
        k = (r["controller"], "solvable" if r["solvable"] else "too_short_bridge", "drawing" if isinstance(r["world"], str) else "random")
        d = summary.setdefault("|".join(k), dict(success=0, fall=0, timeout=0, n=0)); d[r["result"]] += 1; d["n"] += 1
    (OUT / "evaluation.json").write_text(json.dumps(dict(meta=meta, summary=summary, rows=rows), indent=2), encoding="utf-8")
    print(json.dumps(dict(meta=meta, summary=summary), indent=1))


if __name__ == "__main__":
    main()
