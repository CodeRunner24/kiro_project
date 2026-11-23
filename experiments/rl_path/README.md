# Red route / real Unreal RL pilot

This experiment extracts a red route from a controlled raster and trains a small PPO policy against the actual Unreal CharacterMovement component. There is no replacement Python physics and no visual-model call. The original outdoor world builder and ordinary player controls remain available; the bridge activates only with `-SketchRLPort`.

Measured run: 65,536 action steps, 143.186 seconds training, 457.7 actions/second. Each action advances four fixed 1/30-second engine frames. Engine startup in that run was 7.134 seconds; the main experiment reached the report stage after 169.506 seconds. These times exclude development, installation, compilation, the earlier smoke run and a failed first logging attempt.

| Controller / task | Success | Falls |
| --- | --- | --- |
| Random / original scene | 0/10 | 0 |
| Untrained PPO / original scene | 0/10 | 0 |
| Scripted waypoint reference / original scene | 10/10 | 0 |
| Reloaded trained PPO / original scene | 10/10 | 0 |
| Same trained PPO / 1.4 m wide bridge | 10/10 | 0 |
| Same trained PPO / disconnected bridge | 0/10 | 10 |
| Same trained PPO / changed route | 10/10 | 0 |

The scripted reference followed the line more accurately: mean deviation 0.031 m versus PPO 0.462 m on the original scene. This pilot verifies the learning and engine integration; it does not establish an advantage over conventional path following. Failure is a result for this walking-only policy, not a proof of world impossibility. There is one training seed (7); evaluation seeds 1000–1009 vary the spawn within 0.4 m. Narrow/broken bridges and the changed route were excluded from training, but remain closely related fixtures from one world family.

## Run

Windows, Unreal 5.8.4 at `D:\epic\UE_5.8`, VS 2022 C++ tools and Python 3.11 were used. The engine launches hidden with NullRHI for physics-only execution. It closes when the Python runner finishes; no persistent training service or model download is created. The local connection has a 60-second idle timeout.

```powershell
python -m pip install -r experiments/rl_path/requirements.txt
./unreal/SketchWorld/Scripts/mvp.ps1 -Action Build
# On a fresh checkout, generate the project's map/materials once:
./unreal/SketchWorld/Scripts/mvp.ps1 -Action Setup

python -u experiments/rl_path/pilot.py --smoke
python -u experiments/rl_path/pilot.py --steps 65536 --episodes 10 --preset balanced
python -m unittest discover -s experiments/rl_path -p test_route.py -v
./unreal/SketchWorld/Scripts/mvp.ps1 -Action Test
python experiments/rl_path/pilot.py --report-only
python experiments/rl_path/verify_artifacts.py
node experiments/rl_path/check_report.cjs
```

`balanced`, `safe`, and `fast` are bounded reward profiles. Only balanced was trained in the measured run. Selecting a different profile starts a new training run; it does not change an existing checkpoint's behaviour. There is no reward-selection product UI yet. Re-running training overwrites the latest artifact files: copy this directory first to preserve a comparison run.

## Task contract

- The 1000 × 750 raster explicitly represents 100 × 75 m, with image X → world X and image Y → world Y. Scale is fixture metadata, not inferred.
- HSV red segmentation accepts one connected, X-monotone stroke. The caller explicitly selects left or right as the start. Disconnected strokes, branches and vertical ambiguity are rejected. General loops, arbitrary crops and real handwriting remain untested.
- The simplified route is resampled into ordered checkpoints, at most 4 m apart. A checkpoint requires a 1.25 m radius hit. Training varies the first/last route Y coordinate within ±3 m; the bridge segment is unchanged.
- Observation: the next two checkpoint offsets, XY velocity, grounded flag and eight 2 m lookahead ground-ray results (15 floats). Ray heights are specific to this flat fixture.
- Action: world-axis XY input, normalized/clipped by the C++ bridge. Maximum speed is the existing 5 m/s. No yaw or jump action in this pilot.
- Reward: distance improvement toward the active checkpoint, ordered checkpoint completion and final completion; penalties for elapsed steps, route deviation and falling. The test criterion remains ordered completion regardless of reward profile. The progress reward is signed, so reversing progress is penalized.
- Termination: finish or character centre Z below −0.5 m. A timeout occurs at 300 actions / 40 simulation seconds. Traces include actual XYZ, velocity, grounding, sensor results, actions and engine frame numbers.

## Evidence

- `RESULTS.html`: self-contained report, plots and offline replay of the first actual recorded trial from each group.
- `artifacts/route.json`, `red_route_input.png`, `red_mask.png`, `route_extraction.png`: route extraction and explicit metre mapping.
- `policy.zip`, `summary.json`: trained checkpoint, SHA-256 and measured times/configuration.
- `evaluation.json`: all 70 evaluation episodes / 9,615 observed states.
- `training_live.json`, `ppo/progress.csv`: training episodes and learning metrics.
- `terminal.log`: full main training/evaluation console output. `terminal_attempt1.log` preserves the failed first attempt (duplicate `episode` dictionary key, fixed before training).
- `artifact_validation.json`: independent frame continuity, crossing positions, grounded crossing samples, fall states, image and checkpoint checks. This checks recorded geometry/ground contact; it does not record floor actor IDs.

The HTML replay logic was exercised with a DOM stub. PNGs were visually inspected. No connected browser was available, so actual browser rendering is not claimed. The replay is recorded telemetry, not a rendered Unreal video. The engine automation suite also passed all three existing tests (one contains expected rejected-input warnings).

Sources: [SB3 custom environment contract](https://stable-baselines3.readthedocs.io/en/master/guide/custom_env.html), [PPO implementation](https://stable-baselines3.readthedocs.io/en/master/modules/ppo.html). The engine's installed `LaunchEngineLoop.cpp` and `UnrealEngine.cpp` were inspected to confirm that `-benchmark -fps=30` uses a fixed 1/30-second timestep.
