# R-34 · Approved bridge patch via Codex MCP

Codex connected to `sketch-world` over stdio and used `inspect_world`, `run_playtest`, `get_playtest` and `apply_scene_patch` to diagnose the crossing on `doctor_2b`. After the user approved the preview, Codex changed the bridge length from 13.541 m to 21.801 m. Revision 3 kept the placed tree. Both Unreal jobs used the same route, seed 0 and 10 runs per controller.

| Controller | Before · r2 | After · r3 |
|---|---:|---:|
| `ppo_jump`, learned | 6/10 | 10/10 |
| `reactive_jump`, hand-written reference | 5/10 | 10/10 |

The four PPO falls and five reference falls occurred on the baseline. Both controllers reached the goal in all retest runs. These results apply to the recorded world and route.

- Baseline `5229a083442440d0a0938604d8b33768`. [Route plot](artifacts/codex_mcp/before_result.png) · [Engine result](artifacts/codex_mcp/before_result.json)
- Retest `3a74559a093343059720e55e7daed38a`. [Route plot](artifacts/codex_mcp/after_result.png) · [Engine result](artifacts/codex_mcp/after_result.json)
- [MCP calls and user approval](artifacts/codex_mcp/session.jsonl) · [Summary](artifacts/codex_mcp/summary.json)

The Kiro custom-agent screen recording is a separate submission deliverable. [Kiro recording steps](../../docs/LEVEL_DOCTOR_SESSION.md)
