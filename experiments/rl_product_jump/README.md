# R-17: jump-capable tester in the product playtests

`apps/world_mcp` playtests now accept six controller names:

| controller | runs | kind |
|---|---|---|
| `ppo` | ppo | learned PPO policy (frozen), walks only: `experiments/rl_sensor/artifacts/policy.zip` |
| `reactive` | reactive | hand-written reactive sensor controller (reference, not RL) |
| `both` | ppo, reactive | unchanged meaning, still the MCP `run_playtest` default |
| `ppo_jump` | ppo_jump | learned BC+PPO policy with jump (frozen): `experiments/rl_worlds/artifacts/jump_bc/policy_bc_ppo.zip` |
| `reactive_jump` | reactive_jump | hand-written reactive sensor controller with a jump rule (reference, not RL) |
| `both_jump` | ppo_jump, reactive_jump | |

The jump rule is copied from `experiments/rl_worlds/bc_jump.py` (`reactive_jump`): jump when grounded and the ground ray in the move direction finds no support. `result.json` records `jumps` per controller and `jump_policy_sha256` next to `policy_sha256`.

Fixture `unreal/SketchWorld/Content/Scenes/gap_bridge.json` (schema 2, written by code, not a drawing): a 60 × 40 m world, a straight 10 m river (x 25..35), two decks `bridge_1` (x 23.0..29.2) and `bridge_2` (x 30.8..37.0) with a 1.6 m gap over the water, the `jump_rl.gap_world` layout. The route crosses both decks.

`bridge_crossings` now treats another bridge deck as "not land", so a crossing over two decks counts only from the west bank terrain to the east bank terrain.

## Run

```
python -u experiments/rl_product_jump/run.py
```

Real Unreal 5.8 `-game -NullRHI` runs through the normal `Playtests` job code (one job = one engine process). One deterministic run per controller: frozen policies, `env.reset(seed=0)`, start exactly at the drawn route start. Run on 19 Nov 2026, whole script 140.5 s wall time for 12 jobs (each job 7.0–8.4 s worker wall time). Jobs: `artifacts/<world>/<job>/` (request.json, status.json, result.json, result.png, engine.log, terminal.log); index and table: `artifacts/summary.json`; console: `terminal.log`.

Policy hashes during the run: sensor `16ff9d95…faa86`, jump `ce444051…2c507` (full values in each result.json).

## Results (1 run per controller, seed 0)

| world | controller | outcome | sim s | jumps | bridge crossed | floor sequence |
|---|---|---|---|---|---|---|
| baseline | ppo | success | 10.8 | 0 | yes | terrain_1 > bridge_1 > terrain_1 |
| baseline | reactive | success | 10.4 | 0 | yes | terrain_1 > bridge_1 > terrain_1 |
| baseline | ppo_jump | success | 10.4 | 0 | yes | terrain_1 > bridge_1 > terrain_1 |
| baseline | reactive_jump | success | 10.4 | 0 | yes | terrain_1 > bridge_1 > terrain_1 |
| gap_bridge | ppo | **fall** (6/11 checkpoints) | 5.067 | 0 | no | terrain_1 > bridge_1 |
| gap_bridge | reactive | success | 8.667 | 0 | yes | terrain_1 > bridge_1 > bridge_2 > terrain_1 |
| gap_bridge | ppo_jump | success | 8.667 | 1 | yes | terrain_1 > bridge_1 > bridge_2 > terrain_1 |
| gap_bridge | reactive_jump | success | 8.667 | 1 | yes | terrain_1 > bridge_1 > bridge_2 > terrain_1 |
| drawing_3 | ppo | success | 14.933 | 0 | yes | terrain_1 > bridge_1 > terrain_1 |
| drawing_3 | reactive | success | 14.933 | 0 | yes | terrain_1 > bridge_1 > terrain_1 |
| drawing_3 | ppo_jump | success | 15.2 | 0 | yes | terrain_1 > bridge_1 > terrain_1 |
| drawing_3 | reactive_jump | success | 14.933 | 0 | yes | terrain_1 > bridge_1 > terrain_1 |
| drawing_report_2 | ppo | success | 10.0 | 0 | yes | terrain_1 > bridge_1 > terrain_1 |
| drawing_report_2 | reactive | success | 10.0 | 0 | yes | terrain_1 > bridge_1 > terrain_1 |
| drawing_report_2 | ppo_jump | success | 10.0 | 0 | yes | terrain_1 > bridge_1 > terrain_1 |
| drawing_report_2 | reactive_jump | success | 10.0 | 0 | yes | terrain_1 > bridge_1 > terrain_1 |
| drawing_hybrid_2 | ppo | success | 10.0 | 0 | yes | terrain_1 > bridge_1 > terrain_1 |
| drawing_hybrid_2 | reactive | success | 10.0 | 0 | yes | terrain_1 > bridge_1 > terrain_1 |
| drawing_hybrid_2 | ppo_jump | success | 10.0 | 0 | yes | terrain_1 > bridge_1 > terrain_1 |
| drawing_hybrid_2 | reactive_jump | success | 10.0 | 0 | yes | terrain_1 > bridge_1 > terrain_1 |
| drawing_v3_a | ppo | success | 11.067 | 0 | yes | terrain_1 > bridge_1 > terrain_1 |
| drawing_v3_a | reactive | success | 10.933 | 0 | yes | terrain_1 > bridge_1 > terrain_1 |
| drawing_v3_a | ppo_jump | success | 10.933 | 0 | yes | terrain_1 > bridge_1 > terrain_1 |
| drawing_v3_a | reactive_jump | success | 10.933 | 0 | yes | terrain_1 > bridge_1 > terrain_1 |

## Studio default decision

Rule (fixed before the run): switch `apps/studio/pipeline.start_playtest` to `both_jump` only if the `ppo_jump` outcome is at least the `ppo` outcome (success ≥ fall/timeout) on every drawing world (drawing_3, drawing_report_2, drawing_hybrid_2, drawing_v3_a).

Measured: ppo success / ppo_jump success on all four drawing worlds. **Decision: Studio uses `both_jump`** (`STUDIO_CONTROLLER` in `pipeline.py`). MCP `run_playtest(controller="both")` is unchanged and stays the MCP default.

## Limits

- One run per controller per world. This is not a success rate and not generalization; report v2 (`experiments/playtest_report_v2/`) adds seeded multi-run statistics.
- On `gap_bridge` the walking-only `reactive` controller also crossed the 1.6 m gap without a jump (`terrain_1 > bridge_1 > bridge_2 > terrain_1`), so at full walking speed this gap does not strictly require a jump. The walking `ppo` policy fell into the gap. The jump controllers each jumped once and crossed.
- The fixture is code-written, not a drawing. The drawing fixtures are synthetic/code-drawn images interpreted earlier (see their experiments), not phone photos.
- A failed run is evidence about this controller in this scene, not proof the route is impossible.
