# Implementation Plan: Sketch World overnight

Branch `main` in the main checkout `C:\Users\atak6\Downloads\kiro_project`. Base is `87f53db`: the orchestrator's research commit on top of `e88c6db`, which added `docs/research/ui_assets_ideas.md`. The working tree has an uncommitted `unreal/SketchWorld/Config/DefaultGame.ini` change (AssetManagerSettings) that this workflow did not make. It must never be staged, reverted or committed: stage files by name only.

## 1. Decisions and reasoning

The user did not fix an order, so this plan decides it. Each goal is scored against the five judging criteria (Potential value, Implementation/Kiro depth, Design/polish, Innovation, Presentation). Risk and dependencies also count. The orchestrator's review (`docs/research/ui_assets_ideas.md`) is an input: the tester is an orange capsule, the character falls into an empty blue void, the tower renders white, the map floats in a void, and Studio is a 3,500 px form. Mini-character, fantasy-town and castle CC0 kits are staged on D:.

| Order | Goal (user theme) | How far it goes tonight | Why this position |
|---|---|---|---|
| 1 | Smarter drawing → JSON (theme 1): curved river, forest/lake outlines, identity matching across revisions | All the way: contract v3 (C++ + Python mirror), Unreal collision, extraction, revision matching, end-to-end experiment with a real Unreal render and real playtests. House height from a written note is a stretch item. | The user asked for this explicitly ("daha fazla çizim → JSON zekâsı"). "Rivers are straight strips" is the most visible known limit in the README. The change passes through every part of the chimera (CV → contract → C++ → RL), so it also shows Implementation depth. The editor is closed now, so the C++ work builds without stopping anything. |
| 2 | Drawing → reality → game (theme 3) | The red route becomes a start pad, checkpoints and a goal with a timer. The world-look fixes from the review: a water body that fills the river gap (the fall reads as falling into water), ground and fog beyond the play area (no void), the tower material fixed, CC0 dressing, house details. Kenney mini-character as the visible tester in recordings, with walk/jump/fall/die. "Play it yourself". Stretch: drawn collectibles, Kiroween night theme. | This is the "oyuna dönebilsin" part of the user's message, and it moves Design and Presentation most. Every visual item has no collision, so RL results stay the same; a drawing_3 playtest checks this. It is C++ work, so it is batched before the editor is reopened. |
| 3 | Live Unreal Editor (theme 2) | A builder UFUNCTION syncs the world into the open editor, verified by `find_actors`. Viewport captures. "Play in editor" through `StartPIE`. New sketch-world MCP tools `sync_to_editor` and `capture_editor_view`. Steering for the editor MCP. Stretch: pull manual edits from the editor. | Two MCP servers working together (ours and Unreal's) give the most Innovation and Kiro depth, and let the agent see the world. It needs one more C++ build and then the reopened editor. The toolsets are not known yet, so this step starts with recorded discovery. |
| 4 | More meaningful RL (theme 4) | The product gets the jump-capable BC+PPO tester. A new **goal-only exploration** experiment: the tester gets only the goal. In worlds where the drawn route crosses a too-short bridge but a second, good bridge exists, a route follower fails by construction. Held-out set hashed before training, 3 training seeds, reported whatever the result is, against both a route-following and a hand-written goal-only reference. | This addresses the known gap ("matches, does not beat the reference") with a task where RL can add value by construction (idea 6 in the review). Its outcome is uncertain, so it comes after the sure features. It runs after the last C++ build, because a build cannot replace the DLL while RL Unreal processes run. |
| 5 | Studio and presentation (themes 5, 6) | One-screen English-first Studio (stepper, large world view, inspector, revision timeline with playtest badges, linked selection), with a TR toggle and Chromium validation. README/KIRO/DEMO_SCRIPT/todo with Sketch2Scene cited, and an offline Turkish HTML report. | This step integrates everything else, so it comes last. Judges read English, and the video and submission are English. |

Other decisions recorded here (the coder follows them and does not re-decide):

- **Curved river:** an ordered centerline `path_m` from y=0 to y=world height with strictly increasing y, plus one constant `width_m`. Only `schema_version 3` allows it. `center_m`/`size_m` stay as the bounding box, so all bbox rules still hold. Unreal builds the terrain and the water as horizontal slices of cube primitives (slice height clamp(H/160, 0.25, 2.0) m). Reasons: exact collision, no new module, RL floor ids stay `terrain_1`, and straight rivers keep the old two-box code path exactly. Constant width is a recorded limit; the measured width range is reported.
- **Outlines:** `outline_m` (3..64 points, schema 3) on forest and lake. Forest trees are sampled inside the polygon. A lake is built as water slices with inset collider slices.
- **Extraction emits schema 3 only when it uses a v3 field.** Curve threshold: the straight-approximation max error is > 1.0 m.
- **Identity matching:** `scipy.optimize.linear_sum_assignment` per type. Cost = center distance + 0.5 × L1 footprint size difference, gated at 8 m. A match is `ambiguous` when the second-best cost is < 1.5 m above the best. Studio asks for confirmation on ambiguous matches.
- **House height:** a stretch item. A separate Gemma call reads written notes and its raw output is kept. Code parses the number, and the user must confirm it. The hybrid verify prompt is not changed, because changing it would risk the measured 0.95 IoU.
- **Game layer:** an optional top-level `route_m`; an empty list is valid, because existing Studio scenes contain `route_m: []`. Markers, dressing, the outer ground and the water body are builder-owned or NoCollision components, not entities, so entity counts and created/updated stats in the automation tests do not change. The `River has an actual gap without hidden floor` trace keeps passing, because NoCollision components ignore traces.
- **Tester visual:** the Kenney mini-character skeletal mesh and animations are attached only for recordings and play mode. The capsule and CharacterMovement are unchanged. If the GLB skeletal import fails, keep the current body and report it.
- **Editor sync:** a new `ApplySceneJsonText` UFUNCTION rebases revisions, the same way the RL inline reset does. Editor-world actors get `RF_Transient`. The function is called through whichever editor MCP tool can call an actor UFUNCTION or run editor Python, found during discovery. If no such tool exists, the sync items stop and are reported. They are not replaced by spawning raw actors.
- **RL goal-only experiment:** a new GoalEnv with progress reward on the distance to the goal and the same 31 sensor observations and 3 actions. Training starts from `policy_bc_ppo.zip`. References: `reactive_jump` following the drawn route, and a hand-written goal-only reactive (straight to the goal, then bank-following). The result is reported for this held-out set only; "beats the reference" is claimed only if the success count is strictly higher.
- **Studio playtest default:** stays `both`, unless `both_jump` does at least as well as `both` on the 3 drawing worlds and on drawing_v3 (one deterministic run each). MCP `run_playtest(controller="both")` never changes. The Studio fix button runs the existing `suggest_bridge_fix` and is labelled "Suggest fix". Studio cannot drive the Kiro agent, so the button shows the equivalent MCP call for Kiro.
- **Push policy:** coders commit locally only. A final step after the review loop runs a plain `git push origin main` (never force). This satisfies the brief's push requirement without pushing unreviewed work.
- **Level Doctor custom-agent session:** a workflow step cannot start a custom-agent chat, so it stays open as "needs the user in the IDE". The MCP session done by a workflow agent is labelled exactly as that.

## 2. Rules for every increment

- Use absolute paths. Make one commit per increment, with requirement IDs in the message. Stage files by name. Never stage `unreal/SketchWorld/Config/DefaultGame.ini`.
- Fast check: `python scripts/kiro_checks.py` → `KIRO CHECKS: PASS`. Plan-time baseline: 21 scenes; tests route_lab 14, world_mcp 18, sketch_to_world 14, imagegen_probe 8, rl_path 5, rl_sensor 4, sketch_revision 4.
- C++ check: `./unreal/SketchWorld/Scripts/mvp.ps1 -Action Build`, then `-Action Test`. Both must exit 0, and `unreal/SketchWorld/Validation/Automation/index.json` must show 0 failed and the expected count (3 today).
- **Editor at plan time: NOT running** (port 8001 is closed). Never run Build while any SketchWorld `UnrealEditor*.exe` runs. To close the SketchWorld editor: select it by a command line containing `SketchWorld.uproject`, call `CloseMainWindow()` and wait up to 120 s. If it does not exit, stop and report; never kill it. Never touch other editors or the Reflex apps on 3000/8000.
- Reopen the editor with `Start-Process "D:\epic\UE_5.8\Engine\Binaries\Win64\UnrealEditor.exe" -ArgumentList '"C:\Users\atak6\Downloads\kiro_project\unreal\SketchWorld\SketchWorld.uproject"'`. Poll `UnrealEditor().call("editor_toolset.toolsets.scene.SceneTools","get_current_level")` for up to 300 s.
- Edit Turkish text only with the editor tools or Python with UTF-8.
- Evidence rules: results come from code or the engine only. Raw model output is kept separate. Synthetic and code-drawn inputs are labelled. Record seeds, run counts and timings. Run `ollama stop gemma4:12b` after Gemma use.

Legend: **[C++]** Build+Test with the editor closed · **[UE]** Unreal `-game`/NullRHI run · **[G]** Gemma · **[SAM]** SAM 3.1 · **[RL]** RL training · **[ED]** open editor + editor MCP · **[CH]** Chromium.

## 3. Increments

### FEAT-001: Contract v3 and Unreal (R-12, R-13) + spec groundwork

- [ ] 1. R-07 specs and IDs. Create `.kiro/specs/drawing-intelligence-v3/` (R-12/13/14), `live-editor/` (R-15), `playable-level/` (R-16) and `studio-experience/` (R-18). Add R-17 to `rl-playtest/`. Add R-12..R-18 to todo §3 (Turkish). Fix the 0x9b byte in `drawing-to-world/tasks.md`. Update `scene-contract.md` to schemas 1/2/3. Add the hook `cpp-build-reminder.json`.
      Verify: kiro_checks PASS, and all `.kiro/**/*.md` plus the todo decode as UTF-8.
- [ ] 2. World store accepts geometry update fields (yaw_deg, path_m, width_m, tree_points_m, outline_m). This fixes the latent rejection of `revision.diff` ops.
      Files: `apps/world_mcp/world_store.py`, `test_server.py`. Verify: kiro_checks `--tests` PASS with the new tests.
- [ ] 3. **[C++]** R-12 curved river: C++ parser and Python mirror in one commit, fixture `curved_river.json`, self-test mutations, terrain/water slicing, terrain signature from `River->Signature()`, spawn, automation test `SketchWorld.MVP.CurvedRiver`.
      Verify: kiro_checks PASS (22 scenes). Build. Test 4/4.
- [ ] 4. **[UE]** R-12 Python consumers: `river_x_at`, bridge_checks, start_problem, bridge_crossings, plot and overlay. Then one real playtest (both controllers) on `curved_river`.
      Verify: kiro_checks PASS. The real result.json is recorded as returned.
- [ ] 5. **[C++]** R-13 `outline_m` on forest and lake: contract, Unreal, fixture `outlines_v3.json`, automation test `SketchWorld.MVP.OutlinePolygons`, overlay and plot.
      Verify: kiro_checks PASS. Build. Test 5/5.

### FEAT-002: Extraction intelligence, identity, end-to-end evidence (R-12, R-13, R-14)

- [ ] 6. R-12 extraction: a shared river-from-spans helper (straight or path), the local-span bridge test, schema 3 only when needed. Verify: new S-curve tests (centerline mean error < 0.5 m, width within 0.3 m); a straight river stays schema 2.
- [ ] 7. R-13 outline extraction (CV forest; hybrid forest and lake). Verify: outline IoU ≥ 0.85 on a painted concave blob.
- [ ] 8. R-14 identity matching (linear_sum_assignment, cost, margin, ambiguous); `pipeline.plan_revision` stores the ambiguous matches; scipy goes into requirements.txt. Verify: the near-swap and ambiguous tests plus the 5 existing tests pass.
- [ ] 9. **[UE][SAM][G]** `experiments/drawing_v3/`: code-drawn a/b with known truth → CV and hybrid measured against the truth → world → render → playtest → revision → matches → apply → render → playtest. README, RESULTS.html (Turkish, embedded), README/todo update. Verify: the artifacts exist and the numbers match the measurement JSON.
- [ ] 10. (stretch) **[G]** House height from a written note (`notes.py`). Verify: parse tests; raw and checked files kept separate.

### FEAT-003: Playable level and look (R-16)

- [ ] 11. **[C++]** Optional `route_m` in the contract; builder start pad, checkpoints and goal (NoCollision); spawn at the route start; `UpdateGoal` with the `SketchGoal reached` log line; test `SketchWorld.MVP.GameLayer`. Verify: kiro_checks PASS (all existing scenes valid). Build. Test 6/6.
- [ ] 12. **[C++][UE]** World look: a NoCollision water body filling the river gap down to −6 m, outer ground ring and fog, tower material fix, CC0 dressing (already imported bush, flower, small rock), house details, `setup_visuals.py` plus an mvp.ps1 `Visuals` action, `docs/ASSETS.md`. Before/after renders and a drawing_3 playtest in `experiments/playable_level/`. Verify: Build+Test; the drawing_3 playtest outcome is unchanged (both crossed); the renders exist.
- [ ] 13. **[C++][UE]** Tester visual: import the Kenney mini-character (skeletal + animations) from the staged mirror; attach it only in record and play modes; drive the animation from velocity and floor state (idle/walk/jump/fall/die). Re-record the wide-river fall video into a new folder. Verify: Build+Test; the new mp4 and record.json give the same result as the headless run.
- [ ] 14. **[UE]** `pipeline.play_world` (a non-blocking `-game` window). Verify: a unit test for the command line, and a real playtest engine.log contains `SketchGoal reached`.
- [ ] 15. (stretch) **[C++]** Drawn collectibles (`collectible` type, a counter in the goal layer) and a Kiroween night theme switch.

### FEAT-004: Live Unreal Editor (R-15)

- [ ] 16. **[C++]** The `ApplySceneJsonText`, `GetSyncSummary` and `ClearGenerated` UFUNCTIONs with RF_Transient in the editor world; test `SketchWorld.MVP.EditorSync`; then reopen the editor. Verify: Build; Test 7/7 (8 if item 15 landed); the editor answers on :8001.
- [ ] 17. **[ED]** Toolset discovery saved raw to `experiments/editor_live/artifacts/toolsets/`, and steering `.kiro/steering/unreal-editor.md`. Verify: the files exist and the chosen tools are recorded.
- [ ] 18. **[ED]** `apps/world_mcp/editor_sync.py` (sync, verify, capture, play_in_editor through StartPIE/StopPIE) with FakeEditor tests; MCP tools `sync_to_editor` and `capture_editor_view`; updates to world-tools.md, level-doctor.md and the stdio test. Verify: kiro_checks PASS.
- [ ] 19. **[ED][UE]** Real evidence in `experiments/editor_live/` (sync r1 → capture → revision → sync keeps actor names → capture), plus an MCP session by the workflow agent, labelled honestly. Verify: captures exist; the sync JSON shows verified=true with the expected counts.
- [ ] 20. (stretch) **[ED]** `pull_editor_edits`.

### FEAT-005: RL tester (R-17)

- [ ] 21. **[UE]** Product controllers `ppo_jump`, `reactive_jump` and `both_jump`; fixture `gap_bridge.json`; real playtests to `experiments/rl_product_jump/`; apply the Studio-default rule. Verify: kiro_checks PASS; result.json files exist; the decision is recorded with its numbers.
- [ ] 22. **[RL][UE]** `experiments/rl_goal_explore/`: pilot on the training rng; held-out seeds 940000..940039 written and hashed before training; GoalEnv; 3 seeds × 262,144 steps; evaluation against route-following and goal-only references; README, RESULTS.html, evaluation.json; README/todo update. Verify: the hash timestamp precedes the training log, and the counts match.

### FEAT-006: Studio experience and presentation (R-18, R-07, R-08)

- [ ] 23. **[CH][UE][ED]** One-screen Studio: stepper; left drawing with clickable overlay; large center world (render, video or editor capture); right inspector with provenance in a tooltip, plus the notebook; bottom revision timeline with playtest badges. Hide the Reflex badge. EN default with a TR toggle. Ambiguous-match confirmation, "Show in Unreal Editor", "Play it yourself", tester choice. `validate_ui4.py`; the old validate scripts click TR first. Verify: `python apps/studio/validate_ui4.py` exits 0 with no page errors and screenshots saved.
- [ ] 24. Docs and report: README (with Sketch2Scene cited), KIRO.md, DEMO_SCRIPT.md, product.md, the todo, `experiments/report_v3/RAPOR.html`; hash check `git diff --name-status 87f53db HEAD -- experiments/` shows only additions in new folders. Verify: kiro_checks PASS; the hash check is recorded.

## Digest

Verified at plan time: `python scripts/kiro_checks.py` PASS (counts above). Unreal Build/Test were not run (the setup report says 3/3). The editor is not running and :8001 is closed. Ollama is up with gemma4:12b. The SAM env and checkpoint json exist on D:. Studio is listening on :3017. scipy, shapely, playwright, hypothesis and skimage are installed. Already-imported Kenney meshes in `/Game/SketchWorld/Kenney/`: tree_oak, tree_pineDefaultA, rock_largeA, rock_smallA, fence_simple, bridge_wood, building-type-a, tower-square-base, tower-hexagon-roof, plant_bush, flower_redA, log_large. Only the first 7 keys are in the C++ `AssetCatalog()`.

- `SceneDefinition.cpp` (BOM). `Parse` starts at line 36. Schema 1/2 check near line 44; tree_points at line 89; road/fence at line 103; asset_path at line 120; final terrain/river at line 128. Put the new checks (river path, outline_m, root route_m) just before the asset_path check, with the same order in the mirror. `Signature()` at line 23 includes PathM and WidthM; add OutlineM.
- `SceneDefinition.h`: add `OutlineM` to the entity and `RouteM` to the scene.
- `scripts/kiro_checks.py`: `validate_scene` at line 50, `self_test` at line 107, the final river rule at line 98.
- `SketchEntity.cpp` `Configure` at line 75: terrain at line 85 (two boxes), river at 92, house at 94, forest at 113 (ellipse), rock/tower at 132 (tower SetMaterial to the catalog material at ~line 139, cause of the white render to be checked), lake at 145.
- `SketchWorldBuilder.cpp` `ApplyJson` at line 86: terrain signature near line 118, SpawnLocation at line 145, boundaries after it. `BeginPlay` at line 31 handles the capture timers.
- `SketchRLComponent.cpp` `UpdateChase` adds the capsule body parts for recordings. The tester visual goes there, and in play mode in `SketchCharacter.cpp`.
- `SketchWorldTests.cpp`: 3 tests under `SketchWorld.MVP.*`.
- `apps/world_mcp/world_store.py`: ENTITY_FIELDS at line 23, `bridge_checks` at line 90, `patch` at line 227. `playtest.py`: CONTROLLERS at line 22, POLICY at line 23, `start_problem` at line 53. `playtest_worker.py`: the controllers list at line 138, the action at line 148, `bridge_crossings` at line 73, `plot` at line 93. The RL fall rule is z < −0.5 m (`experiments/rl_path/pilot.py` line 247).
- `apps/sketch_to_world/extract.py`: river at line 117, `on_river` at line 149, forest at line 179, `build_scene` at line 252, `entities_from_masks` at line 265 (lake among simple types at line 307). `revision.py`: GEOM at line 8, `diff` at line 23. Tests: `test_extract.py`, `test_revision.py`.
- `apps/studio/pipeline.py`: `interpret` at line 139, `overlay` at line 173, `render` at line 229, `start_playtest` at line 252, `plan_revision` at line 285. `studio/studio.py`: state at line 29, TYPE_TR at line 18, steps at lines 343–440. The old `validate_ui*.py` click Turkish labels.
- `experiments/rl_worlds/jump_rl.py`: `gap_world`, `JumpProxy`, `expand`, `evaluate` (reactive_jump rule). Importing `bc_jump.py` appends `--v2` to sys.argv, so copy its 3-line rule instead of importing it.


## Orchestrator addition (19 Nov, user request): R-19 richer drawing vocabulary + human in the loop
The user asked to strengthen drawing -> game, allow many more things in the drawing, and add human-in-the-loop confirmation and choices (example: a green area -> pick the grass type from options). Added as R-19a (extraction, FEAT-002), R-19b (contract + Unreal variants and new types, FEAT-003) and R-19c (Studio choices and confirmation, user choices stored as overrides, FEAT-006). Create the R-19 requirements in the drawing-intelligence-v3 spec (FEAT-001 step 1 may include it if still running).


## Orchestrator change (19 Nov): FEAT-005 step 22
With the user's approval, step 22 (goal-only exploration research experiment) is replaced by 'Playtest report v2': N seeded runs per controller, k/N, time statistics, fall points on the map, optional 'train on this level' shipped only if it measurably helps. Reason: RL is presented as a product feature that tests whatever the user draws in ~15 s with a frozen general policy; the research experiment is costly and uncertain. It stays as an open todo item. See FEAT-005.json.
