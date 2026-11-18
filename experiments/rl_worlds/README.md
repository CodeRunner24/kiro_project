# PPO on generated drawing-style worlds (19 Nov 2026)

`worlds_rl.py`: random worlds (50-100 × 32-75 m, river 5-16 m, bridge yaw ±12°, houses, trees) with a route over the bridge, built inline in real Unreal. Held-out set written and hashed before training (`artifacts/heldout.json`, sha256 2705b5d8…): 25 solvable random worlds, 5 with a too-short bridge, 3 worlds generated from drawings.

Training: from the rl_sensor policy, +131,072 PPO steps in 312.8 s (single seed). Evaluation 15.5 s, one deterministic run per world and controller.

| Held-out | old sensor PPO | new worlds PPO | reactive reference (not RL) |
|---|---|---|---|
| 25 solvable random worlds | 25/25 | 25/25 | 25/25 |
| 5 too-short bridges | 2 success, 3 fall | 2 success, 3 fall | 2 success, 3 fall |
| 3 drawing worlds | 3/3 | 3/3 | 3/3 |

Finding: this world family is too easy to separate the controllers (ceiling effect). In 2 of 5 "too short" bridges the remaining gap was small enough to walk across, as in the 13.98 m drawing-B case. This held-out set has now been looked at; the next iteration must use a new locked set. Next step: a jump action and gap worlds, where a walking-only reference cannot succeed.
