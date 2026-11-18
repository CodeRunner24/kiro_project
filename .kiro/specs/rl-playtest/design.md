# Design: RL playtest character

## Architecture
```mermaid
sequenceDiagram
  participant P as Python (Gymnasium env + SB3 PPO)
  participant U as Unreal (USketchRLComponent on SketchCharacter)
  P->>U: launch UnrealEditor -game -NullRHI -SketchRLPort=N
  P->>U: reset {scene, spawn, obstacle?}
  U->>U: ASketchWorldBuilder.LoadScene (normal revision path)
  U-->>P: state JSON
  loop each action
    P->>U: action (vx, vy)
    U->>U: 4 × 1/30 s CharacterMovement frames
    U-->>P: position, velocity, grounded, supports, floor_source_id,<br/>forward_obstacle_id/distance, wall_distances_m[16], frame, sim time
  end
```

## Components
| File | Role |
|---|---|
| `unreal/.../SketchRLComponent.{h,cpp}` | Opt-in loopback socket, fixed-step stepping, state JSON, bounded obstacle requests applied as scene revisions; allowed scenes listed explicitly. |
| `experiments/rl_path/pilot.py` | Red-route extraction (HSV, single X-monotone stroke), `UnrealTransport`, `RouteEnv` (15 obs), PPO training, evaluation, HTML report. |
| `experiments/rl_obstacle/probe.py` | Frozen policy on off-route / 2 m / 4 m obstacles vs scripted and detour references. |
| `experiments/rl_sensor/train.py` | `SensorEnv` (31 obs = 15 + 16 rays / 6 m), weight transfer from 15-input policy, variable-obstacle training, locked held-out split, `ReactiveSensor` reference. |
| `apps/route_lab/worker.py` | `UserRouteEnv` runs the frozen sensor policy on a user route (see `route-lab`). |

## Observation and action
- Observation v1 (15): next two checkpoint offsets, XY velocity, grounded, 8 lookahead ground rays (2 m).
- Observation v2 (31): v1 + 16 horizontal rays, ray i at angle i·π/8, 6 m range, normalized by 6.
- Action: continuous XY move input. Jump disabled in current runs.

## Measured results (bounded claims)
| Run | Steps / time | Result |
|---|---|---|
| Pilot (seed 7) | 65,536 in 143.2 s | trained PPO 10/10 normal, 10/10 narrow, 10/10 changed route, 0/10 broken (10 real falls); random/untrained 0/10; scripted 10/10 and more accurate (0.031 vs 0.462 m) |
| Obstacle (frozen) | 90 trials | 2 m obstacle: PPO 10/10 (slides along side), scripted 0/10; 4 m: both 0/10; detour reference 10/10 |
| Sensor (seed 19) | +131,072 in 308.5 s | held-out: old 0/50, new 20/50, new blinded 10/50, reactive sensor controller 50/50 |

RL advantage over simple controllers has not been shown; the value claimed is a learned tester that runs in the real engine on user routes.

## Testing
- `experiments/rl_path/test_route.py` (5): extraction, branches, disconnected strokes, resampling.
- `experiments/rl_sensor/test_sensor.py` (4): ray geometry vs independent ray/box intersection (max diff ≈ 4.6e-6 m).
- `verify_artifacts.py`, `validation.json`: paired seeds, ordered checkpoints, bridge floor contact, frame counts, model hash unchanged.
