# R-17 playtest report v2: 10 seeded runs per controller, k/N, timings, fall points

Report (Turkish, offline, plots embedded): `RESULTS.html`. Built by `report.py` from `artifacts/summary.json` and `artifacts/summary_walk.json`.

## What changed in the product

- `run_playtest(world, route_m, controller="both", runs=1, seed=0)`: `runs` 1..20. Run 0 starts exactly at the drawn route start, so `runs=1` is the old playtest. Runs 1..N-1 start at a point within 0.5 m of it drawn from `numpy default_rng(seed)` (`apps/world_mcp/playtest_summary.plan_runs`); draws on water, a house or the world edge are redrawn from the same generator. The plan (seed, jitter, start, draws) is written to `request.json` before the engine starts.
- The start yaw is not jittered: the engine reset command has no yaw field (no C++ in this FEAT), and every controller input (goal vectors, velocity, ground and wall rays) is in world axes, so facing does not enter the controllers. Recorded as `yaw_jitter` in request.json and result.json.
- `result.json` has `summary` (one aggregate per controller: runs, successes, falls, timeouts, `label` "k/N runs, seed s", median/min/max sim time of successful runs, jumps, `bridge_crossed_runs`, `fall_points` = last grounded position [x, y] m, its floor id and the water entity under the final position, e.g. `river_1`) and `results` (every run with its start and jitter). The plot draws all runs and a red X at every fall point.
- Studio (`apps/studio/pipeline.py`) runs `both_jump` with `runs=10, seed=0` and shows one card per controller (k/N, median time, fall points, bridge crossed runs, jumps).
- Steering `world-tools.md` and agent `level-doctor.md` tell the agent to report "k/N runs, seed s" and fall points and to propose a fix from them.

## Runs

```
python -u experiments/playtest_report_v2/run.py        # both_jump, 4 cases, 10 runs per controller, seed 0
python -u experiments/playtest_report_v2/run_walk.py   # both (walking only) on drawing_rev_b r2 and gap_bridge, same starts
python experiments/playtest_report_v2/report.py
```

Real Unreal 5.8 `-game -NullRHI` runs through the normal `Playtests` job code, 19 Nov 2026. `run.py`: 4 jobs, 63.3 s total wall time (worker wall time 9.5–12.6 s per job, 20 episodes each). `run_walk.py`: 2 jobs, 30.1 s. Inputs: `artifacts/inputs/*.json` (drawing_3 and gap_bridge fixtures with file sha256; drawing_rev_b r2/r3 = store revision + the world's user override `house_1.material_type=stone`).

Policies (frozen): sensor PPO `16ff9d95…faa86`, jump BC+PPO `ce444051…2c507` (full hashes in each result.json).

## Results (10 runs per controller, seed 0)

| case | controller | k/N | falls | median sim s (min–max) of successes | fall points (last support → water) |
|---|---|---|---|---|---|
| drawing_3 r1 | ppo_jump | 10/10 | 0 | 15.2 (15.067–15.2) | – |
| drawing_3 r1 | reactive_jump | 10/10 | 0 | 14.867 (14.8–14.933) | – |
| drawing_rev_b r2 | ppo_jump | 6/10 | 4 | 10.0 (10.0–10.133) | 4 × deck x ≈ 30.5 m (jump take-off) → river_1 |
| drawing_rev_b r2 | reactive_jump | 5/10 | 5 | 10.0 (10.0–10.0) | 5 × deck x ≈ 30.5–30.6 m → river_1 |
| drawing_rev_b r3 | ppo_jump | 10/10 | 0 | 10.0 (9.867–10.133) | – |
| drawing_rev_b r3 | reactive_jump | 10/10 | 0 | 9.867 (9.867–10.0) | – |
| gap_bridge r1 | ppo_jump | 10/10 | 0 | 8.667 (8.667–8.8) | – |
| gap_bridge r1 | reactive_jump | 10/10 | 0 | 8.667 (8.667–8.8) | – |
| drawing_rev_b r2 | ppo (walk) | 0/10 | 10 | – | 10 × west bank x ≈ 16.5–17.1 m → river_1 |
| drawing_rev_b r2 | reactive (walk) | 0/10 | 10 | – | 10 × west bank x ≈ 16.6–17.1 m → river_1 |
| gap_bridge r1 | ppo (walk) | 5/10 | 5 | 8.8 (8.667–8.8) | 5 × bridge_1 end x ≈ 29.0–29.3 m → river_1 |
| gap_bridge r1 | reactive (walk) | 7/10 | 3 | 8.667 (8.667–8.8) | 3 × bridge_1 end x ≈ 29.0–29.2 m → river_1 |

Reading:

- drawing_rev_b r2 (river widened to 18.72 m, bridge 13.54 m): the walking pair falls 10/10 at the west bank before the deck, which shows that the deck does not reach the west bank. The jump pair jumps both short ends (2 jumps per run) and crosses in 6/10 and 5/10 runs; its falls take off at x ≈ 30.5 m on the deck and land at x ≈ 35.1 m, just short of the east bank at x ≈ 35.5 m. After the fix (r3, bridge 24.5 m) both are 10/10.
- gap_bridge: the 1.6 m gap is crossed by the jump pair in 10/10 runs (1 jump each); walking crosses it in 5/10 (ppo) and 7/10 (reactive) runs.
- Determinism check: walking ppo run 0 on gap_bridge (route start) gives fall at 5.067 s, the same as the separate single-run job in `experiments/rl_product_jump`.

## Optional: "train on this level" (trained and tested on the same world, not generalization)

`train_level.py` fine-tuned a COPY of the frozen jump policy on drawing_rev_b r2, the case where ppo_jump had 6/10. PPO, 65,536 steps, learning rate 1e-4, PPO seed 31, training starts from a separate jitter generator (seed 1000), 154.2 s training wall time. Then the same 10-run report (seed 0 starts) ran in the same engine process for the frozen copy and the fine-tuned copy, with the product's env code:

| policy | k/N | median sim s (min–max) | falls |
|---|---|---|---|
| ppo_jump (frozen) | 6/10 runs, seed 0 | 10.0 (10.0–10.133) | runs 1, 3, 6, 7 |
| level copy, sha256 `a9767535…3717c` | 9/10 runs, seed 0 | 10.133 (10.0–10.133) | run 1 |

The frozen run reproduced the product worker exactly (same 6 successes, same sim times). The frozen file `policy_bc_ppo.zip` was unchanged (sha256 before = after = `ce444051…2c507`). Files: `artifacts/train_level/` (train_level.json, policy_level.zip, policy_start_copy.zip), `terminal_train_level.log`.

k/N improved, so it shipped as an option, labelled "trained and tested on the same world, not generalization":

- MCP tool `train_on_level(world, route_m, steps=65536, seed=31)` runs `apps/world_mcp/level_train_worker.py` as a job (same one-job-at-a-time rule as playtests). The job writes `policy_level.zip` and its sha256 into its own folder; the frozen product policy is never written.
- `run_playtest(controller="both_level" | "ppo_jump_level", level_job=<job_id>)` loads that policy only if the job was trained on exactly this scene (scene sha256); a new revision needs new training. `both_level` runs frozen `ppo_jump` and `ppo_jump_level` from the same starts.
- Studio backend: `pipeline.train_on_level(sess)` and `pipeline.start_playtest(sess, level_job=...)`. The Studio button is not added yet (UI work is in FEAT-006).

Product-path check (`level_product.py`, a second training through the shipped job code, jitter/PPO seed 31, 65,536 steps, 156.3 s training, 163.7 s job wall time; level policy `59c5e7f3…d322d`): `both_level`, 10 runs, seed 0, 9.6 s job wall time: ppo_jump 6/10, ppo_jump_level 9/10 (falls: run 1). Total 185.3 s. Files: `artifacts/level_product.json`, `artifacts/level_product/<jobs>/`.

Limit: one world, two training runs, 10 starts each. This does not show that the level copy is better on other worlds; it was not tested on them.

## Limits

- k/N is for this world, this route and these 10 starts (seed 0) only; not a general success rate and not generalization.
- Runs differ only by a start within 0.5 m. Controllers are deterministic, so this measures sensitivity to the start, not to random actions.
- For a jump that ends in water, the fall point is the take-off point (the last support), not the landing point; `final_m` in result.json holds the final position.
- The drawings are synthetic/code-drawn images interpreted earlier; gap_bridge is a code-written fixture.
- A failed run is evidence about this controller in this scene, not proof the route is impossible.
