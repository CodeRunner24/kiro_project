"""Imitation pre-training (behaviour cloning) + PPO fine-tuning for the jump action.

Why: PPO alone (jump_rl.py v1/v2) never learned to jump: the jump has to happen at the gap edge and the reward is sparse.
Demonstrations come from the hand-written reactive_jump reference on TRAINING worlds only. The RL part is documented
separately (BC only vs BC + PPO). New held-out set (seeds 930000+) locked before any of this runs.

    python -u experiments/rl_worlds/bc_jump.py
"""
import hashlib
import json
import math
import sys
import time

sys.argv.append("--v2")  # reuse v2 env settings (neutral jump bias, small jump cost, 85% gap worlds)
import numpy as np
import torch
from stable_baselines3 import PPO

import jump_rl as J
import worlds_rl as W

OUT = W.OUT / "jump_bc"
HELD = range(930000, 930030)
DEMO_EPISODES, BC_EPOCHS, FT_STEPS = 240, 60, 131072


def reactive_jump(rx, obs):
    mv = rx.action(obs[:31]); idx = int(round(math.atan2(mv[1], mv[0]) / (math.pi / 4))) % 8
    return np.r_[mv, 1.0 if obs[6] > .5 and obs[7 + idx] < .5 else -1.0].astype(np.float32)


def main():
    OUT.mkdir(parents=True, exist_ok=True); torch.set_num_threads(2)
    kinds = ["normal"] * 10 + ["gap"] * 15 + ["wide"] * 5
    worlds = []
    for s, k in zip(HELD, kinds):
        sc, rt, gap = J.world(np.random.default_rng(s), k); worlds.append(dict(seed=s, kind=k, gap=round(gap, 3), scene=sc, route=rt.tolist()))
    split = json.dumps(worlds, sort_keys=True); (OUT / "heldout.json").write_text(split, encoding="utf-8")
    meta = dict(heldout_sha256=hashlib.sha256(split.encode()).hexdigest(), demo_source="hand-written reactive_jump on training worlds (rng 3000)")
    transport = W.UnrealTransport(output_dir=OUT); env = J.JumpEnv(transport); env.rng = np.random.default_rng(3000)
    # 1) demonstrations
    t0 = time.time(); X, Y, ok = [], [], 0
    for ep in range(DEMO_EPISODES):
        obs, _ = env.reset(); rx = W.ReactiveSensor()
        while True:
            a = reactive_jump(rx, obs); X.append(obs.copy()); Y.append(a)
            obs, _, done, trunc, info = env.step(a)
            if done or trunc: break
        ok += info["result"] == "success"
    X, Y = torch.tensor(np.array(X)), torch.tensor(np.array(Y))
    meta.update(demo_episodes=DEMO_EPISODES, demo_success=ok, demo_samples=len(X), demo_jump_fraction=round(float((Y[:, 2] > 0).float().mean()), 4),
                demo_wall_s=round(time.time() - t0, 1))
    # 2) behaviour cloning on the policy mean (start from the expanded sensor policy)
    old = PPO.load(W.OLD_POLICY, device="cpu"); model, _ = J.expand(old, env)
    opt = torch.optim.Adam(model.policy.parameters(), lr=1e-3)
    w = torch.tensor([1.0, 1.0, 4.0])  # jump is rare: weight it more
    jump_w = 1.0 / max(meta["demo_jump_fraction"], 1e-3)
    t1 = time.time(); losses = []
    for epoch in range(BC_EPOCHS):
        perm = torch.randperm(len(X))
        for i in range(0, len(X), 512):
            idx = perm[i:i + 512]; mean = model.policy.get_distribution(X[idx]).distribution.mean
            err = (mean - Y[idx]) ** 2; sw = torch.where(Y[idx, 2:3] > 0, jump_w, 1.0)
            loss = (err * w * sw).mean(); opt.zero_grad(); loss.backward(); opt.step()
        losses.append(round(float(loss), 5))
    with torch.no_grad():
        model.policy.log_std[:] = -1.0  # less exploration noise for fine-tuning
    model.save(OUT / "policy_bc.zip")
    bc = PPO.load(OUT / "policy_bc.zip", device="cpu")
    meta.update(bc_epochs=BC_EPOCHS, bc_final_loss=losses[-1], bc_wall_s=round(time.time() - t1, 1))
    # 3) PPO fine-tuning from BC
    model.set_env(env); model.learning_rate = 1e-4; model.lr_schedule = lambda _: 1e-4
    t2 = time.time(); model.learn(FT_STEPS, callback=W.Progress(FT_STEPS)); model.save(OUT / "policy_bc_ppo.zip")
    meta.update(ft_steps=FT_STEPS, ft_wall_s=round(time.time() - t2, 1), bc_sha256=W.sha(OUT / "policy_bc.zip"), bc_ppo_sha256=W.sha(OUT / "policy_bc_ppo.zip"))
    ft = PPO.load(OUT / "policy_bc_ppo.zip", device="cpu")
    pure = PPO.load(W.OUT / "jump_v2/policy_jump.zip", device="cpu")
    t3 = time.time()
    rows = J.evaluate(env, dict(sensor_ppo_walk_only=old, ppo_jump_no_demos=pure, bc_only=bc, bc_plus_ppo=ft,
                                reactive="reactive", reactive_jump="reactive_jump"), worlds)
    meta["eval_wall_s"] = round(time.time() - t3, 1); transport.close()
    summary = {}
    for r in rows:
        d = summary.setdefault(f"{r['controller']}|{r['kind']}", dict(success=0, fall=0, timeout=0, n=0, jumps=0)); d[r["result"]] += 1; d["n"] += 1; d["jumps"] += r["jumps"]
    (OUT / "evaluation.json").write_text(json.dumps(dict(meta=meta, summary=summary, rows=rows), indent=2), encoding="utf-8")
    print(json.dumps(dict(meta=meta, summary=summary), indent=1))


if __name__ == "__main__":
    main()
