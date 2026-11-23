# Design: Playable level and world look

## Decisions (from the overnight plan, section 1)
- **Game layer:** an optional top-level `route_m`; an empty list is valid, because existing Studio scenes contain `route_m: []`. Markers, dressing, the outer ground and the water body are builder-owned or NoCollision components, not entities, so entity counts and created/updated stats in the automation tests do not change. The `River has an actual gap without hidden floor` trace keeps passing, because NoCollision components ignore traces.
- **Tester visual:** the Kenney mini-character skeletal mesh and animations are attached only for recordings and play mode. The capsule and CharacterMovement are unchanged. If the GLB skeletal import fails, keep the current body and report it.

## Components
- Contract: root `route_m` (list of [x, y] inside the world, may be empty) in `SceneDefinition.cpp` and `kiro_checks.validate_scene`, placed before the `asset_path` check after the v3 entity checks.
- `ASketchWorldBuilder`: builder-owned game layer (start pad, checkpoint rings, goal), `UpdateGoal` with the `SketchGoal reached` log line, spawn at the route start.
- Look: NoCollision water body, outer ground ring + exponential height fog, tower material fix, dressing from already imported Kenney meshes, `setup_visuals.py` and an `mvp.ps1 Visuals` action, `docs/ASSETS.md` with CC0 sources.
- Tester visual in `SketchRLComponent::UpdateChase` (recordings) and `SketchCharacter.cpp` (play mode).
- `apps/studio/pipeline.play_world`.

## Testing
- Automation test `SketchWorld.MVP.GameLayer`; existing tests unchanged.
- Before/after renders and a drawing_3 playtest in `experiments/playable_level/`.
- Re-recorded wide-river fall video in a new folder; its record.json result equals the headless run.
