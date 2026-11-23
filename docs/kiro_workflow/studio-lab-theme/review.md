# Light "Frankenstein lab" Studio theme, layout fixes, shape-change apply gate and the Kiro workflow write-up

This review covers `git diff dcf43f9..HEAD` (`8313e24`, `fbfc144`, `fc65375`) against the R-28 brief, the overnight review's four low notes and the docs/KIRO.md task. The Studio gets a light lab-paper palette and Frankenstein cues: stitched cards with rivets, a lightning bolt on the active step, Grenze Gotisch (OFL) on titles only, and a header of stitched "parts" lit by real session results. The layout moves Interpret to the left column, puts World at full width with Playtest | Revise side by side, transposes the playtest table and replaces the blank world view with a next-step box. A new `validate_ui5.py` measures these changes in EN and TR. All four overnight low notes are addressed, and docs/KIRO.md gains the workflow, reviewer, Level Doctor and two-MCP sections. The suites were not re-run for this review. The recorded results are kiro_checks PASS (130 tests, 49 scenes, 0 problems) and validate_ui5 30/30 with no page errors in EN or TR (90.3 s, one run). The before run on the `dcf43f9` UI scored 16/30.

Watch for: the new shape-change gate is unit-tested only at the pipeline level (`reshaped` list), and the Studio's disabled "Apply patch" has never been exercised in Chromium (confirmed, disclosed). The before/after table-header line counts come from two versions of the validator, so the committed script would not reproduce the "before 5 lines" number (confirmed, disclosed). The header part labelled "Kiro MCP" lights up for the Studio's own call to Unreal's MCP server, which involves no Kiro (confirmed, disclosed only in the tooltip). The pass-1 verdict "CHANGES_REQUESTED" in KIRO.md is not in any repo file (likely). None of these blocks shipping.

**Verdict**: APPROVED

## High-level view

The theme is CSS plus a little markup. The background stays light (`#f7f3e8` with a faint 28 px grid, close to the old `#f6f1e6`). The Frankenstein look comes from decoration: a dashed seam and four rivets drawn on every card, the zap icon on the active step and the first-step orb, the gothic display font on titles, and the six-part header with dashed seams between parts. The after screenshots show a bright lab page with these cues and no dark areas, which matches the user's "açık, çok koyu değil". Text below WCAG AA dropped from 24/63 to 0/65 on the empty page and from 4/191 to 0/192 after r2, mostly by darkening the Radix grass buttons and replacing the 0.55 opacity on locked panels.

The header parts come from a derived `S.parts` var. A part is "running" while its step runs and "done" once the session holds a real artefact from that step. The "Kiro MCP" part is lit by the Studio's own `EditorSync` call to Unreal's MCP server, and only the tooltip says the Studio does not run the Kiro agent.

The layout fixes are measured on the validate_ui4 flow. After the first playtest, page height went from 2,437 to 1,923 px, World starts at 738 px instead of 1,458 px and Revise at 1,311 px instead of 2,063 px. "jumps" is visible, the variant labels fit on one line in EN and TR, and the empty view is a 126 px box instead of a 320 px blank. Playtest moved down (905 → 1,310 px) because it now sits beside Revise. The transposed table still wraps values: "10/10 runs, seed 0" breaks onto two lines in the PPO column, and the validator does not count lines in `td` cells.

The shape-change gate closes overnight note 3. `plan_revision` writes `reshaped` into `revision_plan.json`, the Studio lists those entities, and `apply_blocked` requires the checkbox when `reshaped` is non-empty. The new `test_pipeline.py` cases cover the `reshaped` list and the `play_world` start-on-water log. The Reflex state and the disabled button are not covered, because the v3 a → b revision in the walk-through has no shape change.

The numbers in the new KIRO.md sections match git and `docs/kiro_workflow/sketch-world-overnight/`. These include the 43 commits from 12:14 to 19:39, the three orchestrator spec commits (named in the FEAT-003 findings; `84221a4` touches only spec and steering), 24 plan items, five judging criteria, 3 → 10 automation tests, the nine pass-1 issues and four pass-2 notes from `review.md`, the 13 `sketch-world` tools, `mcp.json`, the uproject plugin and the four `SketchWorldTools` tools. The Level Doctor permissions in KIRO.md match `.kiro/agents/level-doctor.md`. The one claim with no file behind it is the pass-1 verdict name.

<details>
<summary>Issues (5)</summary>

1. **Shape-change gate untested in the browser (confirmed, low, disclosed)**: only the `reshaped` list is unit-tested; the disabled "Apply patch" with a reshaped entity has never been rendered. Add a Chromium step on a straight → curved revision (for example the painted map from `test_pipeline.py` as a revision example), or keep the todo item open as it is now.
2. **Before/after header-line counts from different validator versions (confirmed, low, disclosed)**: `r28_before_20261119/ui5_result.json` used the height-based count, but the committed `validate_ui5.py` counts line boxes, so a re-run on `dcf43f9` would not reproduce "5 lines". Re-run the before pass with the committed script, or record the script's blob hash next to each result. `r28_light_background` also passes on the old UI, so the "light" judgment rests on the screenshots.
3. **"Kiro MCP" part lit without Kiro (confirmed, low)**: the part turns green after the Studio's own sync through Unreal's MCP server; only the tooltip says Kiro was not involved. R-28.2 names the part "Kiro MCP". If the spec allows it, consider "Editor MCP" or a visible "(editor)" suffix so a video viewer does not read it as a Kiro agent action.
4. **Pass-1 verdict name has no file behind it (likely, low)**: KIRO.md says pass 1 returned CHANGES_REQUESTED, but the pass-1 `verdict.json`/`review.md` were overwritten, and pass 2's `review.md` only says "Pass 1 raised nine issues". State the source (the brief, or "a second pass runs only after a non-APPROVED verdict") next to the word.
5. **Wrapped data cells in the transposed playtest table (confirmed, cosmetic)**: "10/10 runs, seed 0" splits as "seed / 0" in the PPO column (`ui5_3_playtest_r1.png`), and the table check counts only `th`. Add `white-space: nowrap` to the success cell, or include `td` in the line check.

</details>

<details>
<summary>Details</summary>

### Shape-change gate scope

```python
def apply_blocked(self) -> bool:
    return ((len(self.ambiguous) > 0 or len(self.reshaped) > 0) and not self.matches_checked) or self.busy != ""
```

The gate lives in the UI only: the `apply_rev` and `apply_rev_keep` events do not check `apply_blocked`, the same as the existing ambiguous-match gate. `test_plan_revision_flags_a_shape_change` checks the pipeline output (`[("river_1", "straight → curved")]` plus `needs_confirmation` and the reason text) on a painted synthetic map. No test exercises the Reflex side. The README and tasks.md say so (issue 1).

### validate_ui5 measurement caveats

The contrast probe composes only `background-color` layers, so the grid, the stripes on locked cards and other gradients are ignored. `.card.locked` uses the `background:` shorthand, which leaves its background colour transparent, so locked panels are measured against the body colour `#f7f3e8`. That colour is close to the real stripes (`#fcfaf3`/`#f7f3e8`), so the 0-failing result probably still holds. The header-line method changed between runs (issue 2), and data cells are not line-counted (issue 5).

</details>

<details>
<summary>File map</summary>

`8313e24`: `apps/studio/assets/studio.css` (palette, stitches, rivets, parts, layout grid, vcards, first-step box, AA button colour), `apps/studio/studio/studio.py` (chimera header, `S.parts`, stepper scroll, layout move, transposed results table, first-step state, `reshaped` list and gate, EN/TR strings), `apps/studio/assets/fonts/` (Grenze Gotisch + OFL text), `apps/studio/pipeline.py` (`reshaped` in `revision_plan.json`), `apps/studio/test_pipeline.py` (+2 tests), `apps/studio/validate_ui5.py` (new), `apps/studio/validation/r28_before_20261119/` and `r28_after_20261119/` (screenshots + `ui5_result.json`), `docs/ASSETS.md` (font licence row with SHA-256 prefix).
`fbfc144`: `experiments/level_fresh_seed/README.md`, `report.py`, `RESULTS.html` (seed-1 wording only; `artifacts/` unchanged), `.kiro/steering/scene-contract.md` (spawn fallback).
`fc65375`: `docs/KIRO.md` (workflow stages, reviewer findings, Level Doctor, two MCP servers), `.kiro/specs/next-phase/tasks.md` (new, R-28 tasks 1-5 with results), `.kiro/specs/studio-experience/design.md`, `.kiro/steering/product.md`, `README.md`, `apps/studio/README.md`, `todos/sketch_world_todo.md`.

Full diff: `git diff dcf43f9..HEAD`.

</details>
