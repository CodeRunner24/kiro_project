---
inclusion: fileMatch
fileMatchPattern: ["unreal/SketchWorld/Content/Scenes/*.json", "unreal/SketchWorld/Source/**/*", "scripts/kiro_checks.py", "**/combined*.json"]
---
# Scene contract (schema_version 1)

Authoritative parser: #[[file:unreal/SketchWorld/Source/SketchWorld/SceneDefinition.cpp]]
Python mirror used by hooks: `scripts/kiro_checks.py` → `validate_scene()`. Change both in the same commit.

- Units are meters; Unreal converts m → cm. `world_size_m` is 10..1000 per axis and comes from the user or a confirmed drawing note, never guessed.
- Entity `id` is stable identity across revisions; labels are not identity. Re-applying the same revision must not create actors.
- Allowed `type`: terrain, river, house, bridge (MVP). Allowed `material_type`: grass, water, brick, wood, mud, stone.
- The app maps `material_type` → catalog → real Unreal material. `asset_path` / `material_path` are forbidden; models never produce file paths.
- Keep observed color (`drawing_color`) separate from requested material (`material_type`): brown is a color, mud is a material.
- `original_prompt` is the user's unmodified prompt (may be empty). Model prompts and raw responses live in experiment artifacts, not here.
- User overrides (e.g. a manually changed roof material) are preserved across unrelated revisions.
