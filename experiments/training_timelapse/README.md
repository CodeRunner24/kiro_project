# R-31 training time-lapse

Real saved training checkpoints, in training order, run on the code-written fixture `gap_bridge.json` (not a drawing). The fixture has
a 10 m river and two bridge decks with a 1.6 m gap, and the route is taken from the fixture. Nothing is trained here.

For each checkpoint the script does 10 NullRHI runs (seed 0, the playtest start plan from `plan_runs`: run 0 at the drawn start and runs 1-9 jittered
inside 0.5 m). It uses the same `InlineSceneEnv`, `JumpFlag` and `fall_point` as the MCP playtests. Then it does one rendered run 0 with a chase
camera (`experiments/rl_video` `RenderTransport`). The clips are joined into `artifacts/timelapse.mp4` (42.5 s, 2x speed), with one label per
checkpoint: `<name>, <steps>: <k>/10 crossed, seed 0`.

| Checkpoint | Trained how | Crossed (10 runs, seed 0) | Jumps |
|---|---|---|---|
| rl_sensor `sensor_initial.zip` | initial weights, walk only | 6/10 | 0 |
| rl_sensor `checkpoint_32768.zip` | PPO, walk only | 2/10 | 0 |
| rl_sensor `checkpoint_65536.zip` | PPO, walk only | 2/10 | 0 |
| rl_sensor `checkpoint_98304.zip` | PPO, walk only | 7/10 | 0 |
| rl_sensor `checkpoint_131072.zip` | PPO, walk only | 7/10 | 0 |
| rl_sensor `policy.zip` | final walk-only PPO (MCP `ppo`) | 5/10 | 0 |
| rl_worlds `jump_v2/policy_jump.zip` | PPO with a jump action, no demos (393,216 steps) | 7/10 | 0 |
| rl_worlds `jump_bc/policy_bc.zip` | behaviour cloning from 240 demos of the hand-written `reactive_jump` (reference, not RL) | 10/10 | 10 |
| rl_worlds `jump_bc/policy_bc_ppo.zip` | BC, then PPO (product tester `ppo_jump`) | 10/10 | 10 |

Measurement took 20.4 s wall time for all 90 runs in one Unreal process. The render took 162.9 s wall time for 1,293 frames, with no engine crash
(21 Nov 2026). The sha256 of every checkpoint is in `artifacts/summary.json`.

**Honest reading.** The walk-only checkpoints were trained on the rl_sensor worlds, not on gap_bridge. Here they cross 2-7 of 10 runs without
jumping, because CharacterMovement can carry a walking tester over the 1.6 m gap from some starts. Their count does not rise steadily with
training. Only the BC and BC+PPO policies jump, and both cross 10/10. The video shows real checkpoints and measured counts. It is not a clean
"falls first, then learns to jump" curve and must not be narrated as one. The rendered run 0 is a separate run; on 21 Nov 2026 its result
matched the measured run 0 for all 9 checkpoints.

Run: `python -u experiments/training_timelapse/run.py`, then `python experiments/training_timelapse/make_report.py`. Raw frames and engine logs are
git-ignored.
