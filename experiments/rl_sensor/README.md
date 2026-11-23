# Horizontal wall sensors / variable-obstacle PPO

This experiment adds 16 horizontal ray distances to the existing 15-value policy observation and trains a 31-input PPO in actual Unreal CharacterMovement. No Python physics substitute, image-model call, expert demonstrations or drawing UI is used.

Measured run: 131,072 additional PPO actions in 308.534 s (424.8 actions/s), over 1,342 completed training episodes. Evaluation ran 240 trials in 120.936 s. Engine startup was 8.014 s; the main run reached reporting after 439.908 s, excluding report generation, shutdown, installation and the separate 5.95 s C++ rebuild.

| Held-out case | Old PPO | New sensor PPO | New PPO blinded | Reactive sensor controller |
| --- | --- | --- | --- | --- |
| Unseen X position | 0/10 | 10/10 | 0/10 | 10/10 |
| Unseen width | 0/10 | 0/10 | 0/10 | 10/10 |
| Unseen position + width + depth | 0/10 | 0/10 | 0/10 | 10/10 |
| Unseen upper Y offset | 0/10 | 10/10 | 10/10 | 10/10 |
| Unseen lower Y offset | 0/10 | 0/10 | 0/10 | 10/10 |
| Total held-out | 0/50 | 20/50 | 10/50 | 50/50 |

All four controllers passed the separate off-route control 10/10. The new policy improves on the original on two held-out geometries but does not outperform the simple sensor controller. The unseen-position test drops from 10/10 to 0/10 when its rays are blinded; the upper-offset case still passes blinded. These are bounded observations, not a general claim that all improvements arise from sensors. This run was not extended or retuned after inspecting the held-out results.

Each ray runs 6 m from the character centre at standing height. Ray index `i` uses world XY direction `i*pi/8`: ray 0 points +X, ray 4 points +Y. Returned distances are divided by 6 for the policy input. The earlier support rays remain unchanged. The C++ bridge validates bounded obstacle requests and applies them as normal scene revisions using the application-owned fixture/material catalog.

The original 15-input checkpoint is preserved. Its actor/critic weights are copied to the expanded network; new input columns initially contain zero. Initial deterministic actions were compared on 32 probe observations and matched exactly. PPO then starts a fresh optimizer. Initial, intermediate and final checkpoints are saved separately here.

## Training and testing

`artifacts/split.json` is written before training and its SHA-256 is recorded. Training obstacle centres are near X=29.9 or X=33.3 m, with ±0.12 m X variation. Width varies between 1.2 and 3.4 m, depth between 0.8 and 1.2 m, and Y offset relative to the route between −0.25 and +0.25 m. Fifteen percent of obstacles are placed away from the route. The original pilot's route endpoint variation also remains enabled during training.

The held-out cases use X=36.4 m, widths 4.4/4.6 m, depth 1.4 m, or Y offsets outside the training interval. The off-route case is a control, not an unseen challenge: it is also used in environment checks. The five other cases are first executed after the final checkpoint has been saved. No checkpoint is selected and no training is extended based on these results.

All controllers must complete the original ordered route checkpoints, within 1.25 m, within 300 action steps / 40 simulation seconds. Every action advances four fixed 1/30-second engine frames. Jumping is disabled.

Four controllers use paired spawn seeds 4000–4009:

- `old_ppo`: the preserved original policy, supplied only its original 15 inputs.
- `sensor_ppo`: the newly trained policy with the actual wall distances.
- `sensor_ppo_blinded`: the same new checkpoint with all wall inputs set to open space, as a diagnostic ablation.
- `reactive_sensor`: a simple hand-written avoidance controller using the same goal/ray information. It receives no obstacle coordinates or hidden map and is not a NavMesh/A* baseline.

Training uses the balanced reward plus small wall-contact and commanded-stall costs (0.03 and 0.12 per action when applicable). Extra training, reward terms and observations all change relative to the original model. A difference from the old policy therefore cannot be attributed solely to adding sensors. Blinding is an inference-time diagnostic, not a separately trained controlled ablation.

## Reproduce

Use the dependencies and Unreal setup described in `../rl_path/README.md`. From the repository root:

```powershell
./unreal/SketchWorld/Scripts/mvp.ps1 -Action Build
python -u experiments/rl_sensor/train.py --smoke
python -u experiments/rl_sensor/train.py --steps 131072 --episodes 10
python -m unittest discover -s experiments/rl_sensor -p test_sensor.py -v
python -m unittest discover -s experiments/rl_path -p test_route.py -v
./unreal/SketchWorld/Scripts/mvp.ps1 -Action Test
```

The runner refuses to overwrite a final `artifacts/policy.zip`; preserve/move an old run's artifact directory before retraining. The smoke run creates only the initial expanded checkpoint. To regenerate the report and independently validate saved observations without running the engine or training:

```powershell
python experiments/rl_sensor/train.py --report-only
```

The short sensor sanity test places a known obstacle 2.8 m ahead of the character; the actual +X ray must read 2.8 m. Validation also checks paired initial states, action/frame/time continuity, ordered checkpoint completion, actual bridge floor contacts, checkpoint/split hashes, changed sensor weights and observed training geometry. Saved horizontal scans are independently compared against analytic intersections with obstacle/house/perimeter boxes.

`RESULTS.html` is a self-contained report with learning curves, train/test distribution, actual sensor scan and recorded test paths. PNGs plot measured Unreal states; they are not Unreal viewport renders. `summary.json`, `evaluation.json`, `training_live.json`, `ppo/progress.csv` and `terminal.log` preserve the measurements. The result remains one training seed and a small family of flat worlds; no general navigation or competition-winning claim is made.
