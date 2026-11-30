# How Kiro was used

Measured from Kiro's own session logs (2026-11-11 to 2026-11-21): **55 sessions, 6 autonomous workflows, 4,806 agent tool calls, 935 hook runs (609 Fast Python tests, 155 Unreal C++ build reminder, 131 Evidence claim review, 40 Scene contract check) and 80 steering inclusions.** All four recorded workflow reviews ended APPROVED. A Kiro workflow agent also drove Unreal through the sketch-world MCP server (create_world, sync_to_editor, capture_editor_view, run_playtest): [record](../experiments/kiro_mcp_session/README.md). Counts: [`docs/kiro_usage.json`](kiro_usage.json), regenerate with `python experiments/kiro_usage/kiro_usage.py`.

Sketch World stitches together seven systems (OpenCV, SAM 3.1, Gemma 4, a scene contract, Unreal C++, PPO over TCP and a Reflex app). The hard part was keeping them consistent and keeping our claims honest while the pieces changed every hour. We used Kiro for both: as the development environment, and as a user of the product through MCP.


**Kiro usage, from Kiro's own session logs (2026-11-11 to 2026-11-21):** 55 sessions, 6 autonomous workflows (planner, coder and reviewer agents; every recorded verdict APPROVED), 4,806 agent actions, 935 hook runs and 80 steering loads. A Kiro workflow agent also drove Unreal through the `sketch-world` MCP server: create_world, sync_to_editor, capture_editor_view and run_playtest ([session](../experiments/kiro_mcp_session/README.md)). Counts: [`docs/kiro_usage.json`](kiro_usage.json), regenerate with `python experiments/kiro_usage/kiro_usage.py`.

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
| `next-phase.md` | auto (by description) | The user's order of work after the overnight workflow (R-20…R-28), including the light Studio theme decision |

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
| `next-phase` | R-20…R-28 (after this work; notes kept as written) | see `tasks.md`: R-20…R-35 tracked there with results |

Requirements trace to the product-level IDs R-01…R-19 in `todos/sketch_world_todo.md`; tests and commit messages use the same IDs. Finished tasks carry the measured result, open tasks stay open.

The `kiro-world-tools` spec asked for correctness properties of the world store (patches are idempotent, manual edits are never silently overwritten, a rejected patch changes nothing, undo restores the previous state). Those became property-based tests with Hypothesis: `apps/world_mcp/test_properties.py`, 4 properties × 60 generated cases.

## Hooks: automatic checks while the agent works

| Hook | Trigger | Action |
|---|---|---|
| Scene contract check | file save matching scene JSON, `SceneDefinition.cpp/.h`, `kiro_checks.py` | `python scripts/kiro_checks.py --scenes`: validates every scene and self-tests the validator |
| Fast Python tests | file save matching `apps|experiments|scripts/**/*.py` | `python scripts/kiro_checks.py --tests`: 192 unit tests across 9 folders on 30 Nov 2026 (67 before the overnight work) |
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

The user asked Kiro to keep working through the night without questions. The work ran as a Kiro workflow in which each role was a separate agent. Its task, context, plan, feature files, final review and verdict are copied into [`docs/kiro_workflow/sketch-world-overnight/`](kiro_workflow/sketch-world-overnight/) (the originals sit in the git-ignored `runtime/workflow/`).

| Stage | Agent | What it produced |
|---|---|---|
| 1. Create the workflow | workflow creator | `task.json` (the six features in order) and `context.json` (build and test commands, verification steps, environment rules: PowerShell 5 corrupts UTF-8 Turkish text, never stage `DefaultGame.ini`, close the editor only gracefully, leave other apps on ports 3000/8000 alone) |
| 2. Plan | planner | `plan.md`: decisions scored against the five judging criteria, rules for every increment, 24 numbered items grouped into FEAT-001…FEAT-006, and a code digest with file and line pointers |
| 3. Build | six feature coders, one per `features/FEAT-00x.json`, in order | one commit per step with requirement IDs and check results in the message; each coder wrote its findings (commits, test counts, artifact paths, editor state, open items) back into its feature file for the next coder |
| 4. Fix and review loop | an independent semantic reviewer, plus a fix coder | the reviewer read `git diff 87f53db..HEAD` against the plan, the context, the feature files and the steering, and wrote `review.md` and `verdict.json`; the loop repeats until the verdict is APPROVED |
| 5. Push | final step | a plain `git push origin main` after approval, never a force push |

`git rev-list --count 87f53db..84221a4` gives 43 commits, from `35f2a6f` (12:14) to `84221a4` (19:39) on 19 Nov. The range includes three spec-only commits from the orchestrator (`001e948`, `05e047d`, `84221a4`: the next-phase requirements). The plan records two mid-run changes: the user's request for a richer drawing vocabulary and human-in-the-loop choices became R-19a/b/c, and FEAT-005 step 22 (the goal-only RL experiment) was replaced by "Playtest report v2" with the user's approval; that experiment stays open in the todo.

Rules that held for every step: `scripts/kiro_checks.py` on every commit; Unreal Build and the automation tests after every C++ change (3 tests at the base, 10 after the review fixes); real engine runs for every claim (renders, playtests, editor captures) and Chromium for the Studio. `experiments/report_v3/hash_check.json` compares every file tracked under `experiments/` at the base commit with the working tree (0 mismatches) and checks that the diff only adds files in new experiment folders.

### What the independent reviewer caught

- **Pass 1: nine findings, verdict CHANGES_REQUESTED.** The blocking one: a drawing revision that turned a straight river into a curved one dropped the v3 fields (`path_m`, `width_m`) and did not raise `schema_version` to 3, so the redrawn curve never reached the world. The other eight, as listed in pass 2: the editor capture could be labelled with the wrong world, re-running `validate_ui4.py` had overwritten committed Studio evidence, the C++ parser had no negative tests for the new rules, the house-height note was listed as working although its one real Gemma run gave no suggestion, the "train on this level" gate had been decided on starts seen before training, a stale tool docstring, test and scene counts that drifted between documents, and an unchecked route-start spawn (a start on water or inside a house).
- **The fixes:** `e9d3b7e` (shape changes through `update.set`/`update.unset` with a `shape_change` flag, schema raised to 3; the capture compares the engine's synced document with the world; spawn fallback to the bank; C++ negative tests) and `036fa2a` (a new start-seed measurement of "train on this level", which did not reproduce the gain; restored evidence with identical git blob hashes; honest current state).
- **Pass 2: APPROVED with four low notes:** the seed-1 starts were called fresh although run 0 is the shared route start, `scene-contract.md` still said the pawn always spawns at the first route point, a shape change did not gate the Studio's "Apply patch", and two new pipeline paths had no unit test. All four were fixed afterwards in the R-28 Studio work (see the todo).

The pass-2 run replaced the pass-1 `review.md` in `runtime/workflow/`, so the repo keeps pass 2's text. It lists the nine pass-1 issues and how each was closed ("Pass-1 issues and how each was closed"). A second pass only runs after a verdict other than APPROVED.

### The custom agent: Level Doctor

`.kiro/agents/level-doctor.md` defines a Kiro custom agent that works only through the `sketch-world` MCP tools. It may read files but never write them (`fs_write` is denied). Read-only tools (`inspect_world`, `run_playtest`, `get_playtest`, `capture_editor_view`, …) are allowed without asking; tools that change a world (`apply_scene_patch`, `revert_world`, `record_manual_edit`, `create_world`, `sync_to_editor`, `pull_editor_edits`, `train_on_level`) ask the user first. It loads `world-tools.md` and `evidence-rules.md` as resources. Its loop: inspect → 10-run playtest of the learned PPO tester and the hand-written reference → diagnose from the engine's fall points → preview the smallest patch (for a short bridge, `bridge_checks.proposed_length_m` = `min_length_to_reach_both_banks_m` + 2 × 1.0 m, the same R-20 rule as the Studio and `world-tools.md`; never lengthened silently) → on a conflict with a manual edit or a bridge length the user chose, ask the user → re-test and report before/after. A session of this custom agent with the new tools has not been run yet. It needs the user in the IDE, because a workflow step cannot start a custom-agent chat.

### Two MCP servers side by side

`.kiro/settings/mcp.json` registers both servers for the Kiro agent:

| Server | Transport | What it is |
|---|---|---|
| `sketch-world` | stdio, `python apps/world_mcp/server.py` | our product's server: 13 tools over the versioned world store, real Unreal playtests and the editor link |
| `unreal-mcp` | streamable HTTP, `http://127.0.0.1:8001/mcp` | Unreal Editor 5.8's own MCP server from the engine's `ModelContextProtocol` plugin (enabled in `SketchWorld.uproject`), served only while the SketchWorld editor is open |

The built-in editor toolsets cannot call an actor function, so the project registers its own toolset `SketchWorldTools` (`unreal/SketchWorld/Content/Python/sketch_world_toolset/tools.py`, loaded by `init_unreal.py`). Its tools `apply_scene_json`, `get_sync_summary`, `get_sync_document` and `clear_generated` call the builder UFUNCTIONs `ApplySceneJsonText`, `GetSyncSummary`, `GetEditorSyncDocument` and `ClearGenerated`. `sync_to_editor`, `capture_editor_view` and `pull_editor_edits` on our server use this toolset through `apps/world_mcp/editor_sync.py`. The agent can also call the editor's server directly (find actors, capture the viewport, start Play In Editor), guided by the `unreal-editor.md` steering file. The Studio's "Show in Unreal Editor" button runs the same `EditorSync` code.

## Memory across sessions

The local follow-up workflows store plans, task files and reviewer verdicts for [R-20–R-27](kiro_workflow/r20-r27/), the [R-28 Studio theme](kiro_workflow/studio-lab-theme/) and the [R-29 interface redesign](kiro_workflow/r29-ui-redesign/). The installed project contains 12 specs, 8 steering files, 4 hooks, 1 custom agent and 2 configured MCP servers.

Repository checks on 30 Nov 2026 passed with 122 scenes (25 tracked fixtures and 97 Studio runtime scenes), 0 scene problems and 192 Python tests across 9 folders (`python scripts/kiro_checks.py`).

The `final-wow-features-demo-video` Kiro run started on 21 Nov 2026. Its local plan and feature records are in `.agents/tasks/kiro_project-main-final-push/`. Kiro completed paper-to-world, ghost runners and Kiroween, then paused the race step after writing its code and running Unreal and Studio validation. Codex resumed the file-level work, archived the run and committed R-33 as `6dd4daf`. Codex then completed the user-approved R-34 patch and Unreal retest through the same MCP server. The Kiro IDE run is still paused, and its custom-agent recording remains open. [Codex MCP evidence](../experiments/kiro_level_doctor/README.md) · [Kiro recording script](LEVEL_DOCTOR_SESSION.md)

Kiro's memory kept facts that cost real time to discover, so later sessions did not repeat the mistakes. Examples: Windows PowerShell 5 turns UTF-8 Turkish text into mojibake on a read/write round trip (edit with Python or the editor instead); Gemma 4 on Ollama needs `think=False`, streaming and `num_ctx ≥ 8192`; the SAM 3.1 environment must keep `numpy 1.26.4` and `opencv 4.10.0.84`.

## What we learned about working with Kiro

- Steering that defines **what counts as evidence** was more useful than steering about code style. It changed how results were reported, not just how code looked.
- `fileMatch` and `auto` inclusion kept the long scene contract and MCP usage guide out of unrelated turns.
- Writing specs for existing code first, then building new features through them, gave us requirement IDs that connect the plan, the tests, the commits and the report.
- An MCP server over the real product turned the agent into a tester and a level fixer, which is also the core of the product's story.
