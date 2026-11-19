# Tasks: Studio experience

- [x] 1. One-screen layout: stepper, drawing overlay, world view, inspector, revision timeline with badges; linked selection
  - _Requirements: 18.1, 18.2_
  - Done 19 Nov 2026 (validate_ui4.py, one run, 15/15 checks). Selection is linked object list -> drawing highlight -> inspector; clicking the drawing image does not select (open).
- [x] 2. EN default with TR toggle; old validate scripts click TR first; Reflex badge hidden
  - _Requirements: 18.3, 18.8_
  - Done: show_built_with_reflex=False in rxconfig.py; validate_ui.py / ui2 / ui3 click TR first and pass (one run each).
- [x] 3. Ambiguous-match confirmation, "Show in Unreal Editor", "Play it yourself", tester choice, "Suggest fix"
  - _Requirements: 18.4–18.7_
  - Done: editor button disabled with the reason when :8001 does not answer; 'Play it yourself' not clicked in Chromium (it leaves a window open).
- [x] 4. `validate_ui4.py` Chromium validation with screenshots
  - _Requirements: 18.9_
  - Done: apps/studio/validation/ui4_*.png, ui4_result.json.
- [x] 5. R-19c "Your choices" variant cards, "Needs your confirmation" list, choices stored as `user_choice` overrides, Chromium validation
  - _Requirements: R-19c.10–R-19c.13_
  - Done: world_store variant override with source user_choice + StoreTests test + test_pipeline.py; Chromium clicks Confirm and the terrain Autumn card, builds, picks Pine after the build; the render fixture carries both looks (ui4_2_render.png).
