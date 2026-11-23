# R-17 review follow-up: "train on this level" on a fresh start seed

Report (Turkish, offline, plot embedded): `RESULTS.html`, built by `report.py` from `artifacts/fresh_seed.json`.

## Why

`experiments/playtest_report_v2/artifacts/level_product.json` measured the shipped "train on this level" option on drawing_rev_b r2: frozen `ppo_jump` 6/10, fine-tuned level copy 9/10 (10 runs, seed 0). Those seed-0 starts had been looked at before the training was run, and the "ship only if k/N improves" rule was decided on them. The review asked for the same level copy on a seed that was not looked at.

## What was run

`python -u experiments/level_fresh_seed/fresh_seed.py` (one run, 19 Nov 2026):

- Level policy: training job `6dffcc299371488bbe125f67a1e3951b` (65,536 steps, PPO seed 31). Its `policy_level.zip`, `request.json`, `result.json` and `status.json` were copied read-only into `artifacts/jobs/6dffcc29…/`; source and copy sha256 match (recorded in `fresh_seed.json`; policy `59c5e7f3…d322d`). The `playtest_report_v2` folder was not written.
- World: drawing_rev_b r2 effective scene (same loader as `level_product.py`), scene sha256 `f9b1014a…56c2`, the same scene the policy was trained on (`level_policy` refuses any other).
- Playtest: `Playtests.start(..., controller="both_level", runs=10, seed=1, level_job=...)`, real Unreal 5.8 CharacterMovement, `-game -NullRHI`, job `d79138ffee554aada49400e093ca4d2a`, 11.7 s job wall time, 15.1 s total.

## Result (10 runs per controller, seed 1)

| Controller | k/N | falls | success sim time median (min–max) | fall point |
|---|---|---|---|---|
| `ppo_jump` (frozen learned BC+PPO) | 9/10 | 1 | 10.0 s (10.0–10.133) | run 9, last support [30.59, 16.78] on bridge_1, into river_1 |
| `ppo_jump_level` (fine-tuned copy) | 9/10 | 1 | 10.0 s (10.0–11.333) | run 9, last support [30.51, 16.75] on bridge_1, into river_1 |

On seed 1 the level copy is not better than the frozen policy. The seed-0 gain (6/10 → 9/10) did not reproduce here.

## Limits

- Seed 1 gives 9 new starts plus the unjittered route start: run 0 of every seed is the route start itself (`jitter_m` [0, 0] in `fresh_seed.json`), so that one start had already been seen on seed 0. All starts come from the same 0.5 m disc around the same route start that `LevelEnv` trains on. It is an in-distribution check on the training world, not a held-out world and not generalization.
- One seed, 10 runs per controller. Seed 0 and seed 1 together are 20 runs from 19 distinct starts (run 0 is the same route start in both) and give frozen 15/20 and level copy 18/20 runs; this is still one world and one route.
- The frozen policy did much better on seed 1 (9/10) than on seed 0 (6/10), so 10-run k/N on this world varies strongly with the start seed.
