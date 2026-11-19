# Requirements: Drawing intelligence v3 (curved river, outlines, identity)

Covers R-12, R-13 and R-14. Builds on R-01, R-03, R-11 (`drawing-to-world`, `drawing-interpretation`).

## Introduction
Scene contract v2 can only describe a river as a straight strip and forests/lakes as boxes or ellipses. Revisions match entities by id only, so a redrawn object that moved gets a new identity. This spec adds a curved river, outline polygons and identity matching across drawing revisions, in the C++ parser, the Python mirror, the Unreal builder and the extractor.

## Requirement 12 — Curved river (R-12)
**User story:** As a user, I want a wavy river in my drawing to become a wavy river in Unreal, so the crossing test checks the river I drew.

#### Acceptance criteria
1. WHEN a river has `path_m` THEN the scene SHALL use `schema_version 3`; schema 1/2 scenes with `path_m` on a river SHALL be rejected.
2. WHEN a river has `path_m` THEN it SHALL have 2..200 finite points inside the world, the first at y = 0 and the last at y = world height, with strictly increasing y.
3. WHEN a river has `path_m` THEN it SHALL have one constant `width_m` 0.5..200, and every point SHALL leave land on both banks (x − width/2 > 0 and x + width/2 < world width).
4. `center_m`/`size_m` SHALL stay the river's bounding box and SHALL enclose the path plus its width, so every existing bbox rule still holds.
5. `path_m` SHALL be allowed only on road, fence or river.
6. WHEN Unreal builds a path river THEN the terrain SHALL be horizontal slices of collision boxes whose gap follows the centerline; a line trace inside the channel SHALL hit nothing and a trace on the bank inside the bbox SHALL hit terrain.
7. Straight rivers (no `path_m`) SHALL keep the existing two-box code path exactly.
8. Bridge checks, playtest start checks, bridge crossing detection and overlays SHALL use the local river center and width at the bridge's y.
9. WHEN extraction finds a river whose straight approximation has a max error > 1.0 m THEN it SHALL emit `path_m` and schema 3; otherwise the scene stays schema 2.

## Requirement 13 — Forest and lake outlines (R-13)
**User story:** As a user, I want an L-shaped forest or a lake with a bay to keep its shape.

#### Acceptance criteria
1. `outline_m` SHALL be allowed only on forest and lake, only with `schema_version 3`, as 3..64 finite [x, y] points inside the world.
2. WHEN a forest has `outline_m` and no `tree_points_m` THEN generated trees SHALL lie inside the polygon (seeded by the entity id), with count clamp(round(area/10), 3, 80).
3. WHEN a lake has `outline_m` THEN Unreal SHALL build water slices plus inset collider slices; a trace in a notch (inside the bbox, outside the polygon) SHALL hit nothing.
4. Overlays and playtest plots SHALL draw outline polygons when present.
5. (stretch) House height from a written note: a separate Gemma call reads the note; its raw output is kept; code parses the number and the user confirms it. The hybrid verify prompt is not changed.

## Requirement 14 — Identity matching across revisions (R-14)
**User story:** As a user, I want a house I moved slightly in the new drawing to keep its id and my manual edits.

#### Acceptance criteria
1. WHEN two drawings are compared THEN entities SHALL be matched per type with `scipy.optimize.linear_sum_assignment`.
2. Cost SHALL be center distance + 0.5 × L1 footprint size difference, gated at 8 m (no match above the gate).
3. A match SHALL be marked `ambiguous` when the second-best cost is < 1.5 m above the best.
4. WHEN a match is ambiguous THEN Studio SHALL ask the user to confirm before applying.
5. Matched entities SHALL keep their id, so overrides and history stay attached.

## Requirement 19 — Richer drawing vocabulary and human in the loop (R-19)
User request (19 Nov 2026): strengthen drawing → game, allow many more things in the drawing, ask the user to confirm some detected things, and let the user pick variants afterwards (for example a green area → lawn, flower meadow, dry grass or autumn).

**User story:** As a user, I want to draw more kinds of things through the legend, confirm what the system was unsure about, and choose how each region looks.

#### R-19a — Extraction (FEAT-002)
1. WHEN the drawing has a legend THEN Gemma SHALL read each legend label, and code SHALL map it to a catalog type with a fixed synonym table (for example 'meadow', 'flowers' → meadow; 'field', 'wheat' → field; 'sand', 'beach' → sand; windmill, watermill, well, campfire, tent, lamp/lantern, market/stall).
2. IF a label has no confident mapping THEN it SHALL become a question for the user, never a silent guess.
3. Every extracted entity SHALL carry `needs_confirmation` and `confirmation_reason` (Gemma rejected or unsure, tiny mask, unmapped label, ambiguous identity match from R-14, ambiguous region type) in the derived interpretation, not in raw model output.
4. One end-to-end run on a new code-drawn drawing (labelled synthetic) with at least 4 new legend symbols SHALL record per-object IoU/center error, the flagged items and reasons, model id, settings and timings.

#### R-19b — Contract and Unreal (FEAT-003)
5. Entities MAY carry `variant` from a fixed per-type enum (terrain/meadow: lawn | meadow_flowers | dry_grass | autumn; forest: oak | pine | autumn | mixed; house: wood | stone | brick; bridge: wood | stone; road: dirt | cobble; tower: stone_square | hexagon). Absent = current look; an unknown value SHALL be a contract error listing the allowed values. Both mirrors change in the same commit.
6. New types SHALL include at least meadow, field and sand ground regions (outline_m or box, NoCollision visual layer on the terrain) and windmill, watermill, well, campfire, tent, lamp and stall point props from the staged CC0 Kenney kits.
7. The spec SHALL record per type whether it blocks movement (building-size props get simple box collision; small props are NoCollision), because collision changes RL results.
8. Unreal SHALL render each variant differently; an automation test SHALL cover every variant value and new type; a drawing_3 playtest SHALL show unchanged outcomes when only NoCollision variants change.

**Decisions recorded for R-19b (implemented in FEAT-003):**
- Collision rule (7): windmill, watermill, well, tent, stall block walking with one simple box over `size_m` (they are solid at a person's scale; RL wall rays see them). campfire and lamp are NoCollision (small or thin). meadow, field and sand are NoCollision layers 2 cm thick on the terrain; walking collision stays the terrain. Every `variant` changes materials or visual models only; collision is identical for all values.
- `variant` and the new types are allowed in any schema version (they are not geometry fields); `outline_m` on meadow/field/sand needs schema 3 like on forest/lake. No `yaw_deg` on the new props yet.
- An absent meadow `variant` renders like `meadow_flowers`. Field = wheat-coloured layer with Kenney wheat crops; sand = sand layer.
- The staged kits have no well model: the well is built from primitives. The Fantasy Town windmill/watermill models are only the rotor and the water wheel, so a primitive building carries them.

#### R-19c — Studio (FEAT-006)
9. See `.kiro/specs/studio-experience/requirements.md`, Requirement 18, criteria 10–13.

## Open
- Constant river width (one `width_m` for the whole path); multiple rivers; rivers not running top to bottom.
- Real human drawings and phone photos.
