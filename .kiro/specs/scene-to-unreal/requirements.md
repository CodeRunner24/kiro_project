# Requirements: Scene contract → editable Unreal world

Covers R-02 (generation), R-03 (revision), R-04 (manual edits), R-10 (physical scale), R-11 (two drawings) from `todos/sketch_world_todo.md`.

## Introduction
An approved scene JSON in meters becomes real Unreal actors with collision. Later revisions of the same scene update only the affected actors, keep stable identities, and keep the user's manual edits. The vision/CV pipeline produces this JSON; Unreal never calls a model.

## Requirement 1 — Validated scene contract
**User story:** As a level designer, I want invalid scene data rejected before anything is built, so that a bad model answer never corrupts my world.

#### Acceptance criteria
1. WHEN a scene is loaded THEN the system SHALL require `schema_version = 1`, `units = "meters"`, integer `scene_revision ≥ 1` and `base_revision ≥ 0`.
2. WHEN `world_size_m` is outside 10..1000 m on either axis THEN the system SHALL reject the scene.
3. WHEN an entity has a missing/duplicate `id`, an unknown `type`, an unknown `material_type` or non-finite geometry THEN the system SHALL reject the scene.
4. WHEN an entity footprint leaves the declared world THEN the system SHALL reject the scene.
5. IF an entity contains `asset_path` or `material_path` THEN the system SHALL reject the scene.
6. WHEN the MVP scene does not have exactly one terrain covering the world at z = 0 and one river crossing the full Y extent with land on both banks THEN the system SHALL reject it.

## Requirement 2 — Generation with collision
**User story:** As a level designer, I want to press Play and walk in the generated world.

#### Acceptance criteria
1. WHEN a valid scene is applied THEN the system SHALL create one actor per entity, converting meters to Unreal centimeters (× 100).
2. WHEN terrain and river are built THEN the system SHALL leave a real gap for the river (no hidden floor) and the water surface SHALL have no collision.
3. WHEN a house is built THEN its roof SHALL be a separate component so it can be edited independently.
4. WHEN a material is needed THEN the system SHALL resolve `material_type` through the application-owned catalog to a real asset under `/Game/SketchWorld/Materials`.
5. WHEN the character walks across the bridge THEN collision queries SHALL report the bridge as the supporting floor.

## Requirement 3 — Revision with stable identity
**User story:** As a level designer, I want to change one thing in my drawing and have only that part of the world change.

#### Acceptance criteria
1. WHEN a revision changes an entity THEN the system SHALL update the existing actor with the same `id` instead of creating a new one.
2. WHEN a revision changes the river THEN the system SHALL also update dependent geometry (terrain banks).
3. WHEN the same revision is applied twice THEN the entity count SHALL NOT increase.
4. WHEN an older revision is applied without an explicit reset THEN the system SHALL reject it.
5. WHEN a revision is applied THEN the system SHALL report created / updated / unchanged entity counts.

## Requirement 4 — Manual edits survive unrelated revisions
**User story:** As a level designer, I want my manual changes kept when I revise something else.

#### Acceptance criteria
1. WHEN the user changed the house roof material and a revision changes only the bridge or river THEN the roof material SHALL be preserved.
2. WHEN the user placed separate manual decor THEN revisions SHALL NOT delete or duplicate it.
3. WHEN the same property is changed by both the drawing and the user THEN the system SHALL show an explicit conflict. *(open)*
4. WHEN the user asks to undo a revision THEN the previous state SHALL be restored. *(open)*

## Requirement 5 — Physical scale
**User story:** As a user, I want to state the world size in meters, or write it on the drawing.

#### Acceptance criteria
1. WHEN the user enters width/height in meters THEN the system SHALL use them and record the source as `user`.
2. WHEN only a readable scale note exists on the drawing THEN the system SHALL use it and record the source as `paper`.
3. IF the user value and the drawing note disagree THEN the system SHALL require an explicit choice.
4. IF neither exists THEN the system SHALL NOT guess a size.
5. WHEN pixels are mapped THEN only the detected map frame SHALL map to the world; titles and margins SHALL be excluded.

## Requirement 6 — Two drawings → one revision
**User story:** As a user, I want to upload a second version of my drawing and get a revision, not a new world.

#### Acceptance criteria
1. WHEN two drawings are compared THEN the system SHALL diff verified geometry, not raw model boxes.
2. WHEN the river widens THEN the river and dependent terrain SHALL update; house and bridge identities and the manual roof SHALL be kept.
3. WHEN geometry changes affect a crossing THEN the crossing test SHALL be marked for re-run.
