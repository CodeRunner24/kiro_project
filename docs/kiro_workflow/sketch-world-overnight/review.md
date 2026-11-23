# Overnight Sketch World work: contract v3, playable level, live editor, jump tester, one-screen Studio (review pass 2)

This pass reviews `git diff 87f53db..HEAD` (38 commits, up to `036fa2a`) against `plan.md`, `context.json`, FEAT-001..006 and the evidence-rules, scene-contract and structure steering. It focuses on the two commits added since pass 1: `e9d3b7e` (code fixes) and `036fa2a` (evidence and docs). Pass 1 raised nine issues. All nine are fixed or answered with new measured evidence. The suites were not re-run for this review. The recorded results are kiro_checks PASS (39 scenes = 22 tracked + 17 runtime `studio_*.json`, 0 problems; 128 tests, which matches a `def test_` count of the test folders) and Unreal Build exit 0 (33.7 s) and Test exit 0 with 10 tests and 0 failed.

Watch for: the new `level_fresh_seed` result calls seed 1 "a fresh set of starts" and sums "20 starts", but run 0 of every seed is the unjittered route start, so 1 of the 10 seed-1 starts was already seen (confirmed, low). `scene-contract.md` still says the pawn always spawns at the first route point (confirmed, low). A shape-change flag does not gate the Studio apply (confirmed, disclosed in the todo only). The new Studio pipeline code paths have no unit test (confirmed, low). None of these blocks shipping.

**Verdict**: APPROVED

## High-level view

The revision path now crosses the v2/v3 boundary. When a v3 shape field (`path_m`, `width_m`, `outline_m`) is present on only one side, `revision.diff` emits it through `update.set`, or removes it through the new `update.unset`, and flags the match `shape_change` + `needs_confirmation`. `WorldStore.patch` accepts `unset` only for those three fields and raises `schema_version` to 3 when the result needs it, never lowering it. Tests cover straight → curved, curved → straight, outline added and removed, schema promotion, and bad `unset` uses. The Studio marks reshaped entities but does not gate the apply on them, unlike ambiguous matches. The todo records this; README Known limits does not.

`capture_editor_view` now reads the builder's last synced document from engine memory (new UFUNCTION `GetEditorSyncDocument`, editor tool `get_sync_document`). It compares that document with the world's effective scene and returns `editor_check.shows_world`, plus a warning when the two differ. The document is stored only after a successful apply and is cleared by `ClearGenerated`, so the check fails closed after an editor restart. The tool warns instead of refusing, and README Known limits says so.

Play mode and PIE now spawn at the bank when the route start is on water or in a house. `ASketchWorldBuilder::IsBlockedStart` mirrors the water and house rules of `start_problem`: the same bbox margins, the same curved-channel interpolation and the same bridge exemption. The engine reset-area rule stays Python-only on purpose. The new `RouteStartSpawn` automation test covers land, water, off-channel land inside the river bbox, a bridge and a house. `scene-contract.md` was not updated for the fallback.

The C++ parser now has negative tests for the river path, path type gate, outline and route rules (`ContractNegatives`). Each test asserts the exact message string the Python mirror uses. No parser rule changed in this pass, and `kiro_checks.py` changed only its count line, so the mirror parity confirmed in pass 1 still holds.

The R-17 "train on this level" option was re-measured on start seed 1. The frozen policy scored 9/10 and the fine-tuned copy 9/10, so the seed-0 gain (6/10 → 9/10) did not reproduce. The README, `product.md` (moved to Weak) and the todo report this with the in-distribution caveat. The numbers (job 11.7 s, total 15.1 s, policy sha256 `59c5e7f3…`) match `artifacts/fresh_seed.json`. No new claim depends on a held-out RL set: the goal-only experiment with the locked set 940000..940039 is still postponed with the user's approval and open in the todo, and `reactive_jump` stays labelled "hand-written reference, not RL".

The evidence that pass 1 flagged as overwritten has been restored. All 11 files in `apps/studio/validation/before_ui4_87f53db/` have the same git blob hashes as at `87f53db`, and `validate_ui4.py` now writes to `STUDIO_VALIDATION_OUT`, so a re-run does not overwrite committed evidence. `git diff --name-status 87f53db HEAD -- experiments/` shows 529 entries, all additions, in 11 new folders. `DefaultGame.ini` is still the only uncommitted change.

<details>
<summary>Issues (4)</summary>

1. **"Fresh" seed-1 starts include the seen route start (confirmed, low)**: `fresh_seed.json` run 0 has `jitter_m [0, 0]`, the same start as seed 0's run 0. Say "9 new starts plus the route start" in `experiments/level_fresh_seed/README.md`, and change "20 starts" to 19 distinct starts.
2. **Scene-contract steering is stale on spawn (confirmed, low)**: `.kiro/steering/scene-contract.md` says "the pawn spawns at the first point". Add the bank fallback for a start on water or in a house (`IsBlockedStart`).
3. **Shape-change flag does not gate the Studio apply (confirmed, disclosed in todo)**: a straight ↔ curved revision is flagged but applies without confirmation. Gate it like the ambiguous-match checkbox, or add it to README Known limits next to the existing shape-change line.
4. **New pipeline paths untested (confirmed, low)**: the `play_world` start-problem note and the `plan_revision` shape-change reason were added while `apps/studio` stayed at 5 tests. Add one `test_pipeline.py` case for each.

</details>

<details>
<summary>Details</summary>

### Pass-1 issues and how each was closed

The straight ↔ curved revision gap (1) is closed by the `SHAPE` set/unset logic in `diff` and by `UNSETTABLE` and the `uses_v3` schema raise in `patch`, with 4 + 3 tests. The wrong-world capture label (2) is now a warning based on the engine's own document; the commit records a live check of false before sync, true after syncing drawing_rev_b, and false for drawing_3. The overwritten Studio evidence (3) is restored with identical blob hashes. The missing C++ negative tests (4) are now 10 mutations in `ContractNegatives`. The house-height note (5) moved to Weak. The in-sample train-on-level gate (6) was re-measured on seed 1 and reported as not reproduced. The docstring (7) now lists `variant` and `unset`. The count drift (8) is resolved: kiro_checks prints tracked and runtime scenes separately, and the todo lines name the commit each count came from. The unchecked route-start spawn (9) is fixed by `IsBlockedStart` and its test, and `play_world` logs the reason.

### Revision shape changes and the patch contract

```python
fields.update({k: n[k] for k in SHAPE if k in n and k not in best})
unset = sorted(k for k in SHAPE if k in best and k not in n)
```

For curved → straight, `size_m` still arrives through the normal `GEOM` path, so the bbox shrinks in the same op that removes `path_m`. An `unset` of a road or fence `path_m` makes the contract reject the whole patch, so that case fails closed. The flag reaches the user only as reason text on the revision interpretation's entity. Ambiguous matches block the apply until "I checked the matches" is ticked, but a shape change applies without that step (issue 3). The tests use hand-written scenes. The README and the todo both say the case has not been tried on a real redrawn river.

### Fresh-seed start overlap

`run_playtest` always uses the unjittered route start as run 0 ("the route start plus 9 seeded starts"). So seed 0 and seed 1 share one start, and that start's seed-0 outcome had been seen before training. The README's "fresh set of starts" and "20 starts (15/20 vs 18/20)" overstate this slightly (issue 1). The conclusion that the gain did not reproduce holds either way.

</details>

<details>
<summary>File map (pass-2 commits)</summary>

`e9d3b7e`: `revision.py` + `test_revision.py` (shape set/unset, flags), `world_store.py` + `test_server.py` (`UNSETTABLE`, `uses_v3`, schema before/after), `editor_sync.py` + `test_editor_sync.py` (`shows`, `_same`), `server.py` (capture check, docstrings), `pipeline.py` (play_world start note, shape-change reasons), `validate_ui4.py` (`STUDIO_VALIDATION_OUT`), `kiro_checks.py` (tracked/runtime count), `Content/Python/.../tools.py` (`get_sync_document`), `SketchWorldBuilder.cpp/.h` (`IsBlockedStart`, UFUNCTION `GetEditorSyncDocument`, spawn fallback), `SketchWorldTests.cpp` (+2 tests).
`036fa2a`: `experiments/level_fresh_seed/` (new), `apps/studio/validation/before_ui4_87f53db/` and `review2_20261119/` (new), `apps/studio/README.md`, `README.md`, `.kiro/steering/product.md`, `.kiro/steering/unreal-editor.md`, `todos/sketch_world_todo.md`.

Pass 1's file map for the whole diff still applies. Full diff: `git diff 87f53db..HEAD`.

</details>
