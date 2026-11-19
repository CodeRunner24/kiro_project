# Tasks: Drawing intelligence v3

- [ ] 1. World store accepts geometry update fields (yaw_deg, path_m, width_m, tree_points_m, outline_m) that `revision.diff` already emits
  - _Requirements: R-03, R-11_
- [ ] 2. Contract v3 curved river: C++ parser + Python mirror, self-tests, fixture `curved_river.json`, terrain/water slices, terrain signature, spawn, automation test `SketchWorld.MVP.CurvedRiver`
  - _Requirements: 12.1–12.7_
- [ ] 3. Curved river in bridge checks, playtest start checks, bridge crossings, plots and overlays; one real Unreal playtest on `curved_river`
  - _Requirements: 12.8_
- [ ] 4. Contract v3 outlines on forest/lake: parser + mirror, fixture `outlines_v3.json`, polygon trees, lake slices, automation test `SketchWorld.MVP.OutlinePolygons`, overlays
  - _Requirements: 13.1–13.4_
- [ ] 5. Extraction: river from spans (straight or path), local-span bridge test, schema 3 only when needed
  - _Requirements: 12.9_
- [ ] 6. Outline extraction (CV forest; hybrid forest and lake)
  - _Requirements: 13.1_
- [ ] 7. Identity matching with `linear_sum_assignment`, cost, gate, ambiguous margin; Studio confirmation
  - _Requirements: 14.1–14.5_
- [ ] 8. End-to-end experiment `experiments/drawing_v3/` (code-drawn a/b with known truth → world → render → playtest → revision → match → apply)
  - _Requirements: R-12, R-13, R-14_
- [ ] 9. (stretch) House height from a written note
  - _Requirements: 13.5_
