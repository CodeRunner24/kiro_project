---
inclusion: fileMatch
fileMatchPattern: ["unreal/SketchWorld/Content/Scenes/*.json", "unreal/SketchWorld/Source/**/*", "scripts/kiro_checks.py", "**/combined*.json"]
---
# Scene contract (schema_version 1, 2, 3)

Authoritative parser: #[[file:unreal/SketchWorld/Source/SketchWorld/SceneDefinition.cpp]]
Python mirror used by hooks: `scripts/kiro_checks.py` → `validate_scene()`. Change both in the same commit, with the same rule order and the same error messages, and add a negative case to `self_test()` for every new rule.

- Units are meters; Unreal converts m → cm. X right, Y down, Z up. `world_size_m` is 10..1000 per axis and comes from the user or a confirmed drawing note, never guessed.
- `schema_version` is 1, 2 or 3. Use the lowest version that the scene needs: extraction emits 3 only when it uses a v3 field.
- Entity `id` is stable identity across revisions; labels are not identity. Re-applying the same revision must not create actors.
- Allowed `type`: terrain, river, house, bridge, forest, road, rock, fence, lake, tower, hill, and (R-19b, any schema) ground regions meadow, field, sand (NoCollision layer on the terrain) and point props windmill, watermill, well, tent, stall (simple box collision over `size_m`) and campfire, lamp (NoCollision). Exactly one terrain (matching the world bounds at z=0) and one river crossing the full Y extent with land on both banks.
- Allowed `material_type`: grass, water, brick, wood, mud, stone.
- Optional fields: `yaw_deg` (-180..180, house/bridge/tower/rock; rotated footprint stays inside the world); `path_m` + `width_m` on road (width 0.5..20) and fence (`path_m` only); `tree_points_m` (forest, up to 200 points); hill height ≤ 0.35 × footprint.
- v3 fields (schema 3 only):
  - `path_m` on river: 2..200 points from y=0 to y=world height with strictly increasing y, one constant `width_m` 0.5..200, land on both banks at every point. `center_m`/`size_m` stay the bounding box and enclose path + width. `path_m` is allowed only on road, fence or river.
  - `outline_m` on forest, lake, meadow, field or sand: 3..64 finite [x, y] points inside the world.
- Optional `variant` (any schema, R-19b), a fixed per-type enum; absent = default look; anything else is the error `variant for <type> must be one of: <list>`. terrain/meadow: lawn | meadow_flowers | dry_grass | autumn | haunted (R-32); forest: oak | pine | autumn | mixed | haunted (R-32); house: wood | stone | brick; bridge: wood | stone; road: dirt | cobble; tower: stone_square | hexagon. Variants change materials/models only, never collision.
- Optional top-level `route_m` (any schema, R-16): absent or `[]`, or 2..500 finite [x, y] points inside the world. Unreal turns it into a start pad, checkpoints every 8 m and a goal beacon (all NoCollision, not entities); the pawn spawns at the first point, unless that point is on water (outside a bridge) or inside a house: then it spawns at the bank, the level's default spawn (`ASketchWorldBuilder::IsBlockedStart`, the same water/house rule as the playtest's `start_problem`).
- Optional top-level `time_of_day` (any schema, R-32): `"day"` or `"night"`, absent = day; anything else is the error `time_of_day must be day or night` (checked after `route_m`). Night changes only the level lights and fog (moonlight, low sky light, denser fog), never collision. Extraction sets it from a drawn yellow moon disc (with top-level `theme_provenance`) or a 'night' legend label.
- The app maps `material_type` → catalog → real Unreal material. `asset_path` / `material_path` are forbidden; models never produce file paths.
- Keep observed color (`drawing_color`) separate from requested material (`material_type`): brown is a color, mud is a material.
- `original_prompt` is the user's unmodified prompt (may be empty). Model prompts and raw responses live in experiment artifacts, not here.
- User overrides (e.g. a manually changed roof material) are preserved across unrelated revisions. A bridge `size_m` may be an override only as the user's choice "extend to reach both banks" (`source="user_choice"`, provenance in `override_provenance.json`, R-20); the generated base keeps the drawn length and a bridge is never lengthened silently.
- Collision stays simple primitives, so RL sensors see the same world; visual-only parts have no collision.
