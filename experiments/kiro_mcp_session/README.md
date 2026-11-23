# Kiro agent session with the sketch-world MCP tools (R-15, R-17)

On 19 Nov 2026 (integration step of the overnight workflow) the **Kiro workflow agent** called the `sketch-world` MCP tools through the IDE's MCP connection, after the user had reconnected the server. This is a Kiro agent session, not the scripted stdio client used in `experiments/editor_live/`. It is **not** a Level Doctor custom-agent session; that remains open.

Input: the code-drawn synthetic drawing v3 a (fixture `drawing_v3_a`, 60 m x 40 m). Not a real hand drawing.

## What the IDE exposed

The IDE's tool catalogue listed 12 `sketch-world` tools. `train_on_level` was missing, and the `run_playtest` input schema had no `runs`/`seed`, so the IDE's tool list predates commits bc274ab/a221ca0. The user has to restart the `sketch-world` server in the IDE to get all 13 tools and multi-run playtests.

## Calls and results (one run each, seed 0)

Full sequence: [`artifacts/session.jsonl`](artifacts/session.jsonl) (tool results transcribed from the agent chat). Engine files were copied unchanged from `apps/world_mcp/runs/<job>/`.

| Step | Tool | Result |
|---|---|---|
| 1 | `create_world(kiro_agent_v3, drawing_v3_a)` | revision 1, 8 entities; 2D bridge check: deck 13.98 m over a 6.0 m local river width, reaches both banks |
| 2 | `sync_to_editor` | created 0, updated 2, unchanged 6, removed 0; `verified: true` (editor labels = entity ids); 3.505 s. The open level already held the Studio validation world of the same drawing, so 6 actors stayed. |
| 3 | `capture_editor_view(perspective)` | engine viewport PNG, sha256 `72959026…0d0867` → [`artifacts/editor_perspective_r1.png`](artifacts/editor_perspective_r1.png) |
| 4 | `run_playtest(both)` on a straight route y = 31 m chosen by the agent (job `3140c002…`) | ppo 1/1 runs, seed 0, success 8.0 sim s; reactive (hand-written reference, not RL) 1/1, 7.867 s; both terrain_1 → bridge_1 → terrain_1, bridge crossed; worker 8.56 s |
| 5 | `run_playtest(both_jump)` on the drawn route `route_m` of the fixture (job `3587d111…`) | ppo_jump (learned BC+PPO, frozen) 1/1 runs, seed 0, success 10.933 sim s, 0 jumps; reactive_jump (hand-written reference, not RL) 1/1, 10.933 s, 0 jumps; both terrain_1 → bridge_1 → terrain_1, bridge entry → deck → exit crossed; worker 8.44 s |

Step 4's route was the agent's guess before it read the fixture's `route_m`; step 5 is the main result.

## Limits

- One run per controller; the IDE schema did not offer `runs`, so no 10-run k/N in this session.
- A success here is evidence about these controllers on this world and route only.
- The Level Doctor custom agent (`.kiro/agents/level-doctor.md`) was not run.

Report: [`RESULTS.html`](RESULTS.html) (Turkish, offline), built by `python experiments/kiro_mcp_session/make_report.py`.
