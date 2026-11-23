# Requirements: Playable level and world look (R-16)

Builds on R-02, R-05, R-06.

## Introduction
The generated world is a test bed today: the tester is an orange capsule, the character falls into an empty blue void, the tower renders white and the map floats in a void. This spec turns the drawn red route into a small game (start pad, checkpoints, goal, timer) and fixes the look, without changing collision, so RL results stay the same.

## Requirement 16 — Playable level (R-16)
**User story:** As a user, I want to play the world I drew, from the start of my red route to its goal.

#### Acceptance criteria
1. The scene MAY have an optional top-level `route_m`; an empty list SHALL be valid (existing Studio scenes contain `route_m: []`).
2. WHEN `route_m` has points THEN the builder SHALL place a start pad, checkpoints and a goal as builder-owned NoCollision components, not entities; entity counts and created/updated stats SHALL not change.
3. WHEN a route exists THEN the player SHALL spawn at the route start; reaching the goal SHALL log `SketchGoal reached` with the elapsed time.
4. The river gap SHALL be filled by a NoCollision water body down to −6 m; an outer ground ring and fog SHALL hide the void. The `River has an actual gap without hidden floor` trace SHALL keep passing.
5. The tower material SHALL render with its catalog material; CC0 dressing (bush, flower, small rock) and house details SHALL be visual-only.
6. The tester SHALL be shown as the Kenney mini-character (idle/walk/jump/fall/die) only in record and play modes; capsule and CharacterMovement SHALL stay unchanged. IF the skeletal import fails THEN the current body SHALL stay and the failure SHALL be reported.
7. `pipeline.play_world` SHALL open a non-blocking `-game` window ("Play it yourself").
8. A drawing_3 playtest after the look changes SHALL give the same outcome as before (both controllers crossed).
9. (stretch) Drawn collectibles (`collectible` type with a counter) and a Kiroween night theme.

## Open
- Sound, menus, packaging of a standalone game build.
