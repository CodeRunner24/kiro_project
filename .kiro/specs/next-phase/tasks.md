# Tasks: Next phase

R-20 and R-28 have tasks; R-21 … R-27 are planned in `requirements.md` and the todo.

## R-20 Bridges come out too short

Experiment `experiments/bridge_length_r20/` (README, `RESULTS.html` in Turkish, raw `artifacts/before|after/`). Inputs: 12 code-drawn synthetic drawings (not hand drawings), 2 recorded hybrid outputs (not re-run), 22 tracked fixtures; one measurement run each, 0.05 m sampling; 29 bridges whose truth reaches both banks.

- [x] 1. Measure before any fix, per step (extraction A, scene JSON / 2D precheck B, Unreal build C: collision and rendered top), with the Unreal probe `SketchBridgeProbe` + `SketchWorld.R20.BridgeMeasure` (`mvp.ps1 -Action BridgeMeasure`).
  - _Requirements: 20.1_
  - Done (`15bcc77`, `02c4ce8`, `7b47f15`): the shortening step is the Unreal build, visually: "C engine visible vs engine collision" 29/29 bridges, median −6.8 m (−12.8 … −3.8 m). Collision = scene length within one step (0/29). Extraction 1/29 > 0.25 m (drawing 3: 14.812 vs 15.2 m). Over land the deck top (z 0) was coplanar with the terrain on 29/29 and under the river's sand strips; visible over land 0.0 m at both ends on 29/29.
- [x] 2. One bridge rule: yaw-aware `bridge_checks`, `bank_margin_m` 1.0, `proposed_length_m` = `min_length_to_reach_both_banks_m` + 2 × 1.0 m, `end_short_of_bank` (margin along the deck axis); flag `bridge_end_short_of_bank` in CV and hybrid extraction with the proposal in `provenance.bridge_end_check`; never lengthened silently.
  - _Requirements: 20.2, 20.6_
  - Done (`8d83753`, axis fix `c888c93` after the after run showed the 10° drawing 2-B extension still flagged at 0.985 m in x): new tests `test_bridge_r20.py` (7), 3 in `test_extract.py`. After run: 2 drawings flagged (drawing 2-B, painted `river_half=130`), none of the drawings that reach both banks.
- [x] 3. User choice: `size_m` overridable only on a bridge with `source="user_choice"`, provenance in `override_provenance.json` / `inspect_world.user_override_provenance`; Studio "Extend to reach both banks (P m)" before the build; base revision keeps the drawn length; `plan_revision` diffs against the base, so the same drawing keeps the choice and a redrawn length conflicts. Suggest fix uses `proposed_length_m` (was + 5 m).
  - _Requirements: 20.2, 20.3_
  - Done (`8d83753`, `e7fdcad`): 2 tests in `test_pipeline.py`. Chromium `validate_r20.py` (session `46923545ef`): 12/12 checks, no page errors: drawing 2-B flagged, extended 13.541 → 23.484 m, base 13.541 m, effective 23.484 m, kept after a revision with the same drawing. `validate_ui5.py` 30/30, no page errors (`apps/studio/validation/r20_ui5_20261119/`).
- [x] 4. Unreal: NoCollision visual deck top over the full deck (top z 0.03 m, above the terrain and the 0.012 m sand strips), collision unchanged; automation test `SketchWorld.MVP.BridgeDeckEnds` (deck ends of baseline, drawing_3, curved_river, drawing_v3_a: terrain under the end, bridge collider hit, bridge topmost ≥ 0.01 m; gap_bridge east end over the water gap).
  - _Requirements: 20.4_
  - Done (`4c57409`): `mvp.ps1 -Action Build` exit 0, `-Action Test` exit 0, 11 tests, 0 failed. The test checks the bridge-only trace, because the collision tops of deck and terrain are coplanar (the scene-wide trace reported `terrain_1` at two of the eight deck ends before).
- [x] 5. Re-measure after the fix and playtest the affected scenes (real Unreal, both_jump, 10 runs, seed 0; reactive_jump is a hand-written reference, not RL).
  - _Requirements: 20.5_
  - Done (`e7566e3`): coplanar deck/terrain 29/29 → 0/29; visible over land at both ends 0/29 → 29/29 (drawing v3-B visible 8.0 → 13.55 m of 13.95 m collision); remaining "visible vs collision" deviation 8/29, median −0.2 m, max −0.5 m, all under route markers (NoCollision game layer). Playtests before → after: drawing_3 `79ce8dc0…` → `402fb79a…` ppo_jump 10/10 → 10/10, reactive_jump 10/10 → 10/10; drawing_v3_a `b936cff6…` → `ad7eeb64…` 10/10 → 10/10 both; gap_bridge `71109f98…` → `e0f9a219…` 10/10 → 10/10 both; drawing 2-B as drawn `cd0a7adf…` → `b9447d5c…` 0/10 → 0/10 both (never lengthened by itself); drawing 2-B with the user's extension `bd2113d1…` ppo_jump 10/10, reactive_jump 10/10.
- [x] 6. Same rule in `world-tools.md`, `.kiro/agents/level-doctor.md`, `docs/KIRO.md`, the MCP and Studio READMEs and the scene-contract steering.
  - _Requirements: 20.6_
  - Done. The Level Doctor custom agent has still not been run in an IDE session.
- Limits: synthetic inputs only; one measurement run and one playtest seed per case; the drawing 2-B extension is one scene.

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
