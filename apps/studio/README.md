# Sketch World Studio

The whole product in one app (R-18, R-29): drawing → interpretation (Gemma scale note, CV or hybrid SAM 3.1 + Gemma geometry) → your choices and confirmations (R-19c) → versioned world → real Unreal render, live Unreal Editor view, "Play it yourself" → real RL playtest (learned PPO + hand-written reference, walking or jumping tester) → second drawing → patch → fix → re-test. English by default, with an EN/TR toggle in the header. The lab notebook (in Lab notes) logs every real step (its entries are in Turkish).

Worlds can have continuous dry terrain and branching brown roads. If interpretation leaves the river unresolved, confirm the river on the drawing or revision screen. After building a world, drag a point object on the drawing to move it. In Lab notes, use its inspector to enter a position, rotation and dimensions. Undo restores a previous world as a new revision. A redraw compares against the previous drawing so it preserves earlier edits to objects whose drawn geometry is stable.

When the red route crosses unsupported water, open the repair preview before playtest. Options can align and extend the drawn bridge, connect the route to an existing bridge, or add a bridge at the crossing. Approving an option creates a revision that can be playtested or undone. A red line interrupted by a deck or another mark is flagged as a disconnected route.

```powershell
./apps/studio/start.ps1               # http://localhost:3017
python apps/studio/validate_ui6.py    # R-29: full loop EN/TR + the fall -> fix -> re-test loop, monster-lab checks (STUDIO_VALIDATION_OUT, default validation/ui6/)
python apps/studio/validate_r20.py    # R-20 bridge extension kept across a revision (STUDIO_VALIDATION_OUT, default validation/r20_<date>/)
python apps/studio/make_thumbnails.py # re-capture the variant card thumbnails (needs the SketchWorld editor open)
```

After a playtest, open **Lab notes → Export playtest** to save the exact tested scene, route, seed, policy hashes and recorded outcomes. Re-run the downloaded JSON using the local Unreal installation:

```powershell
python -u apps/world_mcp/playtest_bundle.py path/to/level-r2-playtest.json
python -u apps/world_mcp/playtest_bundle.py path/to/level-r3-playtest.json --compare path/to/level-r2-playtest.json
```

The second command reruns the candidate revision and compares against the baseline's recorded scores. The terminal prints the Unreal job ID, progress and per-controller counts. The job folder contains `comparison.json`, `result.json` and the route plot. Comparison checks settings and fingerprints, and reports whether the sampled starts match. Bundles for the shipped frozen controllers can be shared with another checkout that has matching policy files.

The 22 Nov 2026 developer replay used [Studio's r2 export](validation/playtest_export_20261122/playtest_r2.json) and [r3 export](validation/playtest_export_20261122/playtest_r3.json). With the same sampled starts and seed 0, the Unreal replay produced 10/10 crossings for each controller against 0/10 on the recorded r2 baseline. [Comparison JSON](validation/playtest_export_20261122/replay_comparison.json) · [Unreal route plot](validation/playtest_export_20261122/replay_result.png)

`validate_ui.py` … `validate_ui5.py` target the pre-R-29 UI (Interpret / Build world panels, stepper, header parts) and are kept as history; they do not run against the R-29 Studio.

Look (R-29, concept M chosen by the user on 19 Nov 2026 from the mockups in `docs/design/ui_concepts_r29/`: concept B's monster, concept A's light lab, concept C's crossing meter; light, not dark). A light tiled lab wall (`#EEF2E6`, 64 px tiles), a white header with a copper pipe and four glass step bulbs (Draw, Bring to life, Test, Fix: done = green ✓, current = yellow glow, later = grey), the title in Creepster, all UI text in Fredoka and the monster's speech bubble in Patrick Hand (all SIL OFL 1.1, `assets/fonts/`). Shared styles and drawings (monster, head, bolt, gauge dial) are in `assets/lab/` and are used by the recorded demo too; `assets/studio.css` holds the Studio layout only. Every visible enabled text element passes WCAG AA contrast in `validate_ui6.py`.

The big monster on the left is the status. Its body parts are the technologies, each with a tag: hand = your drawing, eyes = computer vision, brain = Gemma 4 + SAM 3.1, heart = Unreal Engine 5.8, legs = PPO tester, arms = Kiro MCP tools. A part is grey until it has produced a real result in this session, glows yellow while its step runs, is green once done, and the legs turn red when the learned tester fell in the last test of the current revision. The monster sleeps until a drawing is interpreted, looks worried after a test where a tester did not cross every run, and smiles with lightning bolts when every tester crossed every run. The arms light only after a real sync through the Unreal Editor's MCP server (which the Kiro agent also uses); applying a fix in the Studio does not light them, because the Studio does not run the Kiro agent.

One screen at a time on the right, with the monster's speech bubble, one primary (green, lightning) button and the "Lab notes" expander (closed on every screen; a one-line summary says what is inside). A control that cannot run is not shown; its reason is shown as text (e.g. "Show in Unreal Editor: …" with "Check again"). The only disabled button on a screen is "Apply patch" while ambiguous matches or shape changes are not checked (R-14/R-12 gate).

| Screen (bulb) | Main content | Primary action | Lab notes |
|---|---|---|---|
| Draw (1) | The taped paper with the drawing and its tag ("Code-drawn example, not a hand drawing", "Image-generated example, not a hand drawing" or "Your photo"), upload, the example cards ("none is a real hand drawing") | Bring it to life (CV or hybrid interpretation) | World size, Gemma scale note, Fast CV / Hybrid, notebook |
| Bring to life (2) | The drawing with the extracted objects; "Needs your confirmation" (confirm, extend to reach both banks, change type, delete) | Build the world | Look cards per type, objects + inspector (material edit, height suggestion, provenance), height notes (Gemma), notebook |
| Test (3) | The world view (Unreal render, RL video, editor capture or playtest map, with small view pills), render / editor / play / video buttons, the bridge sketch and the 2D precheck line | Start playtest (Test again after a fix) | Tester choice (walking / jumping), looks, objects + inspector, quick roof edit, timeline, "Draw the next version" before a test, notebook |
| Test, result (3) | The playtest map with the fall points; crossing meter at k/N of the learned tester, the k/N lines "…, learned tester (PPO)" and "…, hand-written reference, not RL", "Why" with the bridge sketch after a learned fall, "The fix" with before/after sketches after a fix; the bubble says the plain result (`pipeline.playtest_verdict`) | Fix my bridge (when the learned tester fell and `suggest_bridge_fix` has a proposal), else Draw the next version | Job, seed, start jitter, the full results table (fall points, time, bridge crossings, jumps), test note, timeline, editor/video notes, looks, objects + inspector, notebook |
| Revise (3) | Upload the next drawing or an example; changes found, ambiguous matches / shape changes with the "I checked …" box, kept choices and edits, conflicts, the revision overlay | Apply patch (+ "Apply, keep my edits" on a conflict) | Match costs, notebook |
| Fix (4) | The bridge sketch now, the proposed length (R-20 rule), the visible note that the Studio applies the fix with the same world-store functions the sketch-world MCP tools call and does not run the Kiro agent | Apply the fix | The same fix as a sketch-world `apply_scene_patch` call for Kiro, notebook |

Panel → screen map from the R-28 page: Draw panel and examples → Draw; Interpret panel → Draw (button) + Lab notes (size, Gemma, method); drawing overlay → Bring to life; Objects + Inspector → Lab notes of Bring to life and Test; World panel → confirmations on Bring to life, look cards in Lab notes, Build on Bring to life; world view tabs and its four buttons → Test; Playtest panel → Test (button), result (meter, k/N lines), Lab notes (tester, table, note); Revise panel → Revise screen, suggest/apply fix → result and Fix screens; revision timeline and notebook → Lab notes. The Draw bulb opens the Draw screen again to pick another drawing; the current bulb returns to the world.

What each control runs (all in `pipeline.py`, no Reflex):

| Control | Code | Notes |
|---|---|---|
| Your choices (variant cards) | `set_variant` | Thumbnails are Unreal Editor viewport captures of the hand-written fixture `variants_v1.json` (two tower cards are crops of its `-game` render); `assets/variants/thumbnails.json` has the camera and sha256 of each. Before the build the choice is written into the interpretation with provenance `user_choice`; `create_world` and choices made after the build record it as a world-store override (`record_manual_edit(..., source="user_choice")`), so drawing revisions never silently overwrite it. "Standard" (no variant) is only possible before the build. |
| Needs your confirmation | `confirmations`, `confirm_entity`, `change_type`, `edit_entity(delete)` | The R-19a flags from extraction, highlighted in orange with a "?" on the drawing. Type change and delete only before the build (R-29: on the Bring to life screen). "Build the world" stays available and the unconfirmed count is shown. |
| Extend to reach both banks (R-20) | `confirmations` (`proposal_m`), `extend_bridge` | A bridge flagged `bridge_end_short_of_bank` gets the button "Extend to reach both banks (P m)" (before the build). The bridge is never lengthened without it. The interpretation keeps the drawn size in `provenance.drawn_size_m`; `create_world` builds the base revision with the drawn length and records the extension as a `size_m` user-choice override with provenance, so a revision with the same drawing keeps it (`plan_revision` diffs the new drawing against the base revision) and a redrawn length shows a conflict. Validated with `validate_r20.py` (below). |
| Read height notes (Gemma) | `read_height_notes`, `confirm_height` | Raw Gemma reply in the session folder (`notes/notes.gemma.json`), derived `notes.checked.json`; the inspector offers "Confirm suggested height" only when a suggestion exists. Not exercised by validate_ui4. |
| Show in Unreal Editor | `editor_show` | `EditorSync.sync` + `capture` through Unreal's own MCP server (R-15). When the editor does not answer on :8001 the button is not shown; the reason is shown as text with "Check again" (R-29). The sync note (verified, missing/extra, sha256) is in Lab notes. A sync is not a playtest. |
| Play it yourself | `play_world` | Non-blocking Unreal `-game` window. Not clicked by validate_ui4 (it would leave a window open). |
| Tester | `start_playtest(controller=both | both_jump)` | Walking tester = `both`, jumping tester = `both_jump` (default, `STUDIO_CONTROLLER`); 10 seeded runs per controller. |
| Revision | `plan_revision`, `apply_revision` | Ambiguous identity matches (R-14) are listed with cost and margin, and shape changes (R-12/R-13: river straight ↔ curved, outline added or removed; `revision_plan.json` `reshaped`) with the change; "Apply patch" stays disabled until "I checked the matches and shape changes" is ticked. Choices and edits kept by the patch are listed; a conflict offers "Apply, keep my edits". |
| Fix my bridge / Apply the fix (R-29; was "Suggest fix" / "Apply suggestion") | `suggest_bridge_fix`, `mcp_fix_call`, `apply_ops` | Offered on the result screen only when the learned tester fell and a proposal exists. Proposes the R-20 bridge length `bridge_checks.proposed_length_m` (min length to reach both banks + 2 × 1.0 m; was "+ 5 m") and shows the same fix as a sketch-world `apply_scene_patch` call for the Kiro agent. The Studio does not run the agent. |

Needs: Ollama for the Gemma buttons, the SAM env on D: for hybrid mode, the built Unreal project for render/playtest/video, the open SketchWorld editor for "Show in Unreal Editor". Session data lives in `runtime/` (git-ignored).

## Validation runs

R-29 monster lab (20 Nov 2026, one run each, restarted Studio, Unreal Editor open, Chromium 151, 1600 × 1000). `validate_ui6.py` with `STUDIO_VALIDATION_OUT=validation/r29_after_20261120` (sessions `31f4cbd890` for part A and `0f37a1a165` for part B): 34/34 checks, no page errors, 177.0 s in the browser (render 24.6 s; each playtest 9.5–12.5 s until the page was idle; editor sync 6.5 s, verified=True, 0 missing, 0 extra). Every measured screen (25 states, EN and TR, Lab notes closed) is 1000 px high, shows at most one primary button and no disabled button outside Lab notes, and has 0 text elements below WCAG AA (32–53 checked per state; 115 with Lab notes open on the Bring to life screen). Playtests (both_jump, 10 runs per controller, seed 0, 0.5 m start jitter; recorded, not asserted):

| Session, revision | Learned PPO tester | Hand-written reference (not RL) | Shown |
|---|---|---|---|
| `31f4cbd890` r1 (drawing v3-A, code-drawn) | 10/10, median 10.9 s sim | 10/10 | "It's alive! 10 of 10 runs crossed, for both testers." |
| `31f4cbd890` r2 (v3-B, code-drawn; no ambiguous matches; kept terrain_1.variant and forest_1.variant as user choices) | 10/10 | 10/10 | same |
| `0f37a1a165` r1 (drawing 2, code-drawn) | 10/10, median 10.0 s | 10/10 | same |
| `0f37a1a165` r2 (2-B, wider river, code-drawn; 13.5 m bridge, 18.7 m river, 2D precheck: does not reach a bank) | 0/10, 10 falls (last ground x 13.4–14.1 m) | 0/10, 10 falls | worried monster, red legs, "The tester fell into the river. 0 of 10 runs crossed.", meter at 0 of 10 |
| `0f37a1a165` r3 ("Apply the fix": bridge_1 → 23.5 m, min 21.5 m + 2 × 1.0 m) | 10/10, median 10.0 s | 10/10 | Fix bulb lit, "It's alive!", before/after bridge sketches |

The r2 fall and the r3 crossing are results of this world and route only; a fall does not prove a route impossible. `validate_r20.py` on the R-29 UI (`validation/r20_r29_20261120/`, session `ec40807338`): 12/12 checks, no page errors, 22.1 s; bridge_1 drawn 13.541 m, extended to 23.484 m as a `size_m` user choice and kept after the revision with the same 2-B drawing.

Earlier runs below target the pre-R-29 UI.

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
- After a revision the "not tested yet" world view falls back to the first drawing's overlay, and an earlier Unreal render stays shown until a new render; the object list and inspector show the current world.
- R-29 bubble and meter: the meter needle follows the learned tester only; the reference is shown as its own k/N line under it.
- The "train on this level" option (MCP `train_on_level`) has no Studio button yet.
- The ambiguous-match / shape-change checkbox and the "Apply, keep my edits" path were not exercised in Chromium: the drawing v3 a → b revision has no ambiguous matches, no shape change and no conflicts. The `reshaped` list is unit-tested in `test_pipeline.py` (straight → curved on a painted map); the Studio gate on it is not.
- The square tower does not appear in the editor viewport captures (its shadow does), so both tower thumbnails are crops of the `-game` render.
