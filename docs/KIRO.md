# How Kiro was used

Sketch World stitches together seven systems (OpenCV, SAM 3.1, Gemma 4, a scene contract, Unreal C++, PPO over TCP and a Reflex app). The hard part was keeping them consistent and keeping our claims honest while the pieces changed every hour. We used Kiro for both: as the development environment, and as a user of the product through MCP.

## Timeline

- **11–13 Nov 2026:** the first Unreal MVP, the Route Lab and the first RL pilots were built with another AI coding tool (OpenAI Codex), before the project moved to Kiro.
- **18 Nov 2026 onwards:** all work in Kiro IDE. We first wrote steering, specs and hooks for the existing code, then built every new feature through them: MCP server, SAM 3.1 setup, hybrid geometry, schema v2, revision from a second drawing, RL on generated worlds, jump + behaviour cloning, Studio, rendered RL videos.

The commit log shows the split: `779a3c8 Add Kiro steering, hooks and specs` is the first Kiro commit, and later commit messages reference requirement IDs (`R-01`…`R-11`).

## Steering: the project's rules, loaded the right way

| File | Inclusion | Why |
|---|---|---|
| `product.md` | always | Scope (outdoor worlds, not the old room/door idea), deadline, current state |
| `tech.md` | always | Machine, versions, check commands, which tests are slow |
| `structure.md` | always | One folder per experiment; never overwrite another experiment's artifacts |
| `evidence-rules.md` | always | What counts as a result (code measurement or the engine, never model text), no synthetic image called a real photo, no scripted controller called RL, record seeds and sample counts |
| `scene-contract.md` | fileMatch on scene JSON, C++ sources, `kiro_checks.py` | The contract is long; it loads only when the files it governs are open |
| `world-tools.md` | auto (by description) | How to use the MCP tools; loads when the user asks to change or playtest the world |

`evidence-rules.md` shaped the whole project. Because of it, the agent kept raw Gemma output next to `*.checked.json` derived files, wrote "one run, seed 0" next to numbers, and labelled the hand-written controller as a reference in every table.

## Specs: requirement IDs from plan to commit

Seven specs in `.kiro/specs/`, each with `requirements.md` (EARS-style acceptance criteria), `design.md` and `tasks.md`:

| Spec | Tasks done / open |
|---|---|
| `scene-to-unreal` | 10 / 6 |
| `drawing-to-world` | 9 / 4 |
| `route-lab` | 8 / 3 |
| `drawing-interpretation` | 7 / 5 |
| `rl-playtest` | 7 / 5 |
| `kiro-world-tools` (MCP) | 6 / 4 |
| `sam31-segmentation` | 3 / 5 |

Requirements trace to the product-level IDs R-01…R-11 in `todos/sketch_world_todo.md`; tests and commit messages use the same IDs. Finished tasks carry the measured result, open tasks stay open.

The `kiro-world-tools` spec asked for correctness properties of the world store (patches are idempotent, manual edits are never silently overwritten, a rejected patch changes nothing, undo restores the previous state). Those became property-based tests with Hypothesis: `apps/world_mcp/test_properties.py`, 4 properties × 60 generated cases.

## Hooks: automatic checks while the agent works

| Hook | Trigger | Action |
|---|---|---|
| Scene contract check | file save matching scene JSON, `SceneDefinition.cpp/.h`, `kiro_checks.py` | `python scripts/kiro_checks.py --scenes`: validates every scene and self-tests the validator |
| Fast Python tests | file save matching `apps|experiments|scripts/**/*.py` | `python scripts/kiro_checks.py --tests`: 67 unit tests across 7 folders in about 10 s |
| Evidence claim review | agent stop | Agent prompt: re-read this turn's claims against `evidence-rules.md` and correct them |

Unreal automation tests and RL runs take minutes, so they are deliberately not in a save hook; `tech.md` tells the agent when to run them.

## MCP: Kiro as a user of the product

`apps/world_mcp/server.py` is registered in `.kiro/settings/mcp.json`. It exposes nine tools: `list_worlds`, `create_world`, `inspect_world`, `apply_scene_patch` (preview/apply, `expected_revision`, conflict policy), `record_manual_edit`, `revert_world`, `run_playtest`, `get_playtest`, `cancel_playtest`. Playtests are real Unreal runs; the tool returns the engine's result, not a model's opinion.

In a Kiro IDE chat on 18 Nov 2026 the agent called these tools itself:

1. `create_world kiro_demo_1`, then `record_manual_edit house_1 = stone` (the user's manual change).
2. `apply_scene_patch` river 12 → 22 m, preview, then apply.
3. `run_playtest`: PPO and the reference controller both fell at x ≈ 40.7 m.
4. The agent patched the bridge 18 → 28 m.
5. `run_playtest`: both crossed terrain → bridge → terrain. The stone house was untouched.

The revision history is in `experiments/mcp_bridge_loop/artifacts/kiro_agent_session/history.jsonl`, with the two playtest results and images next to it. The `world-tools.md` steering file is what taught the agent to preview before applying, to pass `expected_revision`, and to ask the user on a conflict instead of choosing.

## Memory across sessions

Kiro's memory kept facts that cost real time to discover, so later sessions did not repeat the mistakes. Examples: Windows PowerShell 5 turns UTF-8 Turkish text into mojibake on a read/write round trip (edit with Python or the editor instead); Gemma 4 on Ollama needs `think=False`, streaming and `num_ctx ≥ 8192`; the SAM 3.1 environment must keep `numpy 1.26.4` and `opencv 4.10.0.84`.

## What we learned about working with Kiro

- Steering that defines **what counts as evidence** was more useful than steering about code style. It changed how results were reported, not just how code looked.
- `fileMatch` and `auto` inclusion kept the long scene contract and MCP usage guide out of unrelated turns.
- Writing specs for existing code first, then building new features through them, gave us requirement IDs that connect the plan, the tests, the commits and the report.
- An MCP server over the real product turned the agent into a tester and a level fixer, which is also the core of the product's story.
