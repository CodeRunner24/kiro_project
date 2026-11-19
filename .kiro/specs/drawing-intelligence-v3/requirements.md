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

## Open
- Constant river width (one `width_m` for the whole path); multiple rivers; rivers not running top to bottom.
- Real human drawings and phone photos.
