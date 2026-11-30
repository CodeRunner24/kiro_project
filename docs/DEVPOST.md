# Sketch World

**Draw a level on paper. Sketch World builds it in Unreal Engine, sends a trained character to walk it, and shows you where the level breaks. Kiro's Level Doctor then previews a fix and retests it after you approve.**

For indie level designers and game-jam teams who think in sketches. Try it: [sketch-world-frankenstein.pages.dev](https://sketch-world-frankenstein.pages.dev/) · Film: [youtu.be/dBamxS_0D0U](https://youtu.be/dBamxS_0D0U) · Code: [github.com/CodeRunner24/kiro_project](https://github.com/CodeRunner24/kiro_project)

## Inspiration

I wanted to draw a level on paper, change my mind about a river or bridge, and see what that change did to a character trying to cross it. A picture of a level could show where the bridge was supposed to go. I wanted the engine to tell me whether the crossing worked.

## What it does

Sketch World turns a top-down map into an editable Unreal level. Upload a sketch, inspect where Studio placed the objects and route, then play the world or test it with the two physical controllers. You can move an invalid start on the sketch, author a required checkpoint or a collectible, and keep chosen edits across drawing revisions. A versioned preview lets you inspect a bridge correction, move a rock out of the path, or bring editor transforms back into Studio. A portable scene export runs in the standalone Windows player.

## How we built it

Fast CV measures colors, shapes and routes in the drawing. The hybrid path uses SAM 3.1 masks and local Gemma 4 for tasks such as checking labels and reading a scale note. A versioned scene contract stores the geometry in meters. Unreal C++ builds the level, with Reflex providing the Studio interface and the MCP server exposing inspection, playtests and patch previews.

The learned BC+PPO tester acts through sensors and CharacterMovement in Unreal. On 15 held-out fixtures with 1.0–2.4 m gaps, PPO trained without demonstrations crossed 5/15. Behavior cloning followed by PPO crossed 15/15, matching the hand-written reference. Each fixture contributed one deterministic run per controller. [Held-out tests](../experiments/rl_worlds/README.md)

## How Kiro was used

- **Specs.** 12 spec folders in `.kiro/specs/` (requirements, design, tasks). Every feature carries a requirement ID (R-01…R-35) that commits, tests and the demo cite.
- **Steering.** 8 files in `.kiro/steering/`. `scene-contract.md` keeps the Python and C++ scene rules identical, `evidence-rules.md` forbids reporting a result no run produced, and `unreal-editor.md` documents the engine bridge.
- **Hooks.** 4 agent hooks in `.kiro/hooks/`: scene-contract check and Python tests on save, a C++ build reminder, and an evidence review when an agent stops.
- **Custom agent + MCP.** `.kiro/agents/level-doctor.md` works only through the project's `sketch-world` MCP server (16 tools: inspect, playtest, preview patch, apply, retest). Read-only tools run freely; every change asks first. Unreal Editor's own MCP server is registered next to it in `.kiro/settings/mcp.json`.
- **By the numbers.** From Kiro's session logs: 55 sessions, 4,806 agent tool calls, 935 hook runs and 80 steering inclusions ([counts](kiro_usage.json)).
- **Autonomous workflows.** Kiro's planner, coder and reviewer agents built the overnight features, the bridge-length rule and the monster-lab UI. Plans, reviews and verdicts are kept in `docs/kiro_workflow/`.

**Kiro usage, from Kiro's own session logs (2026-11-11 to 2026-11-21):** 55 sessions, 6 autonomous workflows (planner, coder and reviewer agents; every recorded verdict APPROVED), 4,806 agent actions, 935 hook runs and 80 steering loads. A Kiro workflow agent also drove Unreal through the `sketch-world` MCP server: create_world, sync_to_editor, capture_editor_view and run_playtest ([session](../experiments/kiro_mcp_session/README.md)). Counts: [`docs/kiro_usage.json`](kiro_usage.json), regenerate with `python experiments/kiro_usage/kiro_usage.py`.

When the Kiro credits ran low in the last week, OpenAI Codex continued the packaging and drove the same MCP server. Those records are labeled as Codex runs. [Kiro workflow evidence](KIRO.md) · [Local build and verification](AWARD_BUILD.md)

## Challenges

A bridge could look short even when the collider reached the banks. We measured the visible deck and the physical deck separately. In another case the bridge was physically too short after widening the river. On code-drawn Drawing 2-B, the learned jump tester crossed 6/10 starts before the fix and 10/10 afterward, seed 0. The two job IDs are `db7f9b5deb644d6290c5066ee3e1e69c` and `bc13ea0addc646198101b477b041df22`. [Recorded playtests](../experiments/playtest_report_v2/README.md)

## Accomplishments and what we learned

For the new ImageGen market sketch, the original route started 0.60 m from the edge. In Chromium, moving the start to 2.49 m left the other 28 points intact. Both controllers completed all ten sampled starts at seed 0. A second test recorded 20 out of 20 checkpoint triggers and 20 out of 20 collectible pickups in real Unreal. An independent round trip moved an Unreal actor 0.90 m, rotated it to 28.5 degrees and increased its width by 8 percent. Studio rejected a stale preview, saved the refreshed revision, and exported the scene to the standalone player. [Local build and verification](AWARD_BUILD.md)

On two ImageGen sketches, measuring brown strokes reduced road fragments from 92 to 21 in the market and from 32 to 8 at the creek while preserving every red route coordinate in a fixed-mask replay. Studio also proposed all three marked orange tents. Both controllers completed all ten matched starts before and after the geometry changes, with the same start adjustments and approved creek crossing in each version. The Windows package contains both revised worlds. [Local build and verification](AWARD_BUILD.md)

The Drawing 2-B experiment kept a previously placed tree in the revised Unreal fixture. A separate race smoke test put a scripted player beside PPO run 0 from job `bc13ea0addc646198101b477b041df22`, where the recorded finish times were 9.83 s and 10.00 s. The result is specific to that route and recorded ghost. [Tree revision](../experiments/paper_to_world/README.md) · [Race](../experiments/race_tester/README.md)

Sketch2Scene by Xu et al. uses a diffusion-generated isometric reference to recover terrain, textures and object placement for an interactive engine scene. Sketch World takes the edit-and-test loop as its focus, with persistent manual edits, measured controller runs at each revision and previewable MCP patches. [Sketch2Scene paper](https://arxiv.org/html/2408.04567v2)

## What's next

The local award preview is timed for a two-and-a-half-minute English cut. Its ImageGen drawings, editor screenshots, and engine outputs are labeled. Physical phone-photo measurements, the separate Kiro IDE approval recording, and the external link checks remain part of the review. [Remaining recordings](USER_TODO.md)

## Built with

Kiro (specs, steering, hooks, custom agent, MCP) · Unreal Engine 5.8 (C++) · Python · OpenCV · SAM 3.1 · Gemma 4 via Ollama · Stable Baselines3 PPO · Gymnasium · Model Context Protocol · Reflex · FFmpeg · Cloudflare Pages · Kenney CC0 models
