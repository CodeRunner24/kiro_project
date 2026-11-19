# Sketch World Studio

One screen for the whole product (R-18): drawing → interpretation (Gemma scale note, CV or hybrid SAM 3.1 + Gemma geometry) → your choices and confirmations (R-19c) → versioned world → real Unreal render, live Unreal Editor view, "Play it yourself" → real RL playtest (learned PPO + hand-written reference, walking or jumping tester) → second drawing → patch → fix → re-test. English by default, with an EN/TR toggle in the header. The lab notebook on the right logs every real step (its entries are in Turkish).

```powershell
./apps/studio/start.ps1               # http://localhost:3017
python apps/studio/validate_ui5.py    # R-28: the ui4 walk-through plus theme/layout/contrast checks in EN and TR (STUDIO_VALIDATION_OUT, default validation/ui5/)
python apps/studio/validate_ui4.py    # real Chromium walk-through of the one-screen Studio, screenshots apps/studio/validation/ui4_*.png
python apps/studio/make_thumbnails.py # re-capture the variant card thumbnails (needs the SketchWorld editor open)
```

Look (R-28, user decision: a Frankenstein lab, but light, not dark): pale lab-paper background with a faint grid, lab-green accents, bolt grey and a little electric blue. The Frankenstein cues are decoration only: a stitched seam and four rivets on every card, a lightning bolt on the stepper's active step, and the display font Grenze Gotisch (SIL OFL 1.1, `assets/fonts/`) on the app title and section titles. Body text, tables and numbers use the plain UI font; every visible enabled text element passes WCAG AA contrast in `validate_ui5.py`. The header shows the parts the product is stitched from (CV, SAM 3.1, Gemma 4, Unreal 5.8, PPO, Kiro MCP); a part pulses blue while its step runs and turns green once it has produced a real result in this session (Kiro MCP: after a sync through the Unreal Editor's MCP server, which the Kiro agent also uses; the Studio does not run the Kiro agent).

Layout at a 1600 px wide window: left, the drawing step, the drawing with the extracted objects drawn over it, the interpretation step and a clickable object list (the selected object is highlighted on the drawing and shown in the inspector); center (916 px), the world view with tabs for the Unreal render, the RL chase video, the Unreal Editor capture and the playtest map (a next-step hint while a tab is empty), then the World panel across the full width and Playtest | Revise side by side; the playtest table has one column per tester and one row per measure; clicking a stepper item scrolls to its panel; right, the inspector (type, size in m, height for houses and towers, yaw, material, look, geometry, full provenance) and the notebook; bottom, the revision timeline r1…rN with one playtest badge each. A stepper at the top lights the current step.

What each control runs (all in `pipeline.py`, no Reflex):

| Control | Code | Notes |
|---|---|---|
| Your choices (variant cards) | `set_variant` | Thumbnails are Unreal Editor viewport captures of the hand-written fixture `variants_v1.json` (two tower cards are crops of its `-game` render); `assets/variants/thumbnails.json` has the camera and sha256 of each. Before the build the choice is written into the interpretation with provenance `user_choice`; `create_world` and choices made after the build record it as a world-store override (`record_manual_edit(..., source="user_choice")`), so drawing revisions never silently overwrite it. "Standard" (no variant) is only possible before the build. |
| Needs your confirmation | `confirmations`, `confirm_entity`, `change_type`, `edit_entity(delete)` | The R-19a flags from extraction, highlighted in orange with a "?" on the drawing. Type change and delete only before the build. Build world stays enabled and shows the unconfirmed count. |
| Extend to reach both banks (R-20) | `confirmations` (`proposal_m`), `extend_bridge` | A bridge flagged `bridge_end_short_of_bank` gets the button "Extend to reach both banks (P m)" (before the build). The bridge is never lengthened without it. The interpretation keeps the drawn size in `provenance.drawn_size_m`; `create_world` builds the base revision with the drawn length and records the extension as a `size_m` user-choice override with provenance, so a revision with the same drawing keeps it (`plan_revision` diffs the new drawing against the base revision) and a redrawn length shows a conflict. Validated with `validate_r20.py` (below). |
| Read height notes (Gemma) | `read_height_notes`, `confirm_height` | Raw Gemma reply in the session folder (`notes/notes.gemma.json`), derived `notes.checked.json`; the inspector offers "Confirm suggested height" only when a suggestion exists. Not exercised by validate_ui4. |
| Show in Unreal Editor | `editor_show` | `EditorSync.sync` + `capture` through Unreal's own MCP server (R-15). Disabled, with the reason, when the editor does not answer on :8001. A sync is not a playtest. |
| Play it yourself | `play_world` | Non-blocking Unreal `-game` window. Not clicked by validate_ui4 (it would leave a window open). |
| Tester | `start_playtest(controller=both | both_jump)` | Walking tester = `both`, jumping tester = `both_jump` (default, `STUDIO_CONTROLLER`); 10 seeded runs per controller. |
| Revision | `plan_revision`, `apply_revision` | Ambiguous identity matches (R-14) are listed with cost and margin, and shape changes (R-12/R-13: river straight ↔ curved, outline added or removed; `revision_plan.json` `reshaped`) with the change; "Apply patch" stays disabled until "I checked the matches and shape changes" is ticked. Choices and edits kept by the patch are listed; a conflict offers "Apply, keep my edits". |
| Suggest fix | `suggest_bridge_fix`, `mcp_fix_call` | Proposes the R-20 bridge length `bridge_checks.proposed_length_m` (min length to reach both banks + 2 × 1.0 m; was "+ 5 m") and shows the same fix as a sketch-world `apply_scene_patch` call for the Kiro agent. The Studio does not run the agent. |

Needs: Ollama for the Gemma buttons, the SAM env on D: for hybrid mode, the built Unreal project for render/playtest/video, the open SketchWorld editor for "Show in Unreal Editor". Session data lives in `runtime/` (git-ignored).

## Validation runs

Validated 19 Nov 2026, `validate_ui4.py`, one run (session `7f926d6be5`), Chromium 1600 × 1000 against the restarted Studio, Unreal Editor open: 15/15 checks, no page errors, 87.3 s in the browser (render 23.6 s, each playtest 15.6 s until the page was idle, editor sync 0.185 s); the printed dict is saved as `validation/ui4_result.json`. Two earlier runs also passed all checks: one with an older flat choice-card layout (107.1 s) and one on the final UI before the script saved the extra `ui4_1a_flagged.png` screenshot and the JSON (85.7 s). Flow: drawing v3-A (code-drawn, not a real hand drawing) → CV interpretation → inspector shows "curved river: centerline polyline, 10 points, width 6.00 m (schema 3)" and the lake "outline polygon, 11 points" → forest_1 flagged "green area without drawn trees: forest, meadow or lawn?" → Confirm → terrain card Autumn → Build world → forest card Pine after the build (recorded as `user_choice` override) → real Unreal render (the render fixture carries terrain_1 autumn and forest_1 pine; screenshot `ui4_2_render.png`) → playtest r1 (both_jump, 10 runs, seed 0): PPO 10/10, reference 10/10 → Show in Unreal Editor: verified, 0 missing, 0 extra → revision with drawing v3-B: "No ambiguous matches", kept "terrain_1.variant (user_choice), forest_1.variant (user_choice)" → apply → playtest r2: PPO 10/10, reference 10/10 → timeline shows r1 and r2 badges → TR toggle shows the Turkish labels. Timings of each step are in `ui4_result.json`.

Re-run after the review fixes (19 Nov 2026, one run, session `b2aed0f54d`, restarted Studio, editor open, `STUDIO_VALIDATION_OUT=validation/review2_20261119`, so the run above is not overwritten): 15/15 checks, no page errors, 88.4 s; r1 and r2 PPO 10/10, reference 10/10; editor sync verified. Files: `validation/review2_20261119/`.

The older walk-throughs now click TR first and still pass (final UI code, one run each right after the 85.7 s run, exit 0, no page errors): `validate_ui.py` 63.1 s (drawing 2 → r1 both crossed 10/10 → drawing 2-B r2: PPO 0/10, fell at x = 13.6; reference 0/10, fell at x = 13.7 → suggested fix → r3 both 10/10, from `validation/ui_text.txt`); `validate_ui3.py` 57.0 s (RL chase video loads); `validate_ui2.py` 160.3 s (synthetic phone-style photo, Gemma, hybrid, render, playtest).

Earlier runs (old Turkish-only layout, kept for the record; their screenshots and `ui_text.txt`/`ui2_text.txt` were overwritten by the re-runs above and are restored unchanged from commit `87f53db` in `validation/before_ui4_87f53db/`, git blob hashes identical): 19 Nov 2026, Kroki 2 → CV 0.5 s → r1 → manual roof edit → both crossed → Kroki 2-B (river 6.78 → 18.72 m) → both fell → fix → both crossed; validate_ui2.py: Gemma read 'WORLD: 80 m x 60 m' (7.9 s), hybrid 56.2 s, 14 objects, render 37.5 s, both crossed.

R-28 light lab theme (19 Nov 2026, `validate_ui5.py`, Chromium 1600 × 1000, Unreal Editor open, one run each). Before, on the unchanged UI of `dcf43f9` (session `a6e511f9dd`, `validation/r28_before_20261119/`): the 15 ui4 checks passed, 14 of the 15 R-28 checks failed. After (session `cd836e2fba`, `validation/r28_after_20261119/`): 30/30 checks, no page errors in EN or TR, 90.3 s; r1 and r2 PPO 10/10, reference 10/10 (both_jump, 10 runs, seed 0); editor sync verified.

| Measure (1600 × 1000) | Before | After |
|---|---|---|
| Page height after the first playtest | 2,437 px | 1,923 px |
| Top of the World / Revise panels after the first playtest | 1,458 / 2,063 px | 738 / 1,311 px |
| Playtest table: "jumps" visible inside the panel | no | yes (no horizontal overflow) |
| Playtest table header lines (most) | 5 (height-based count, includes cell padding; the screenshot shows 4) | 2 (counted from rendered line boxes) |
| Variant labels on two lines | "Flower meadow", "Cobblestone" (EN), "Arnavut kaldırımı" (TR) | none (EN and TR) |
| Variant thumbnail | 64 px | 72 px |
| Empty world view | 320 px box with "Nothing here yet." | 126 px first-step hint naming the next action |
| Text elements below WCAG AA (empty page / after revision r2) | 24 of 63 / 4 of 191 | 0 of 65 / 0 of 192 |
| Title font, page background | Iowan Old Style fallback, `#f6f1e6` | Grenze Gotisch, `#f7f3e8` with a faint grid |

R-20 bridge length (19 Nov 2026, one run each, restarted Studio, Unreal Editor open): `validate_ui5.py` with `STUDIO_VALIDATION_OUT=validation/r20_ui5_20261119` (session `76ac93cadc`): 30/30 checks, no page errors, 92.3 s. `validate_r20.py` (`validation/r20_20261119/`, session `46923545ef`, Chromium 151, EN): 12/12 checks, no page errors, 18.4 s. Flow: drawing 2-B (synthetic, not a hand drawing) → Fast CV → bridge_1 listed with "bridge_end_short_of_bank: west end -3.911 m, east end -1.474 m over land (margin 1.0 m); extend to reach both banks: 23.484 m" → "Extend to reach both banks (23.48 m)" → Build world: base revision 13.541 m, effective 23.484 m, override `size_m` (user_choice) with provenance; inspector "23.5 × 2.3 m"; notebook entry → revision with the same 2-B drawing: no changes, kept "bridge_1.size_m (user_choice)" → Apply patch (no change to apply) → extension kept. The run found that "Apply patch" on a plan without operations raised an error; `apply_revision` now returns `no_change`.

Header parts at the end of the after run: CV, Unreal 5.8, PPO and Kiro MCP lit; SAM 3.1 and Gemma 4 not lit, because this flow uses Fast CV and never calls Gemma. The validator changed its line count method between the two runs (the before header count includes padding); the before screenshots `ui5_3_playtest_r1.png` and `ui5_1_choices.png` show the clipped "jumps" column and the split labels.

## Limits

- Selection is linked from the object list (and the confirmation list) to the drawing highlight and the inspector; clicking on the drawing image itself opens the zoom, it does not select.
- After a revision the left pane still shows the first drawing; the object list and inspector show the current world.
- The "train on this level" option (MCP `train_on_level`) has no Studio button yet.
- The ambiguous-match / shape-change checkbox and the "Apply, keep my edits" path were not exercised in Chromium: the drawing v3 a → b revision has no ambiguous matches, no shape change and no conflicts. The `reshaped` list is unit-tested in `test_pipeline.py` (straight → curved on a painted map); the Studio gate on it is not.
- The square tower does not appear in the editor viewport captures (its shadow does), so both tower thumbnails are crops of the `-game` render.
