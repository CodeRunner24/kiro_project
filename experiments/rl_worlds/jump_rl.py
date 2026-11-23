"""PPO with a jump action on generated worlds where some bridges have a gap (R-05, R-06).

Action = (move x, move y, jump). Starts from the sensor policy (move weights copied, jump output zero-init).
New held-out set (seeds 910000+) is written and hashed BEFORE training. The walking-only reference cannot jump.

    python -u experiments/rl_worlds/jump_rl.py --steps 262144
"""
import argparse
import hashlib
import json
import math
import time
from pathlib import Path

import gymnasium as gym
import numpy as np
import torch
from stable_baselines3 import PPO

import worlds_rl as W

import sys
V2 = "--v2" in sys.argv
OUT = W.OUT / ("jump_v2" if V2 else "jump")
HELD = range(920000, 920030) if V2 else range(910000, 910030)   # v2: new locked set (v1 set has been looked at)
JUMP_BIAS, JUMP_COST, P_GAP = (0.0, .002, .85) if V2 else (-1.0, .01, .65)


def gap_world(rng, gap):
    scene, route, _ = W.sample(rng, True)
    ents = scene["entities"]; b = next(e for e in ents if e["id"] == "bridge_1"); r = next(e for e in ents if e["type"] == "river")
    L = max(b["size_m"][0], r["size_m"][0] + 4); b["size_m"][0] = L
    yaw = math.radians(b.get("yaw_deg", 0)); c, s = math.cos(yaw), math.sin(yaw)
    half = (L - gap) / 2; cx, cy = b["center_m"][:2]; off = gap / 2 + half / 2
    b1 = dict(b, id="bridge_1", center_m=[round(cx - c * off, 3), round(cy - s * off, 3), 0], size_m=[round(half, 3), *b["size_m"][1:]])
    b2 = dict(b, id="bridge_2", center_m=[round(cx + c * off, 3), round(cy + s * off, 3), 0], size_m=[round(half, 3), *b["size_m"][1:]])
    ents[ents.index(b)] = b1; ents.insert(ents.index(b1) + 1, b2)
    a = np.array([cx - c * (L / 2 - 1.2), cy - s * (L / 2 - 1.2)]); e = np.array([cx + c * (L / 2 - 1.2), cy + s * (L / 2 - 1.2)])
    route = np.array([route[0], a - [c * 3, s * 3], a, e, e + [c * 3, s * 3], route[-1]])
    return (scene, route, gap) if not W.validate_scene(scene) else gap_world(rng, gap)


def world(rng, kind):
    if kind == "normal": return (*W.sample(rng, True)[:2], 0.0)
    if kind == "gap": return gap_world(rng, float(rng.uniform(1.0, 2.4)))
    return gap_world(rng, float(rng.uniform(3.6, 5.0)))  # "wide": probably beyond a 4.2 m jump


class JumpProxy:
    def __init__(self, t): self.t = t; self.jump = 0.0
    def request(self, cmd):
        if cmd["op"] == "action": cmd = {**cmd, "jump": self.jump}
        return self.t.request(cmd)
    def close(self): self.t.close()


class JumpEnv(W.WorldsEnv):
    def __init__(self, transport):
        super().__init__(transport)
        self.transport = JumpProxy(transport); self.action_space = gym.spaces.Box(-1., 1., (3,), dtype=np.float32)
        self.rng = np.random.default_rng(2000); self.jumps = 0

    def reset(self, seed=None, options=None):
        if not self.fixed:
            kind = self.rng.choice(["normal", "gap"], p=[1 - P_GAP, P_GAP]); self.fixed_tmp = world(self.rng, kind)
            self.fixed = self.fixed_tmp[:2] + (True,)
            out = super().reset(seed=seed); self.fixed = None
        else:
            out = super().reset(seed=seed)
        self.jumps = 0
        return out

    def step(self, action):
        a = np.asarray(action, dtype=float)
        self.transport.jump = float(a[2] > 0); self.jumps += int(a[2] > 0)
        obs, reward, done, trunc, info = super().step(a[:2])
        reward -= JUMP_COST * float(a[2] > 0)  # jumping is not free
        info["jumps"] = self.jumps
        return obs, reward, done, trunc, info


def expand(old, env):
    m = PPO("MlpPolicy", env, seed=23, device="cpu", n_steps=2048, batch_size=256, n_epochs=6, learning_rate=2.5e-4,
            gamma=.995, gae_lambda=.95, ent_coef=.01, target_kl=.04, policy_kwargs=dict(net_arch=[64, 64]), verbose=0)
    st, src = m.policy.state_dict(), old.policy.state_dict()
    for k, v in src.items():
        if st[k].shape == v.shape: st[k] = v.clone()
        elif k == "action_net.weight": st[k].zero_(); st[k][:2] = v
        elif k == "action_net.bias": st[k].zero_(); st[k][:2] = v; st[k][2] = JUMP_BIAS   # v1: -1 (start "do not jump"); v2: 0 (neutral, explores jumps)
        elif k == "log_std": st[k][:2] = v
    m.policy.load_state_dict(st)
    probe = np.random.default_rng(5).uniform(-1, 1, (32, 31)).astype(np.float32)
    err = float(np.abs(m.predict(probe, deterministic=True)[0][:, :2] - old.predict(probe, deterministic=True)[0]).max())
    return m, err


def evaluate(env, models, worlds):
    rows = []
    for w in worlds:
        env.fixed = (w["scene"], np.array(w["route"]), True)
        for name, m in models.items():
            obs, _ = env.reset(); rx = W.ReactiveSensor()
            while True:
                if m == "reactive":
                    act = np.r_[rx.action(obs[:31]), -1.0]
                elif m == "reactive_jump":   # hand-written reference: jump when the ground ray in the move direction is lost
                    mv = rx.action(obs[:31]); idx = int(round(math.atan2(mv[1], mv[0]) / (math.pi / 4))) % 8
                    act = np.r_[mv, 1.0 if obs[6] > .5 and obs[7 + idx] < .5 else -1.0]
                else:
                    act = m.predict(obs, deterministic=True)[0]
                if m != "reactive" and act.shape[0] == 2: act = np.r_[act, -1.0]
                obs, _, done, trunc, info = env.step(act)
                if done or trunc: break
            floors = [s.get("floor_source_id") for s in env.trace if s["grounded"]]
            rows.append(dict(world=w["seed"], kind=w["kind"], gap_m=w["gap"], controller=name, result=info["result"], jumps=info["jumps"],
                             reached_bridge_2=("bridge_2" in floors) if w["gap"] else None, sim_s=round(info["simulation_s"], 2)))
        print(w["seed"], w["kind"], [(r["controller"], r["result"]) for r in rows[-len(models):]], flush=True)
    env.fixed = None
    return rows


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--steps", type=int, default=262144); ap.add_argument("--v2", action="store_true"); a = ap.parse_args()
    OUT.mkdir(parents=True, exist_ok=True); torch.set_num_threads(2)
    kinds = ["normal"] * 10 + ["gap"] * 15 + ["wide"] * 5
    worlds = []
    for s, k in zip(HELD, kinds):
        sc, rt, gap = world(np.random.default_rng(s), k); worlds.append(dict(seed=s, kind=k, gap=round(gap, 3), scene=sc, route=rt.tolist()))
    split = json.dumps(worlds, sort_keys=True); (OUT / "heldout.json").write_text(split, encoding="utf-8")
    meta = dict(heldout_sha256=hashlib.sha256(split.encode()).hexdigest(), note="locked before training; previous rl_worlds held-out set is not reused")
    transport = W.UnrealTransport(output_dir=OUT); env = JumpEnv(transport)
    old = PPO.load(W.OLD_POLICY, device="cpu"); model, err = expand(old, env); meta["initial_move_action_max_diff"] = err
    t0 = time.time(); model.learn(a.steps, callback=W.Progress(a.steps)); model.save(OUT / "policy_jump.zip")
    meta.update(train_steps=a.steps, train_wall_s=round(time.time() - t0, 1), policy_sha256=W.sha(OUT / "policy_jump.zip"), seed=23)
    t1 = time.time(); rows = evaluate(env, dict(sensor_ppo_walk_only=old, jump_ppo=model, reactive="reactive", reactive_jump="reactive_jump"), worlds)
    meta["eval_wall_s"] = round(time.time() - t1, 1); transport.close()
    summary = {}
    for r in rows:
        d = summary.setdefault(f"{r['controller']}|{r['kind']}", dict(success=0, fall=0, timeout=0, n=0)); d[r["result"]] += 1; d["n"] += 1
    (OUT / "evaluation.json").write_text(json.dumps(dict(meta=meta, summary=summary, rows=rows), indent=2), encoding="utf-8")
    print(json.dumps(dict(meta=meta, summary=summary), indent=1))


if __name__ == "__main__":
    main()
