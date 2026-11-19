# Visible bridge decks, one bridge-length rule, and a recorded browser demo (R-20, R-27), second pass

This pass reviews the whole range `git diff 1b7a7b0..HEAD` (18 commits), with a focus on the four fix commits since the first review: `e9f9e94`, `642ca59`, `8623887` and `3d997ad`. All ten first-pass findings are fixed, and each fix appears in the code or the manifest, not only in the commit messages. The demo "Fall" step now matches its recorded runs. Near-vertical decks no longer get a proposal of millions of meters. A Studio-level test covers the redraw conflict. Run IDs are read from artifacts, commit dates are shown as upper bounds, links are pinned to the build commit, and the Pages write and OIDC permissions are limited to the deploy job. Suites were not re-run for this review. The evidence comes from the FEAT findings, the commit messages and the committed result files.

Watch for: the new `bridge_not_across_river` reason says the deck "runs along river_1". The precheck cannot actually know that, because it treats every river as running north to south (**likely**). The banner builder fails if a manifest has only one kind of date (**confirmed**, fails at build time). Both are low.

**Verdict**: APPROVED

## High-level view

The evidence rules still hold across the range. `git diff --name-status 1b7a7b0..HEAD -- experiments/` lists 247 entries, all `A` under `experiments/bridge_length_r20/`. The fix commits changed only that experiment's README, `report.py` and the regenerated `RESULTS.html`. The raw `before/` and `after/` artifacts are unchanged. Inputs are labelled code-drawn synthetic. `reactive`/`reactive_jump` are labelled hand-written and not RL, in the manifest `controller_note`, in every label and in the notes. Playtests are reported as k/N with runs and seed. The R-20 2-B extension is now described everywhere as the proposal accepted by `measure.py` (and, in the Studio run, by the validation script) on the user's behalf. The raw provenance note written by `measure.py` was left as recorded.

The "never lengthen silently" rule holds on every path, including the new one. When `|cos yaw| < 0.3`, `bridge_checks` sets `deck_across_river` to false and gives no min or proposed length, and extraction adds a `bridge_not_across_river` confirmation reason. In that case `_bridge_proposal` gives no Extend button, `extend_bridge` raises, and `suggest_bridge_fix` skips the deck. The new `test_redrawn_bridge_length_conflicts_with_extension` test covers the Studio path: a deck redrawn 280 px instead of 240 px produces a `bridge_1.size_m` conflict, the apply is refused, and the extension is kept.

The demo now matches its data. The "Fall" text matches the artifacts. In walking job `5a1a7d38…`, all 10 falls per controller have last floor `terrain_1`, and `loop.json[4]` shows ppo and reactive both with floors `['terrain_1']`. In jumping job `db7f9b5d…`, ppo_jump crosses in 6/10 runs and reactive_jump in 5/10, and every fall has last floor `bridge_1`. `ident()` refuses a typed `run_id`, so typed descriptions are shown as "Source". The banner separates timestamps read from artifacts from commit upper bounds. `validate_demo.py` checks the "Run ID"/"Source" prefix and the date wording for every result (108/108 recorded).

Scope checks pass. No commit in the range touches `unreal/SketchWorld/Config/DefaultGame.ini`; it is modified but unstaged in the worktree. `Validation/AutomationR20/` is git-ignored. Every commit message names R-20 or R-27.

<details>
<summary>Issues (2)</summary>

1. **`bridge_not_across_river` asserts unmeasured geometry** (low, likely). `bridge_checks` models every river as x(y), so a deck at |yaw| > 72.5° over a curved river's locally east–west stretch is across the water, but the reason says it "runs along river_1". Word the reason as what was measured, for example "deck yaw 85° is outside what the 2D precheck can measure (river modelled north–south); no length proposal", and keep the needs_confirmation flag.
2. **Banner join fails on an empty date set** (low, confirmed). In `demo/build_demo.py`, `join(ds)` indexes `ds[-1]`, so a manifest whose items are all commit-dated, or all artifact-dated, raises `IndexError` instead of building. Handle the empty list, or fail with a `BuildError`, and choose the banner sentence based on which dates exist.

Not a code issue: R-27.4 (public URL) and R-23.2 (fresh-clone test) remain open and need the owner to make the repo public, set Pages to "GitHub Actions" and run the workflow. `pages.yml` has never run, so its first run also has to confirm that the narrowed permissions (build `pages: read`, deploy `pages: write` + `id-token: write`) work for `configure-pages` and `deploy-pages`. README, tasks.md and the todo record the pending step.

</details>

<details>
<summary>Details</summary>

## Deck-along-river guard and the north–south river model

The `after/` artifacts were produced before this guard existed. All recorded R-20 cases have |yaw| ≤ 12°, so their numbers would not change under the new code.

The remaining problem is wording. `river_x_at` gives the channel centre as a function of y only, so the precheck has no notion of a river running east–west. For a curved `path_m` river with a near-horizontal segment, a north–south deck (yaw ≈ 90°) is the correct crossing. The new reason then tells the user the deck "runs along river_1", which is the opposite of the situation. The user still has to confirm, so nothing is lengthened or applied. The text claims a geometric fact that the code did not measure, and the evidence rules ask for unknowns to be shown as unknowns.

## Demo provenance after the fixes

One run ID link is indirect. The Kiro workflow agent's playtest folder (`kiro_mcp_session/artifacts/playtest_drawn_route/`) holds no job ID, so its "Run ID" `job 3587d111…` comes from `session.jsonl` line 8. The world (`kiro_agent_v3`), controller (`both_jump`) and revision in that line match the folder's `request.json`, so the attribution is consistent, but the shown file does not carry the ID itself. The banner `join` lambda assumes both date sets are non-empty (Issue 2). Today both are non-empty, so the recorded build is unaffected.

## Test coverage

Recorded evidence (not re-run here): kiro_checks PASS with 157 tests and 60 scenes at `3d997ad`; `mvp.ps1 -Action Test` 11 tests, 0 failed; Studio ui5 30/30 and r20 12/12 on the re-captured `iter2` folders (the screenshot label is now "code-drawn"); demo 108/108 in a fresh headless Chromium, built from `8623887`; demo unit tests 12 OK. The `-MeasureDir` guard was checked by hand (no argument gives exit 1, a missing folder gives exit 1).

Not tested: a deck at |yaw| > 72.5° over a curved river's east–west segment; a manifest with a single date kind; the Pages workflow on GitHub; any hand drawing or phone photo (disclosed); more than one measurement run or seed per case (disclosed).

</details>

<details>
<summary>File map</summary>

- `apps/world_mcp/world_store.py`, `test_bridge_r20.py`, `README.md`: yaw-aware `bridge_checks`, `BANK_MARGIN_M`, `MIN_ACROSS_COS`/`deck_across_river`, `proposed_length_m`, `end_short_of_bank`; bridge-only `size_m` `user_choice` override with provenance.
- `apps/sketch_to_world/extract.py`, `test_extract.py`: `flag_bridge_ends` (`bridge_end_short_of_bank`, `bridge_not_across_river`) after the CV and hybrid flags.
- `apps/studio/pipeline.py`, `studio/studio.py`, `test_pipeline.py`, `validate_r20.py`, `validation/{r20,r20_ui5,integ_r20,integ_ui5,r20_iter2,iter2_ui5}_20261119/`: extend choice, base/override split, `plan_revision` against the base, redraw-conflict test, code-drawn example labels, Chromium evidence.
- `unreal/.../SketchEntity.cpp`, `SketchBridgeProbe.{h,cpp}`, `SketchBridgeMeasureTest.cpp`, `SketchWorldTests.cpp`, `Scripts/mvp.ps1`: NoCollision visual deck top, probe, R20 measurement test, `BridgeDeckEnds`, `BridgeMeasure` with the `-MeasureDir` guard.
- `experiments/bridge_length_r20/**`: new experiment (scripts, README, RESULTS.html, raw before/after artifacts).
- `demo/**`: manifest, builder (`ident`, pinned links, split dates), site sources, tests, validator, validation screenshots.
- `.github/workflows/pages.yml`: manual Pages deploy, per-job permissions.
- `scripts/kiro_checks.py`, `.gitignore`; docs in `README.md`, `docs/KIRO.md`, `.kiro/steering/*`, `.kiro/agents/level-doctor.md`, `.kiro/specs/next-phase/tasks.md`, `todos/sketch_world_todo.md`.

Full diff: `git diff 1b7a7b0..HEAD`.

</details>
