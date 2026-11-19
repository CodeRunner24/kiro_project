"""R-17 report v2, optional item 6: 'train on this level'.

Fine-tunes a COPY of the frozen product jump policy (experiments/rl_worlds/artifacts/jump_bc/policy_bc_ppo.zip) on ONE
world where it failed some runs (drawing_rev_b r2: ppo_jump 6/10 runs, seed 0), then runs the same 10-run report
(start jitter seed 0, same plan_runs, same InlineSceneEnv/JumpFlag code as apps/world_mcp/playtest_worker.py) for the
frozen policy and the copy. Training starts use a different jitter generator (seed 1000) than the evaluation (seed 0),
but it is the same world and route: trained and tested on the same world, not generalization.
The frozen product policy file is never written (hash checked before/after).

    python -u experiments/playtest_report_v2/train_level.py --steps 65536
"""
import argparse
import hashlib
import json
import shutil
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "apps/world_mcp"))
import playtest_worker as PW  # noqa: E402  (same env, jump proxy and rule as the product worker)
from playtest import validate_route, start_problem  # noqa: E402
from playtest_summary import plan_runs, aggregate, fall_point  # noqa: E402
import gymnasium as gym  # noqa: E402
import numpy as np  # noqa: E402
import torch  # noqa: E402
from stable_baselines3 import PPO  # noqa: E402
from stable_baselines3.common.callbacks import BaseCallback  # noqa: E402

import run as R  # noqa: E402

OUT = R.OUT / "train_level"
CASE = "drawing_rev_b_r2"
TRAIN_JITTER_SEED, PPO_SEED, JUMP_COST, LR = 1000, 31, .002, 1e-4


def sha(p): return hashlib.sha256(Path(p).read_bytes()).hexdigest()


class LevelEnv(PW.InlineSceneEnv):
    """Product playtest env with the 3-dim jump action. reset() draws a new jittered start when training."""
    def __init__(self, transport, scene):
        route = validate_route(scene["route_m"], scene)
        super().__init__(transport, np.array(route["points_m"]), np.array(route["waypoints_m"]), json.dumps(scene, separators=(",", ":")))
        self.flag = self.transport = PW.JumpFlag(transport)
        self.action_space = gym.spaces.Box(-1., 1., (3,), dtype=np.float32)
        self.scene_doc, self.route_info = scene, route
        self.jitter_rng = np.random.default_rng(TRAIN_JITTER_SEED); self.next_start = None; self.jumps = 0

    def reset(self, seed=None, options=None):
        if self.next_start is None:  # training: one new seeded jittered start per episode
            p = plan_runs(self.route_info["points_m"][0], 2, int(self.jitter_rng.integers(2**31 - 1)),
                          lambda q: start_problem(q, self.scene_doc))[1]
            start = p["start_m"]
        else:
            start = self.next_start
        self.jumps = 0
        return super().reset(seed=seed, options=dict(start=start))

    def step(self, action):
        a = np.asarray(action, dtype=float)
        self.flag.jump = 1.0 if a[2] > 0 else 0.0; self.jumps += int(a[2] > 0)
        obs, reward, done, trunc, info = super().step(a[:2])
        info["jumps"] = self.jumps
        return obs, reward - JUMP_COST * float(a[2] > 0), done, trunc, info


class Log(BaseCallback):
    def __init__(self): super().__init__(); self.t0 = time.time(); self.eps = []
    def _on_step(self):
        for info in self.locals["infos"]:
            if "episode" in info: self.eps.append(info["result"])
        if self.num_timesteps % 8192 == 0:
            recent = self.eps[-50:]
            print(json.dumps(dict(step=self.num_timesteps, elapsed_s=round(time.time() - self.t0, 1), episodes=len(self.eps),
                                  recent_success=round(sum(r == "success" for r in recent) / max(len(recent), 1), 3))), flush=True)
        return True


def evaluate(env, model, name):
    """The product's 10-run report: plan_runs(route start, 10, seed 0), deterministic policy."""
    rows = []
    for run in plan_runs(env.route_info["points_m"][0], R.RUNS, R.SEED, lambda q: start_problem(q, env.scene_doc)):
        env.next_start = run["start_m"]; obs, _ = env.reset(seed=0)
        while True:
            obs, _, done, trunc, info = env.step(model.predict(obs, deterministic=True)[0])
            if done or trunc: break
        env.flag.jump = None
        rows.append(dict(controller=name, controller_kind="learned BC+PPO policy with jump" + (" (frozen)" if name == "ppo_jump" else
                         ", fine-tuned copy: trained and tested on the same world, not generalization"),
                         run=run["run"], start_m=run["start_m"], result=info["result"], simulation_s=round(info["simulation_s"], 3),
                         jumps=info["jumps"], floor_sequence=PW.floor_sequence(env.trace),
                         bridge_crossings=PW.bridge_crossings(env.trace, env.scene_doc),
                         fall_point=fall_point(env.trace, env.scene_doc) if info["fell"] else None))
        print(name, run["run"], info["result"], round(info["simulation_s"], 3), flush=True)
    env.next_start = None
    return rows


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--steps", type=int, default=65536); a = ap.parse_args()
    OUT.mkdir(parents=True, exist_ok=True); torch.set_num_threads(2)
    frozen_hash = sha(PW.POLICY_JUMP)
    copy = OUT / "policy_start_copy.zip"; shutil.copyfile(PW.POLICY_JUMP, copy)
    scene, src = next(c for c in R.CASES if c[0] == CASE)[3]()
    transport = PW.UnrealTransport(output_dir=OUT); env = LevelEnv(transport, scene)
    meta = dict(case=CASE, scene_source=src["source"], frozen_policy_sha256=frozen_hash, start_copy_sha256=sha(copy),
                train_steps=a.steps, train_jitter_seed=TRAIN_JITTER_SEED, ppo_seed=PPO_SEED, learning_rate=LR, jump_cost=JUMP_COST,
                eval_runs=R.RUNS, eval_seed=R.SEED, engine_startup_s=round(transport.startup_s, 2),
                label="trained and tested on the same world, not generalization")
    try:
        frozen = PPO.load(copy, device="cpu")
        t = time.time(); before = evaluate(env, frozen, "ppo_jump"); meta["eval_before_wall_s"] = round(time.time() - t, 1)
        model = PPO.load(copy, env=env, device="cpu", custom_objects=dict(learning_rate=LR, lr_schedule=lambda _: LR))
        model.set_random_seed(PPO_SEED)
        t = time.time(); model.learn(a.steps, callback=Log(), reset_num_timesteps=True)
        meta["train_wall_s"] = round(time.time() - t, 1)
        model.save(OUT / "policy_level.zip"); meta["level_policy_sha256"] = sha(OUT / "policy_level.zip")
        tuned = PPO.load(OUT / "policy_level.zip", device="cpu")
        t = time.time(); after = evaluate(env, tuned, "ppo_jump_level"); meta["eval_after_wall_s"] = round(time.time() - t, 1)
    finally:
        transport.close()
    meta["frozen_policy_unchanged"] = sha(PW.POLICY_JUMP) == frozen_hash
    summary = aggregate(before + after, R.SEED)
    k = {s["controller"]: s["successes"] for s in summary}
    meta["improved"] = k["ppo_jump_level"] > k["ppo_jump"]
    meta["ship"] = meta["improved"] and meta["frozen_policy_unchanged"]
    (OUT / "train_level.json").write_text(json.dumps(dict(meta=meta, summary=summary, runs=before + after), indent=1), encoding="utf-8")
    print(json.dumps(dict(meta=meta, labels=[s["label"] for s in summary]), indent=1), flush=True)


if __name__ == "__main__":
    main()
