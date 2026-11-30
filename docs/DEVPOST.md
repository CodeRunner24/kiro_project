# Sketch World

**We built a monster.** Seven technologies, stitched into one creature: feed it a paper sketch and it builds your level in Unreal Engine, walks it with a trained tester, finds exactly where it breaks, and fixes it with Kiro.

For indie level designers and game-jam teams who think in sketches.
**Try it:** [sketch-world-frankenstein.pages.dev](https://sketch-world-frankenstein.pages.dev/) · **Film:** [youtu.be/dBamxS_0D0U](https://youtu.be/dBamxS_0D0U) · **Code (MIT):** [github.com/CodeRunner24/kiro_project](https://github.com/CodeRunner24/kiro_project) · **Windows build:** [v1.0-kiroween](https://github.com/CodeRunner24/kiro_project/releases/tag/v1.0-kiroween)

## Inspiration

I wanted to draw a level on paper, change my mind about a river or a bridge, and see what that change did to a character trying to cross it. A picture can show where the bridge should go. I wanted the engine to tell me whether the crossing actually works, and to keep my hand-made edits when I redraw the map.

## What it does

- **Draw.** A top-down sketch: river, bridge, houses, stalls, a well, tents, forest, a red route and a size note such as "80 m x 60 m".
- **Bring it to life.** Studio reads the sketch, you confirm anything it is unsure of, and Unreal Engine builds a real level with collision, CC0 models, day or night.
- **Test.** A frozen PPO tester and a hand-written reference controller walk your red route in Unreal physics from the same seeded starts, and report falls, stalls, missed checkpoints and bridge crossings.
- **Redraw without losing work.** Move a house by hand, then upload the next drawing: objects are matched across revisions and your edit survives.
- **Fix it with Kiro.** The `sketch-world` MCP server gives a Kiro agent the same world. The Level Doctor agent runs the playtest, previews the smallest fix, asks before it changes anything, and retests with the same seed.

In the demo, a redraw breaks the market's delivery route (5/5 → 0/5 runs, it misses the checkpoint by the well); the approved fix brings it back to 5/5 from the same starts.

## The creature (Frankenstein category)

| Body part | Technology | Job |
|---|---|---|
| Eyes | OpenCV | measure ink, colours and the red route in meters |
| Brain | SAM 3.1 + Gemma 4 (local) | segment drawn objects and read the legend and scale note; Gemma never writes a coordinate |
| Spine | Versioned scene contract | one JSON scene in meters, validated identically in Python and C++ |
| Heart | Unreal Engine 5.8 C++ | builds the level, lights it and records cinematic takes |
| Legs | Stable Baselines3 PPO | a learned tester walking through CharacterMovement physics |
| Arms | Model Context Protocol | 16 tools: inspect, playtest, preview patch, apply, retest |
| Bolts | Kiro | specs, steering, hooks, a custom agent and autonomous workflows |

## How we built it

Fast CV measures geometry; the hybrid path adds SAM 3.1 masks and a local Gemma 4 check (on a marker sketch the fast path found no houses, the hybrid path found all three houses, both stalls and the well). The scene contract stores revisions, stable IDs and user overrides. Unreal C++ builds the world; a Reflex app is the Studio; the MCP server exposes the same operations to agents. The learned BC + PPO tester crossed 15/15 held-out gap fixtures (PPO without demonstrations: 5/15), matching the hand-written reference ([held-out tests](https://github.com/CodeRunner24/kiro_project/blob/main/experiments/rl_worlds/README.md)).

## How we used Kiro

- **Specs:** 12 spec folders in `.kiro/specs/` (requirements, design, tasks). Every feature has a requirement ID (R-01…R-35) that commits, tests and the demo cite.
- **Steering:** 8 files in `.kiro/steering/`, including the scene contract that keeps Python and C++ identical and evidence rules that forbid reporting a result no run produced.
- **Agent hooks:** 4 hooks in `.kiro/hooks/`: scene-contract check and Python tests on save, a C++ build reminder, and an evidence review when an agent stops.
- **Custom agent + MCP:** `.kiro/agents/level-doctor.md` works only through the project's `sketch-world` MCP server; read-only tools run freely, every change asks first. Unreal Editor's own MCP server is registered next to it in `.kiro/settings/mcp.json`. A Kiro workflow agent drove Unreal through these tools: `create_world`, `sync_to_editor`, `capture_editor_view`, `run_playtest` ([session record](https://github.com/CodeRunner24/kiro_project/blob/main/experiments/kiro_mcp_session/README.md)).
- **Autonomous workflows:** planner, coder and reviewer agents built the overnight features, the bridge-length rule and the monster-lab UI; all four recorded reviews ended APPROVED ([workflow records](https://github.com/CodeRunner24/kiro_project/tree/main/docs/kiro_workflow)).
- **By the numbers**, from Kiro's own session logs (11–21 Nov 2026): **55 sessions, 6 autonomous workflows, 4,806 agent tool calls, 935 hook runs, 80 steering loads** ([counts](https://github.com/CodeRunner24/kiro_project/blob/main/docs/kiro_usage.json)).

When the Kiro credits ran low in the last week, OpenAI Codex continued the packaging and drove the same MCP server; those records are labeled as Codex runs ([details](https://github.com/CodeRunner24/kiro_project/blob/main/docs/KIRO.md)).

## Challenges we ran into

- A bridge could look long enough while its collider stopped short of a bank. We measure the visible deck and the physical deck separately; on Drawing 2-B the learned tester crossed 6/10 starts before the repair and 10/10 after it (seed 0).
- Sketches start the red line on the paper border, where Unreal cannot place the tester. Routes are now kept 1.5 m inside the map.
- Redraws must not erase manual work: entities are matched across revisions and conflicts are shown before anything is overwritten.

## Accomplishments that we're proud of

- Five sample sketches (market, night camp, winding river, rocky trail, marked course) build into Unreal worlds, and every drawn route passes 5/5 seeded starts with both controllers.
- A hand-moved house survives the next drawing; the redraw and the repair are re-tested from the same starts.
- 193 Python tests and the scene contract checks pass (`python scripts/kiro_checks.py`).

## What we learned

A learned tester is most useful as a measuring instrument, not a showpiece: same seed, same starts, before and after. And agents need hard rules: Kiro's steering and hooks kept every number in this project tied to a recorded run.

## What's next for Sketch World

Real paper drawings and phone photos as a measured test set, click-to-correct interpretation, checkpoints and collectibles you can draw as symbols, and a hosted Studio so anyone can try it without Unreal.

All sketches shown are synthetic or image-generated and labelled as such. The film's music and English voice-over were generated locally for this project.

## Built with

Kiro · Unreal Engine 5.8 · C++ · Python · OpenCV · SAM 3.1 · Gemma 4 · Ollama · Stable Baselines3 · Gymnasium · Model Context Protocol · Reflex · FFmpeg · Cloudflare Pages · Kenney CC0 models
