# R-29 "monster lab" interface for the Studio and the recorded demo

The change replaces the rejected R-28 parchment Studio and demo look with the concept M the user chose in Phase 1. That look has B's big monster whose body parts show the technology status, A's light tiled lab with copper-pipe step bulbs, and C's crossing meter with k/N lines. Both front ends now show one step at a time, with the result as a plain sentence in the monster's speech bubble, one green primary button and a closed "Lab notes" expander. Shared assets live in `apps/studio/assets/lab/` (lab.css, four SVGs) plus three OFL fonts. The demo build copies them and inlines the monster. The pipeline gets only two new pure helpers, `playtest_verdict` and `bridge_sketch`. The recorded evidence (`ui6_result.json` 34/34, `r20_result.json` 12/12, `validate_result.json` 202/202, 0 page errors) and the after screenshots match the mockups closely: header, bulbs, monster states, bubble, gauge, bridge sketch and Lab notes line are all there. The dark wall is absent. The Studio's fix is worded as the Studio's own fix, not Kiro's.

Watch for: the docs say "exactly one primary button on every screen", but the start and empty-revise screens have none (confirmed). The revise screen still shows raw patch text such as `center_m → [27.39, 20.0, 0.0]` and `(user_choice)` on the main screen (confirmed). The example cards cut the "code-drawn" label off with an ellipsis (confirmed). Nothing blocks shipping.

**Verdict**: APPROVED

## High-level view

The Studio derives one `screen` (draw, life, test, result, revise, fix) and one `stage` bulb from the existing state, so every R-28 handler and pipeline call stays as it was. The monster's mood and part classes are computed from the same `_parts()` status, and the result screen reads its bubble, gauge and k/N lines from `playtest_verdict`. The gauge follows the learned tester, and every line carries "learned tester (PPO)" or "hand-written reference, not RL" in EN and TR. Advanced controls (world size, CV/hybrid, inspector, look cards, tables, timeline, MCP call, notebook) moved into Lab notes. The decision to show no primary button instead of a disabled one leaves the start screen without the "Bring it to life" lever that the mockup shows.

The demo groups its nine recorded steps under the four bulbs through a new manifest `stages` list. Each step has a JSON-pointer-filled `bubble`. Fall and Re-test get a `gauge` whose k/N values come from the recorded job files. The "Recorded demo" banner stays at the top. Run IDs, recorded dates and every fact chip moved into Lab notes, and a run-ID line stays under the big media and the gauge. `demo.js` still inserts data only with `textContent`, and the monster SVG is inlined from a static file at build time.

The evidence rules hold. `pipeline.py` has added lines only. `git diff --stat ec3fa9a -- experiments/` is empty. `DefaultGame.ini` is unstaged. The synthetic, "not RL", "2D precheck", "this world and route only" and "does not run the Kiro agent" labels are visible or in Lab notes. The remaining gaps are plain-language and clutter problems on secondary screens, plus a few doc sentences that claim more than the validator measured.

<details>
<summary>Issues (6)</summary>

1. **"One primary per screen" overclaim**: tasks.md R-29 task 3 and the todo say each screen has exactly one primary button, but `start_en`, `start_tr` and `revise_a_empty` measured 0 (as the validator expects). Reword the claim to "at most one, none until a drawing is chosen", or add an example pre-selected "Bring it to life" as in m_1_start.png.
2. **Revise screen shows raw patch data**: the "Changes found" card prints entity fields, coordinate arrays and `(user_choice)` on the main screen. Show one plain sentence, such as "river_1 is wider; your 2 look choices are kept", and move the raw ops and the kept list into Lab notes. Then update the `choices_listed_as_kept` check to read them there.
3. **Synthetic label truncated on example cards**: `.excard span` uses nowrap + ellipsis, so "tilted bridge, 2 houses; code-dra…" and "legend: rock, lake, tower, fence, …" hide "code-drawn". Put the kind first, for example "code-drawn · tilted bridge…", or let the line wrap.
4. **Happy monster with a "Zzz…" bubble**: after clicking the Draw bulb with a tested world (`draw_b_back`), the monster is `mood-happy` with bolts while the bubble is the sleeping draw text. Make `_mood()` return asleep or awake when `view_draw` is true.
5. **Tool-button row on result screens**: four secondary buttons and a view pill sit under the media on every test/result screen. The mockup has none there, and the user's complaint was complexity. Consider moving Render, Editor and Video into Lab notes, or behind one "More views" link, and keeping "Play it yourself".
6. **Revise screen height not asserted**: `revise_a_empty` and `revise_a` are measured with `fit=False`, so the "every screen fits 1000 px" check skips them, although they measured 1000 px in this run. Assert the fit there as well.

</details>

<details>
<summary>Details</summary>

### Screen and stage derivation in the Studio

`view_draw` (the Draw bulb clicked after the first world) overrides only the screen, not the mood. The draw bubble is the fallback branch of the `rx.match` (`b_draw_lead="Zzz…"`, "Give me a map and pull the switch."). In `draw_b_back` the monster class is `mood-happy`, so a smiling monster with bolts says "Zzz…" (confirmed from `ui6_result.json` measures and `_mood()`).

The start screen has no primary button because plan decision 8 hides controls that cannot run. The docs still state "exactly one visible primary button" for each screen (tasks.md R-29 task 3, todo "ekran başına tam bir ana düğme"), while the validator expects `primary=0` for `start_*` and `revise_a_empty` (confirmed). Compared with m_1_start.png, the first thing a judge sees has no lever to pull, only the text "Pick an example or upload a photo first."

### Plain-language result vs remaining technical text

The result screens match the mockups' plain sentence (`ui6_b1_result_r2.png`: "The tester fell into the river. 0 of 10 runs crossed."). The revise screen (`ui6_7_revise.png`) does not. "Changes found" prints `river_1: center_m → [27.39, 20.0, 0.0], size_m → [21.54, 40.0, 0.2], path_m → …, width_m → 9.0`, and "Kept as your choices/edits" prints `terrain_1.variant (user_choice)`. These are the field names and arrays the brief named as the complexity problem. The validator check `choices_listed_as_kept` asserts that exact string in `#preserved`, which ties the raw text to the main screen.

### Media area on the result screens

The big media after a test is the recorded movement plot (plan decision: `view_tab='plot'`), with the rendered video behind "Video from the tester's view (~45 s, opens a window)". Under the frame, every test/result screen shows a "Playtest map" pill and four secondary buttons: Render in Unreal, Show in Unreal Editor, Play it yourself and Video. The mockups have none of these. These buttons are not primary and not disabled, so the R-29 checks pass. Still, they are the densest part of the new screens, and the user's complaint was "inanılmaz karışık".

### Synthetic label on the example cards

The `.excard` rule truncates the second line of an example card with an ellipsis. On the start screen this hides "code-drawn" for Drawing 2 and Drawing 3 (`ui6_0_start.png`). The full name is only in `aria-label`, and the general line "none is a real hand drawing" and the paper tag still carry the synthetic label (confirmed).

### Test coverage

Covered: the EN/TR full loop, including fall → fix → re-test, with real Unreal playtests; font, wall, contrast, page height, bulb, mood and gauge consistency checks; `validate_r20` on the new UI; demo checks for the banner, chips inside Lab notes, the primary count and contrast; unit tests for the verdict, the sketch, manifest stages, bubbles and gauges.

Not tested: the R-14/R-12 ambiguity and shape-change gate in Chromium (part A had no ambiguous matches; the limit is stated); the yellow "running" state in any screenshot; a lit brain (Fast CV only, stated); the page height of the revise screens (`fit=False`); `view_draw` mood consistency; the "learned crossed, reference failed" verdict branch in a browser.

</details>

<details>
<summary>File map</summary>

- `apps/studio/pipeline.py`: adds `playtest_verdict` and `bridge_sketch` (additions only).
- `apps/studio/test_pipeline.py`: `VerdictTest` (5 tests).
- `apps/studio/studio/studio.py`: UI rewrite to the four screens, monster, bubble, gauge and Lab notes; new UI-only state and events.
- `apps/studio/assets/studio.css`: Studio layout; `assets/lab/*`: shared tokens, components and SVGs; `assets/fonts/*`: three OFL fonts in, Grenze Gotisch out.
- `apps/studio/validate_ui6.py` (new), `validate_r20.py` (new selectors), `README.md`; `validation/r29_after_20261120/`, `validation/r20_r29_20261120/`.
- `demo/manifest.json`: stages, bubbles, gauges, R-29 Studio screenshot on confirm; `build_demo.py`: stage, bubble and gauge resolution, lab asset copy, monster inlining; `src/*`: new layout; `test_build_demo.py`, `validate_demo.py`; `validation/*`.
- `.kiro/specs/next-phase/requirements.md` and `tasks.md` (R-29), `.kiro/steering/product.md` and `next-phase.md`, `README.md`, `docs/ASSETS.md`, `todos/sketch_world_todo.md`.

Full diff: `git -C C:\Users\atak6\Downloads\kiro_project diff ec3fa9a..HEAD -- . ":!docs/design/ui_concepts_r29/"`

</details>
