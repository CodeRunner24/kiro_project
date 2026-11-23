# Design: Scene contract → editable Unreal world

## Overview
```mermaid
flowchart LR
  A[Scene JSON<br/>Content/Scenes/*.json] --> B[FSketchSceneParser::Parse]
  B -->|error| X[Reject, keep current world]
  B --> C[ASketchWorldBuilder::ApplyJson]
  C --> D{entity id known?}
  D -->|no| E[Spawn ASketchEntity]
  D -->|yes, signature changed| F[Configure existing actor]
  D -->|yes, same signature| G[Leave unchanged]
  E & F & G --> H[FSketchApplyResult<br/>created/updated/unchanged]
```

## Components (`unreal/SketchWorld/Source/SketchWorld/`)
| Component | Responsibility |
|---|---|
| `SceneDefinition.{h,cpp}` | Parse + validate JSON into `FSketchSceneDefinition` (meters). Single source of contract rules. `ImageToWorldM` maps pixels → meters. |
| `SketchEntity.{h,cpp}` | One actor per entity: `Body`, `Secondary` (second terrain bank), `Roof`. Stores `SourceId` and a geometry/material `Signature`. |
| `SketchWorldBuilder.{h,cpp}` | Material catalog, `Entities` map by id, revision ordering, apply/reset, world boundaries and spawn location. Editor buttons Apply Baseline / Revision / Reset. |
| `SketchCharacter` | First-person walker (WASD, mouse, Space; R = revision, B = reset, Home = spawn). |
| `SketchWorldTests.cpp` | Automation tests: `ImportRevisionAndPreservation`, `BoundsScaleAndValidation`, `TwoDrawingsAndMeters`. |
| `Scripts/mvp.ps1` | Build / Setup / Test / Play / Capture / Drawings actions. |
| `scripts/kiro_checks.py` | Python mirror of the parser for fast hook checks; self-tests reject known-bad mutations. |

## Data model (schema_version 1)
- Root: `schema_version`, `scene_revision`, `base_revision`, `units`, `world_size_m[2]`, `image_mapping`, `original_prompt`, `description`, optional `scale_source`, `source_image`, `entities[]`.
- Entity: `id`, `type ∈ {terrain, river, house, bridge}`, `center_m[3]`, `size_m[3]`, `material_type ∈ {grass, water, brick, wood, mud, stone}`, `drawing_color`, `description`.
- Coordinates: image top-left (0,0) → world (0,0); X right, Y down, Z up. Unreal cm = meters × 100.

## Key decisions
- **Identity is `id`, not label.** Labels change between drawings; ids are kept by the extraction step.
- **Signature-based update.** Only actors whose geometry/material signature changed are reconfigured; this is what keeps the manual roof edit on unrelated revisions.
- **Catalog, not paths.** The model suggests a semantic `material_type`; the C++ catalog maps it to a real asset. Paths in input are rejected.
- **No hidden floor under water.** A walker that misses the bridge really falls; RL failures are physical.
- **Runtime generation.** The map is saved empty; the builder generates on BeginPlay. Do not save generated actors into the map.

## Error handling
Parse errors return a message and leave the current world untouched. Out-of-order revisions are rejected unless `ResetToBaseline` is called explicitly (reset discards manual edits on generated actors).

## Testing strategy
- Fast (hook): `python scripts/kiro_checks.py --scenes` validates all 12 fixtures and self-tests the validator.
- Engine: `mvp.ps1 Test` runs the 3 automation tests (identity, idempotency, preservation, catalog, scale, collision queries).
- Visual: `mvp.ps1 Capture` / `Drawings` saves real renders before/after revision and a scripted walk probe (`Validation/walk_probe.json`). The walk probe is a scripted input, not RL.

## Known limits
Flat terrain, one straight river, box house/bridge. No polygons/splines, height, forest/road generator, property-level conflict resolution, persistence across sessions, or undo.
