# Design: Drawing → playable Unreal world

```mermaid
flowchart LR
  P[Drawing / photo] --> R[Map frame + rectify<br/>photo_path]
  R --> G[Gemma4:12b<br/>types, descriptions,<br/>materials, scale note]
  R --> C[CV extractor<br/>apps/sketch_to_world/extract.py]
  G --> M[merge_semantics<br/>provenance]
  C --> M --> V[validate_scene<br/>schema v2]
  V --> F[Content/Scenes/*.json]
  F --> W[MCP world store]
  W --> U[Unreal builder<br/>trees, road, yaw]
  U --> T[run_playtest<br/>PPO + reference]
  T --> K[Kiro agent proposes fix<br/>apply_scene_patch]
  K --> W
```

## CV extractor (`apps/sketch_to_world/extract.py`)
| Object | Mask | Geometry |
|---|---|---|
| River | blue HSV, union of components (the deck splits it) | per-row extents → median center and width (straight box) + max approximation error |
| Bridge | tan HSV, opening (removes road highlights), vertical-only closing (fills the red stripe) | min-area rectangle crossing the river → center, length, width, yaw |
| House | yellow HSV + adjacent tan roof | bbox footprint; height = app default 3 m |
| Forest | green HSV closed | bbox (ellipse footprint in Unreal) |
| Road | brown HSV outside house/forest/bridge boxes | Zhang-Suen skeleton → spur pruning → ordered centerline → approxPolyDP; width = area / length |
| Route | red HSV | shared skeleton/ordering; left end first |

## Unreal (`SketchEntity.cpp`)
- `AddPart` creates runtime mesh components (`Extra`), destroyed and rebuilt on reconfigure.
- Forest: `FRandomStream(GetTypeHash(id))`, count = area/10 (3..80), trunk cylinder + crown sphere.
- Signature includes yaw, road width and path so revisions only touch changed actors.

## Testing
- `apps/sketch_to_world/test_extract.py`: painted synthetic maps with known geometry (river center/width, bridge length, tilted bridge yaw, forest size, road width/path, route order), missing river, branched road, provenance.
- `scripts/kiro_checks.py` self-tests include yaw on river, road without path, road outside world.
- Unreal automation tests (3) after the C++ change.
- End to end: `experiments/drawing_to_world/run.py` → MCP world → `run_playtest`.
