"""'Train on this level' (R-17): fine-tune a COPY of the frozen jump policy on one world + route in real Unreal.

Same env as the playtest worker (InlineSceneEnv + JumpFlag, 3-dim action), new seeded start within 0.5 m per episode.
Writes policy_level.zip + result.json (steps, wall time, sha256) in the job folder. The frozen product policy is never
written (sha256 checked before/after). A level policy is trained and tested on the same world: not generalization.
Measured basis for shipping: experiments/playtest_report_v2/README.md ('train on this level').
"""
import hashlib
import json
import shutil
import sys
import time
import timeit
from pathlib import Path

import playtest_worker as PW
from playtest import start_problem
from playtest_summary import plan_runs
from world_store import write_json
import gymnasium as gym
import numpy as np
import torch
from stable_baselines3 import PPO
from stable_baselines3.common.callbacks import BaseCallback

JUMP_COST, LR = .002, 1e-4  # same as experiments/playtest_report_v2/train_level.py
LABEL = "trained and tested on the same world, not generalization"


def sha(p): return hashlib.sha256(Path(p).read_bytes()).hexdigest()


class LevelEnv(PW.InlineSceneEnv):
    def __init__(self, transport, scene, points, waypoints, seed):
        super().__init__(transport, np.array(points), np.array(waypoints), json.dumps(scene, separators=(",", ":")))
        self.flag = self.transport = PW.JumpFlag(transport)
        self.action_space = gym.spaces.Box(-1., 1., (3,), dtype=np.float32)
        self.scene_doc = scene; self.jitter_rng = np.random.default_rng(seed); self.jumps = 0

    def reset(self, seed=None, options=None):
        p = plan_runs(self.base_route[0].tolist(), 2, int(self.jitter_rng.integers(2**31 - 1)), lambda q: start_problem(q, self.scene_doc))[1]
        self.jumps = 0
        return super().reset(seed=seed, options=dict(start=p["start_m"]))

    def step(self, action):
        a = np.asarray(action, dtype=float)
        self.flag.jump = 1.0 if a[2] > 0 else 0.0; self.jumps += int(a[2] > 0)
        obs, reward, done, trunc, info = super().step(a[:2])
        return obs, reward - JUMP_COST * float(a[2] > 0), done, trunc, info


class Progress(BaseCallback):
    def __init__(self, total, status, cancelled):
        super().__init__(); self.total, self.status, self.cancelled = total, status, cancelled; self.eps = []
    def _on_step(self):
        for info in self.locals["infos"]:
            if "episode" in info: self.eps.append(info["result"])
        if self.num_timesteps % 1024 == 0:
            recent = self.eps[-50:]
            self.status("running", f"training {self.num_timesteps}/{self.total} steps", progress=round(self.num_timesteps / self.total, 3),
                        episodes=len(self.eps), recent_success=round(sum(r == "success" for r in recent) / max(len(recent), 1), 3))
        return not self.cancelled()


def main(folder):
    t0 = timeit.default_timer()
    created = json.loads((folder / "status.json").read_text(encoding="utf-8"))["created_at"]
    transport = None

    def status(phase, message, **extra):
        write_json(folder / "status.json", dict(phase=phase, message=message, created_at=created,
                                                elapsed_s=round(time.time() - created, 2), **extra))
        print("STATUS", phase, message, flush=True)

    cancelled = lambda: (folder / "cancel").exists()
    try:
        req = json.loads((folder / "request.json").read_text(encoding="utf-8"))
        frozen = sha(PW.POLICY_JUMP); copy = folder / "policy_start_copy.zip"; shutil.copyfile(PW.POLICY_JUMP, copy)
        torch.set_num_threads(2)
        status("starting", "Starting Unreal (NullRHI)", progress=0)
        transport = PW.UnrealTransport(output_dir=folder)
        env = LevelEnv(transport, req["scene"], req["points_m"], req["waypoints_m"], req["seed"])
        model = PPO.load(copy, env=env, device="cpu", custom_objects=dict(learning_rate=LR, lr_schedule=lambda _: LR))
        model.set_random_seed(req["seed"])
        t = timeit.default_timer(); model.learn(req["steps"], callback=Progress(req["steps"], status, cancelled))
        train_s = timeit.default_timer() - t
        if cancelled():
            status("cancelled", "Cancelled", progress=0); return
        model.save(folder / "policy_level.zip")
        transport.close(); transport = None
        if sha(PW.POLICY_JUMP) != frozen:
            raise RuntimeError("Frozen jump policy changed during training")
        meta = dict(kind="train_level", world=req["world"], world_revision=req["world_revision"], scene_sha256=req["scene_sha256"],
                    steps=req["steps"], seed=req["seed"], learning_rate=LR, jump_cost=JUMP_COST, train_wall_s=round(train_s, 1),
                    wall_s=round(timeit.default_timer() - t0, 1), frozen_policy_sha256=frozen, frozen_policy_unchanged=True,
                    level_policy_sha256=sha(folder / "policy_level.zip"), label=LABEL,
                    next="run_playtest(controller='both_level', level_job=<this job_id>, runs=10) compares it with the frozen ppo_jump")
        write_json(folder / "result.json", dict(metadata=meta, results=[]))
        status("completed", "Training completed", progress=1)
    except Exception as error:
        import traceback
        traceback.print_exc()
        status("failed", f"{type(error).__name__}: {error}", progress=0)
    finally:
        if transport:
            transport.close()


if __name__ == "__main__":
    main(Path(sys.argv[1]))
