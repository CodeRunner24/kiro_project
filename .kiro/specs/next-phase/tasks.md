# Tasks: Next phase

Only R-28 has tasks so far; R-20 … R-27 are planned in `requirements.md` and the todo.

## R-28 Light "Frankenstein lab" Studio theme and layout fixes

Measured with `apps/studio/validate_ui5.py` (Chromium 1600 × 1000, Unreal Editor open, one run each, 19 Nov 2026). Before: unchanged UI of `dcf43f9`, `apps/studio/validation/r28_before_20261119/` (15/15 ui4 checks, 1/15 R-28 checks). After: `apps/studio/validation/r28_after_20261119/` (30/30 checks, no page errors in EN or TR, 90.3 s).

- [x] 1. Light lab palette and Frankenstein cues in `apps/studio/assets/studio.css`: parchment lab-paper background with a faint grid, lab-green accents, bolt grey, a little electric blue; stitched seam and four rivets on every card; lightning icon on the stepper's active step; Grenze Gotisch (SIL OFL 1.1, `apps/studio/assets/fonts/`, recorded in `docs/ASSETS.md`) for the app title and section titles only. Radix "grass" solid buttons darkened to `#2f6b3a` so white button text reaches AA.
  - _Requirements: 28.1_
  - Done: background `#f7f3e8`, title font Grenze Gotisch, body font unchanged; text elements below WCAG AA: 0 of 65 on the empty page and 0 of 192 after revision r2, EN and TR (before: 24 of 63 and 4 of 191, among them white text on the grass buttons at 3.03:1 and faded locked panels at 2.12:1).
- [x] 2. Header chimera: CV, SAM 3.1, Gemma 4, Unreal 5.8, PPO, Kiro MCP as stitched-on pieces (`#part-*`), lit by `S.parts` (blue pulse while the step runs, green once it produced a real result in this session: CV after an interpretation, SAM 3.1 after a hybrid one, Gemma after a Gemma answer, Unreal after a render/playtest/video/editor capture, PPO after a playtest or video, Kiro MCP after an editor sync through the Unreal Editor's MCP server). Tooltips say what each part does; the MCP tooltip says the Studio does not run the Kiro agent.
  - _Requirements: 28.2_
  - Done: all six idle on the empty page; CV lit after the CV interpretation; CV, Unreal 5.8, PPO and Kiro MCP lit at the end; SAM 3.1 and Gemma 4 stay unlit because the flow uses Fast CV and no Gemma call. The running (blue) state was not captured in a screenshot.
- [x] 3. Layout: Interpret moves to the left column; center = world view (image max 430 px), World panel full width, Playtest | Revise side by side; stepper items scroll to their panel. Playtest table transposed (one column per tester, one row per measure). Variant cards 72 px thumbnails, labels on one line. Empty world view replaced by a first-step state that names the next action.
  - _Requirements: 28.3_
  - Done: after the first playtest the page is 1,923 px (before 2,437), World starts at 738 px (before 1,458) and Revise at 1,311 px (before 2,063); "jumps" inside the panel, no horizontal overflow, at most 2 header lines (before: "jumps" cut, headers up to 4 lines in the screenshot); no variant label on two lines in EN or TR (before: "Flower meadow", "Cobblestone", "Arnavut kaldırımı"); empty world view 126 px with the next step (before: a 320 px box with "Nothing here yet.").
- [x] 4. No data or behaviour change: same `pipeline.py` calls and labels (learned PPO vs hand-written reference, synthetic inputs). Overnight review note 3 closed in the same Studio code: a shape change from `plan_revision` (now listed in `revision_plan.json` `reshaped`) gates "Apply patch" with the same checkbox as ambiguous matches.
  - _Requirements: 28.4, 18.4_
  - Done: playtest results identical in kind before and after (r1 and r2: PPO 10/10, reference 10/10, both_jump, 10 runs, seed 0); labels "PPO (learned)" / "Reference (hand-written, not RL)" and "none is a real hand drawing" unchanged. `test_pipeline.py` covers the `reshaped` list (straight → curved on a painted map); the Studio gate itself was not exercised in Chromium (the v3 a → b revision has no shape change).
- [x] 5. `apps/studio/validate_ui5.py`: the validate_ui4 flow plus R-28 measurements in EN and TR (background luminance, title font, zap icon, parts, page height and panel tops, table clipping and header lines, label lines, first-step state, WCAG AA contrast of every visible enabled text element). Before run on the old UI and after run on the new one, screenshots and `ui5_result.json` under `apps/studio/validation/`.
  - _Requirements: 28.5_
  - Done: before 16/30 checks (session a6e511f9dd, 89.3 s), after 30/30 (session cd836e2fba, 90.3 s), no page errors in either. The line count was switched from element height to rendered line boxes between the two runs (the before header count of 5 includes cell padding).
