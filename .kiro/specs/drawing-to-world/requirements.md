# Requirements: Drawing → playable Unreal world (the Frankenstein chain)

Covers R-01, R-02, R-09, R-10, R-11 and links them to R-05/R-06/R-07.

## Introduction
One top-down drawing (objects + red route + written scale) becomes a validated scene, an editable MCP world, a real Unreal level and a real RL playtest, without hand-written coordinates. The vision model supplies meaning and scale; deterministic CV supplies geometry; Unreal supplies physics; the RL tester and Kiro close the loop.

## Requirement 1 — Scene schema v2
1. WHEN a scene has `schema_version 2` THEN the parser SHALL also accept `forest` and `road` entities and `yaw_deg` on house/bridge.
2. WHEN `yaw_deg` is used THEN the rotated footprint SHALL stay inside the world.
3. WHEN a road is given THEN it SHALL have `path_m` (2..200 points inside the world) and `width_m` 0.5..20.
4. The C++ parser and `scripts/kiro_checks.validate_scene` SHALL enforce the same rules; schema 1 fixtures SHALL keep working.

## Requirement 2 — Geometry from the drawing
1. WHEN a rectified map is given THEN river, bridge, house, forest, road and red route geometry SHALL come from CV only, in meters with per-axis scale.
2. WHEN the bridge is painted over by the route THEN the deck SHALL NOT grow along its length.
3. WHEN the river is wavy THEN the straight approximation's maximum error SHALL be reported.
4. IF a required element is missing (river) or a stroke is ambiguous (branched road) THEN extraction SHALL fail with a clear error, not guess.
5. Every entity SHALL carry `provenance` (geometry source, model description/material suggestion when used).

## Requirement 3 — Unreal generation
1. Forests SHALL generate trees with a seed derived from the entity id (stable across unrelated revisions); trunks collide, crowns do not.
2. Roads SHALL be flat visual strips along `path_m`; walking collision stays on the terrain.
3. House and bridge SHALL rotate about their own center by `yaw_deg`.

## Requirement 4 — Playable and testable
1. WHEN the generated scene is loaded as an MCP world THEN `run_playtest` along the drawn red route SHALL run in real Unreal and report the bridge crossing.
2. A real Unreal render of the generated world SHALL be captured.

## Open
- River and forest as polygons / curved river (schema v3), multiple rivers.
- Tree positions from the drawn trees.
- Automatic map frame detection on this style (corners were marked manually in the source experiment).
- SAM 3.1 masks as an alternative geometry source; real human drawings and phone photos.
