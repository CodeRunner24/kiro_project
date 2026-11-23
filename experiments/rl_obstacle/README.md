# Frozen-policy obstacle probe

The original red route and checkpoint radius are unchanged. One solid obstacle is added using the existing `house` body/collision implementation. The original PPO checkpoint is loaded unchanged; no extra training or visual-model call occurs. Its 15-value observation remains unchanged. Forward ray results, floor actor IDs, scene identity and measured engine time are extra diagnostics only.

Three controllers each ran 10 paired starts per scene (seeds 2000–2009), for 90 trials and 13,982 observed states:

| Scene | Frozen PPO | Original waypoint controller | Geometry-aware feasibility control |
| --- | --- | --- | --- |
| Obstacle off route | 10/10 | 10/10 | 10/10 |
| Obstacle on route, 2 m across | 10/10 | 0/10 | 10/10 |
| Obstacle on route, 4 m across | 0/10 | 0/10 | 10/10 |

Both on-route obstacles are 1.2 m thick along X and 2 m high. Their centre is X=33.3, Y=35.6 m, before the bridge. The off-route control uses the same smaller obstacle at Y=44 m. The existing roof component remains above the character; plots show the body footprint. The character capsule radius remains 0.34 m.

The feasibility controller knows obstacle bounds and uses two manually specified detour subgoals; all original route checkpoints must still be completed. It is a privileged feasibility check, not an equal-information competitor or learned avoidance policy. The ordinary waypoint controller has no avoidance logic and is not NavMesh/A*.

In the small-obstacle PPO trace, actual collision stopped X motion at approximately 32.359 m while Y continued changing. The character slid along the side and passed the corner. The original policy has no direct wall observation and was trained without obstacles. This is measured robustness on this one fixture, not evidence of a general obstacle-avoidance skill. On the wider obstacle it remained stuck until the 40-second episode timeout, with a mean longest commanded-but-stationary interval of 36.76 simulation seconds. The simple controller was stuck for 36.53 seconds on both obstacles.

Measured engine startup: 7.080 s. Evaluation plus engine shutdown: 28.039 s. Main run before reporting: 36.095 s. C++ rebuild: 7.99 s separately. These are observed run durations, not isolated performance benchmarks; another Unreal automation process started during the later part of evaluation.

## Reproduce

Use the existing RL pilot dependencies and Unreal setup. From the repository root:

```powershell
./unreal/SketchWorld/Scripts/mvp.ps1 -Action Build
python -u experiments/rl_obstacle/probe.py --episodes 10
```

The runner refuses to overwrite an existing completed `artifacts/summary.json`. Copy/move the experiment's artifact directory before starting another run. Offline validation and report regeneration require no running engine:

```powershell
python experiments/rl_obstacle/probe.py --report-only
```

`RESULTS.html` embeds three PNGs: complete paths, obstacle closeups and time-series diagnostics. `artifacts/evaluation.json` contains every recorded state; `terminal.log` preserves the console output. `design.json` records fixture geometry. `summary.json` includes durations, counts and the before/after checkpoint SHA-256. `validation.json` checks paired spawns, scene identity, actual four-frame / 4÷30-second intervals, original ordered checkpoint completion, capsule/body nonpenetration and real bridge floor contact for successful trials.

All three existing Unreal automation tests and all five route tests passed after the change. PNGs were visually inspected. The HTML is self-contained; no browser-render verification or Unreal video is claimed. No engine/training process is left running.
