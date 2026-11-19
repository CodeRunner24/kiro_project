# Design: Drawing intelligence v3

```mermaid
flowchart LR
  D[Drawing] --> X[extract.py / hybrid.py<br/>river spans, outlines]
  X --> S[Scene JSON<br/>schema 3 only when a v3 field is used]
  S --> P[FSketchSceneParser::Parse<br/>+ kiro_checks.validate_scene]
  P --> U[ASketchEntity::Configure<br/>slices, polygon sampling]
  S --> W[world_store<br/>river_x_at, bridge_checks]
  W --> T[playtests<br/>local river center]
  A[Drawing a] --> M[revision.match<br/>linear_sum_assignment]
  B[Drawing b] --> M --> R[patch ops with kept ids]
```

## Decisions (from the overnight plan, section 1)
- **Curved river:** an ordered centerline `path_m` from y=0 to y=world height with strictly increasing y (path_m monotonic in y), plus one constant `width_m`. Only `schema_version 3` allows it. `center_m`/`size_m` stay as the bounding box, so all bbox rules still hold. Unreal builds the terrain and the water as horizontal slices of cube primitives (slice height clamp(H/160, 0.25, 2.0) m). Reasons: exact collision, no new module, RL floor ids stay `terrain_1`, and straight rivers keep the old two-box code path exactly. Constant width is a recorded limit; the measured width range is reported.
- **Outlines:** `outline_m` (3..64 points, schema 3) on forest and lake. Forest trees are sampled inside the polygon. A lake is built as water slices with inset collider slices.
- **Extraction emits schema 3 only when it uses a v3 field.** Curve threshold: the straight-approximation max error is > 1.0 m.
- **Identity matching:** `scipy.optimize.linear_sum_assignment` per type. Cost = center distance + 0.5 × L1 footprint size difference, gated at 8 m. A match is `ambiguous` when the second-best cost is < 1.5 m above the best. Studio asks for confirmation on ambiguous matches.
- **House height:** a stretch item. A separate Gemma call reads written notes and its raw output is kept. Code parses the number, and the user must confirm it. The hybrid verify prompt is not changed, because changing it would risk the measured 0.95 IoU.

## Contract rules (both mirrors, same order and messages)
Placed immediately before the `asset_path` check:
1. `path_m only on road, fence or river`
2. `River path_m requires schema_version 3: 2..200 points from y=0 to y=world height with increasing y, width_m 0.5..200, land on both banks` (also requires the bbox to enclose path + width)
3. `outline_m only on forest/lake (schema_version 3): 3..64 [x, y] points inside the world`

The schema check message becomes `Require schema_version 1, 2 or 3, units=meters, bounded integer revision/base_revision`.

## Unreal
| Part | Straight (no path/outline) | v3 |
|---|---|---|
| Terrain | two boxes left/right of the river bbox (unchanged) | slices Dy = clamp(H/160, 0.25, 2.0); left box [0, x−w/2], right box [x+w/2, W] at the slice mid; each slice 2 % taller to avoid seams; collision on |
| River water | one box | per-segment rotated boxes along `path_m` (length L + 0.5·w), NoCollision |
| Forest | ellipse sampling | seeded sampling in the outline bbox, even-odd `PointInPolygon`, ≥ 0.8 m from the bbox edges |
| Lake | cylinder | slices Dy = clamp(bboxH/80, 0.25, 1.0); per x-interval a visual water box (NoCollision) and a hidden collider (z 0.75, height 1.5, inset 0.4 m) |

The terrain signature uses `River->Signature()`, so a path change rebuilds the terrain. Spawn uses the minimum left bank edge over the path.

## Python consumers
`world_store.river_x_at(river, y)` and `river_half_width(river)` give the local center and half width; `bridge_checks`, `playtest.start_problem`, `playtest_worker.bridge_crossings`, `playtest_worker.plot` and `pipeline.overlay` use them.

## Testing
- `scripts/kiro_checks.py` self-tests: river path in schema 2, path not increasing, path touches edge, path_m on house, outline on house, outline too short.
- Fixtures `curved_river.json`, `outlines_v3.json`.
- Unreal automation tests `SketchWorld.MVP.CurvedRiver`, `SketchWorld.MVP.OutlinePolygons`.
- `apps/world_mcp/test_curved.py`; a real Unreal playtest on `curved_river` (both controllers).
- Extraction: S-curve painted map (centerline mean error < 0.5 m, width within 0.3 m); concave blob outline IoU ≥ 0.85; matching near-swap and ambiguous tests.
