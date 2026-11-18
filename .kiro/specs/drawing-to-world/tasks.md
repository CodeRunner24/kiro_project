# Tasks: Drawing → playable Unreal world

- [x] 1. Schema v2 in C++ parser + Python mirror: forest, road (`path_m`, `width_m`), `yaw_deg` with rotated bounds; 3 new validator self-tests
  - _Requirements: 1.1–1.4_
- [x] 2. Unreal: runtime parts, seeded forest trees, road strips, house/bridge yaw about own center; signature includes new fields
  - _Requirements: 3.1–3.3_
- [x] 3. CV extractor `apps/sketch_to_world/extract.py` + provenance merge with Gemma record
  - _Requirements: 2.1, 2.3, 2.4, 2.5_
- [x] 4. Unit tests on painted synthetic maps (5) — caught the red route lengthening the bridge by 1.2 m; fixed with vertical-only closing
  - _Requirements: 2.2, 2.4_
- [x] 5. Combined drawing → `drawing_combined.json` (6 entities, 29-point route) → MCP world → real Unreal playtest: PPO and reference controller both crossed (terrain → bridge → terrain)
  - _Requirements: 4.1_
- [x] 6. Real Unreal render of the generated world (`experiments/drawing_to_world/artifacts/unreal/`)
  - _Requirements: 4.2_
- [x] 7. Unreal automation tests green after the yaw change (3/3; tests now read world location)
- [ ] 8. Perspective / third-person capture camera and `capture_view` MCP tool
- [ ] 9. Curved river and forest polygons (schema v3)
- [ ] 10. Revision from a second drawing (river widened in the drawing) → patch, RL fail, Kiro fix, RL pass
- [ ] 11. SAM 3.1 masks as alternative geometry source; compare with CV on the same image
- [ ] 12. Real human drawing + phone photo set
