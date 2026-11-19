# How Kiro was used

Sketch World stitches together seven systems (OpenCV, SAM 3.1, Gemma 4, a scene contract, Unreal C++, PPO over TCP and a Reflex app). The hard part was keeping them consistent and keeping our claims honest while the pieces changed every hour. We used Kiro for both: as the development environment, and as a user of the product through MCP.

## Timeline

- **11–13 Nov 2026:** the first Unreal MVP, the Route Lab and the first RL pilots were built with another AI coding tool (OpenAI Codex), before the project moved to Kiro.
- **18 Nov 2026 onwards:** all work in Kiro IDE. We first wrote steering, specs and hooks for the existing code, then built every new feature through them: MCP server, SAM 3.1 setup, hybrid geometry, schema v2, revision from a second drawing, RL on generated worlds, jump + behaviour cloning, Studio, rendered RL videos.

- **19 Nov 2026 (overnight):** a Kiro workflow built R-12…R-19 (curved rivers and outlines, identity matching, playable level, live Unreal Editor, jump tester, one-screen Studio, look choices) from a written plan. See "The overnight workflow" below.

The commit log shows the split: `779a3c8 Add Kiro steering, hooks and specs` is the first Kiro commit, and later commit messages reference requirement IDs (`R-01`…`R-19`).

## Steering: the project's rules, loaded the right way

| File | Inclusion | Why |
|---|---|---|
| `product.md` | always | Scope (outdoor worlds, not the old room/door idea), deadline, current state |
| `tech.md` | always | Machine, versions, check commands, which tests are slow |
| `structure.md` | always | One folder per experiment; never overwrite another experiment's artifacts |
| `evidence-rules.md` | always | What counts as a result (code measurement or the engine, never model text), no synthetic image called a real photo, no scripted controller called RL, record seeds and sample counts |
| `scene-contract.md` | fileMatch on scene JSON, C++ sources, `kiro_checks.py` | The contract is long; it loads only when the files it governs are open |
| `world-tools.md` | auto (by description) | How to use the MCP tools; loads when the user asks to change or playtest the world |
| `unreal-editor.md` | fileMatch on `apps/world_mcp/unreal_editor.py`, `editor_sync.py`, `experiments/editor_live/**` | Which Unreal Editor MCP tool does what (found by recorded discovery), and the rules: transient actors, never save the map, close the editor gracefully before a C++ build |
| `next-phase.md` | auto (by description) | The user's order of work after the overnight workflow (R-20…R-27) |

`evidence-rules.md` shaped the whole project. Because of it, the agent kept raw Gemma output next to `*.checked.json` derived files, wrote "one run, seed 0" next to numbers, and labelled the hand-written controller as a reference in every table.

## Specs: requirement IDs from plan to commit

Twelve specs in `.kiro/specs/`, each with `requirements.md` (EARS-style acceptance criteria) and `tasks.md`, most also with `design.md`:

| Spec | Requirements | Tasks done / open |
|---|---|---|
| `scene-to-unreal` | R-02, R-03, R-04, R-10, R-11 | 10 / 6 |
| `drawing-to-world` | R-01, R-02, R-05, R-06, R-07, R-09, R-10, R-11 | 9 / 4 |
| `route-lab` | R-01, R-05, R-06 | 8 / 3 |
| `drawing-interpretation` | R-01, R-09, R-10 | 7 / 5 |
| `rl-playtest` | R-05, R-06, R-17 | 7 / 8 |
| `kiro-world-tools` (MCP) | R-03, R-05, R-07 | 6 / 4 |
| `sam31-segmentation` | R-01, R-09 | 3 / 5 |
| `drawing-intelligence-v3` | R-12, R-13, R-14, R-19a, R-19b (builds on R-01, R-03, R-11) | 5 / 6 |
| `live-editor` | R-15 (builds on R-02, R-07) | 5 / 0 |
| `playable-level` | R-16 (builds on R-02, R-05, R-06) | 4 / 1 |
| `studio-experience` | R-18, R-19c (integrates R-14…R-17) | 5 / 0 |
| `next-phase` | R-20…R-27 (after this work; notes kept as written) | 0 / 0 (no tasks yet) |

Requirements trace to the product-level IDs R-01…R-19 in `todos/sketch_world_todo.md`; tests and commit messages use the same IDs. Finished tasks carry the measured result, open tasks stay open.

The `kiro-world-tools` spec asked for correctness properties of the world store (patches are idempotent, manual edits are never silently overwritten, a rejected patch changes nothing, undo restores the previous state). Those became property-based tests with Hypothesis: `apps/world_mcp/test_properties.py`, 4 properties × 60 generated cases.

## Hooks: automatic checks while the agent works

| Hook | Trigger | Action |
|---|---|---|
| Scene contract check | file save matching scene JSON, `SceneDefinition.cpp/.h`, `kiro_checks.py` | `python scripts/kiro_checks.py --scenes`: validates every scene and self-tests the validator |
| Fast Python tests | file save matching `apps|experiments|scripts/**/*.py` | `python scripts/kiro_checks.py --tests`: 120 unit tests across 8 folders (67 before the overnight work) |
| Unreal C++ build reminder (`cpp-build-reminder.json`) | file save under `unreal/SketchWorld/Source/**` (`.cpp`, `.h`, `.cs`) | Agent prompt: build and run the Unreal automation tests before committing, close the editor gracefully first, keep the Python scene mirror in sync |
| Evidence claim review | agent stop | Agent prompt: re-read this turn's claims against `evidence-rules.md` and correct them |

Unreal automation tests and RL runs take minutes, so they are deliberately not in a save hook; `tech.md` tells the agent when to run them.

## MCP: Kiro as a user of the product

`apps/world_mcp/server.py` is registered in `.kiro/settings/mcp.json`. On 18 Nov it exposed nine tools: `list_worlds`, `create_world`, `inspect_world`, `apply_scene_patch` (preview/apply, `expected_revision`, conflict policy), `record_manual_edit`, `revert_world`, `run_playtest`, `get_playtest`, `cancel_playtest`. Playtests are real Unreal runs; the tool returns the engine's result, not a model's opinion.

In a Kiro IDE chat on 18 Nov 2026 the agent called these tools itself:

1. `create_world kiro_demo_1`, then `record_manual_edit house_1 = stone` (the user's manual change).
2. `apply_scene_patch` river 12 → 22 m, preview, then apply.
3. `run_playtest`: PPO and the reference controller both fell at x ≈ 40.7 m.
4. The agent patched the bridge 18 → 28 m.
5. `run_playtest`: both crossed terrain → bridge → terrain. The stone house was untouched.

The revision history is in `experiments/mcp_bridge_loop/artifacts/kiro_agent_session/history.jsonl`, with the two playtest results and images next to it. The `world-tools.md` steering file is what taught the agent to preview before applying, to pass `expected_revision`, and to ask the user on a conflict instead of choosing.

### Two MCP servers working together (R-15)

Since 19 Nov the `sketch-world` server has 13 tools: the nine above plus `train_on_level`, `sync_to_editor`, `capture_editor_view` and `pull_editor_edits`. The last three talk to a second MCP server: **Unreal Editor 5.8's own MCP server** (`http://127.0.0.1:8001/mcp`, only while the SketchWorld editor is open), through `apps/world_mcp/unreal_editor.py` and `editor_sync.py`. A recorded discovery (`experiments/editor_live/artifacts/toolsets/`) showed that no built-in editor toolset can call an actor function, so the project registers its own editor toolset (`unreal/SketchWorld/Content/Python/sketch_world_toolset`) that calls the builder's `ApplySceneJsonText`. The same Unreal MCP server is registered for the Kiro agent directly (`unreal-mcp` in `.kiro/settings/mcp.json`), and the `unreal-editor.md` steering file tells it which tool does what. The Studio's "Show in Unreal Editor" button uses the same `EditorSync` code.

**What was and was not a Kiro agent session.** The 18 Nov session above was the Kiro agent in an IDE chat. In the overnight workflow (19 Nov), the workflow agent could not reach the new tools: its IDE was still running an old `sketch-world` server process (`sync_to_editor` was missing from its tool list and `inspect_world` returned "Not connected"; recorded in `experiments/editor_live/artifacts/mcp_session.jsonl`). The new tools were therefore exercised by a scripted stdio MCP client, labelled "scripted MCP client, not the Kiro agent". Later the same day, after the user reconnected the server, the workflow agent's integration step called `create_world`, `sync_to_editor` (verified), `capture_editor_view` and `run_playtest(both_jump)` on the drawn route of drawing v3 a directly through the IDE connection ([`experiments/kiro_mcp_session/`](../experiments/kiro_mcp_session/README.md), one run each). That IDE tool list had 12 tools: `train_on_level` and the `runs`/`seed` arguments of `run_playtest` were missing, so another server restart in the IDE is needed for multi-run playtests. A session of the Level Doctor custom agent (`.kiro/agents/level-doctor.md`) with the new tools is still open.

## The overnight workflow (19 Nov 2026)

The user asked Kiro to keep working through the night without questions. The work ran as a Kiro workflow:

1. **Plan.** An orchestrator wrote `plan.md` with the decisions (scored against the judging criteria), the rules for every step (check commands, editor handling, evidence rules) and 24 numbered items grouped into six features, FEAT-001…FEAT-006. Each feature is a JSON file with its steps, acceptance criteria and verification commands.
2. **Specs first.** FEAT-001 step 1 created the specs for R-12…R-18 and the C++ build-reminder hook; the user's mid-night request (richer drawing vocabulary, human in the loop) became R-19a/b/c in the same specs.
3. **One coding agent per feature.** Each agent read the plan and the previous features' findings, made one commit per step with its requirement IDs and its check results in the message, and wrote its findings (commits, test counts, artifact paths, editor state, open items) back into the feature file for the next agent. Blocked or stretch items are recorded as open, not worked around.
4. **Checks on every step.** `scripts/kiro_checks.py` on every commit; Unreal Build and the automation tests (3 → 8 tests) after every C++ change; real engine runs for every claim (renders, playtests, editor captures) and Chromium for the Studio.
5. **Proof that old evidence was not touched.** `experiments/report_v3/hash_check.json` compares every file tracked under `experiments/` at the base commit with the working tree (0 mismatches) and checks that the diff only adds files in new experiment folders.

## Memory across sessions

Kiro's memory kept facts that cost real time to discover, so later sessions did not repeat the mistakes. Examples: Windows PowerShell 5 turns UTF-8 Turkish text into mojibake on a read/write round trip (edit with Python or the editor instead); Gemma 4 on Ollama needs `think=False`, streaming and `num_ctx ≥ 8192`; the SAM 3.1 environment must keep `numpy 1.26.4` and `opencv 4.10.0.84`.

## What we learned about working with Kiro

- Steering that defines **what counts as evidence** was more useful than steering about code style. It changed how results were reported, not just how code looked.
- `fileMatch` and `auto` inclusion kept the long scene contract and MCP usage guide out of unrelated turns.
- Writing specs for existing code first, then building new features through them, gave us requirement IDs that connect the plan, the tests, the commits and the report.
- An MCP server over the real product turned the agent into a tester and a level fixer, which is also the core of the product's story.
