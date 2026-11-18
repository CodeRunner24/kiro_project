# PPO on generated drawing-style worlds (19 Nov 2026)

`worlds_rl.py`: random worlds (50-100 × 32-75 m, river 5-16 m, bridge yaw ±12°, houses, trees) with a route over the bridge, built inline in real Unreal. Held-out set written and hashed before training (`artifacts/heldout.json`, sha256 2705b5d8…): 25 solvable random worlds, 5 with a too-short bridge, 3 worlds generated from drawings.

Training: from the rl_sensor policy, +131,072 PPO steps in 312.8 s (single seed). Evaluation 15.5 s, one deterministic run per world and controller.

| Held-out | old sensor PPO | new worlds PPO | reactive reference (not RL) |
|---|---|---|---|
| 25 solvable random worlds | 25/25 | 25/25 | 25/25 |
| 5 too-short bridges | 2 success, 3 fall | 2 success, 3 fall | 2 success, 3 fall |
| 3 drawing worlds | 3/3 | 3/3 | 3/3 |

Finding: this world family is too easy to separate the controllers (ceiling effect). In 2 of 5 "too short" bridges the remaining gap was small enough to walk across, as in the 13.98 m drawing-B case. This held-out set has now been looked at; the next iteration must use a new locked set. Next step: a jump action and gap worlds, where a walking-only reference cannot succeed.

## Jump action on gap bridges (19 Nov 2026)

Unreal: optional `jump` in the RL action (same CharacterMovement jump as the player). Worlds: bridge split into two decks with a gap. Each run uses its own held-out set (30 worlds: 10 normal, 15 gaps 1.0-2.4 m, 5 wide gaps 3.6-5.0 m), written and hashed before training; one deterministic run per world and controller.

| Held-out (30 worlds, set 930000+) | walk-only sensor PPO | PPO + jump, no demos (393,216 steps) | BC only | BC + PPO (131,072 steps) | reactive (walk) | reactive_jump (hand-written) |
|---|---|---|---|---|---|---|
| 10 normal | 9/10 | 10/10 | 10/10 | 10/10 | 10/10 | 10/10 |
| 15 gaps 1.0-2.4 m | 3/15 | 5/15 | **15/15** | **15/15** | 5/15 | 15/15 |
| 5 wide gaps 3.6-5.0 m | 0/5 | 0/5 | 0/5 | 0/5 | 0/5 | 0/5 |

- PPO alone never jumped (v1: bias -1, cost .01, 262,144 steps; v2: bias 0, cost .002, 393,216 steps; 0 jumps on held-out).
- Behaviour cloning from 240 demonstrations of the hand-written `reactive_jump` (18,297 samples, 1.1 % jump actions, all on training worlds) taught the learned policy to jump at the gap edge: 15/15 gaps, 15 jumps.
- PPO fine-tuning after BC did not change the held-out result. The learned policy matches the hand-written reference; it does not beat it.
- Wide gaps are beyond the character's jump: all controllers fall. That is the case a playtest should report to the designer.
