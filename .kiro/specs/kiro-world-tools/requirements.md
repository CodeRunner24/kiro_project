# Requirements: Kiro MCP world tools

Covers R-07 (Kiro in the product) and supports R-03, R-05. Plan source: `plans_rules_htmls_documents/plan.html` sections 10–11.

## Introduction
An MCP server exposes the real Sketch World to the Kiro agent with three tools. The agent reads the actual scene, applies validated patches and runs real playtests, then proposes fixes based on engine results. The agent's own text is never treated as a test result.

## Requirement 1 — `inspect_world`
**User story:** As a user chatting with Kiro, I want it to see what is actually in my world.
#### Acceptance criteria
1. WHEN called with a scene id (optional entity/region filter) THEN the tool SHALL return scene revision, entities with geometry in meters, materials, dependencies and user overrides from the live/last applied scene.
2. IF the scene does not exist THEN the tool SHALL return a structured error.

## Requirement 2 — `apply_scene_patch`
**User story:** As a user, I want Kiro to change the world safely.
#### Acceptance criteria
1. WHEN called THEN it SHALL require `expected_revision`, a list of add/update/move/delete operations and `mode ∈ {preview, apply}`.
2. IF `expected_revision` differs from the current revision THEN it SHALL stop and return the current revision.
3. WHEN the patched scene fails the scene contract THEN nothing SHALL be applied and the validation error SHALL be returned.
4. WHEN applied THEN it SHALL return created / updated / unchanged / conflicting entities and the new revision; user overrides SHALL be preserved.
5. Applying the same patch twice SHALL NOT duplicate entities.

## Requirement 3 — `run_playtest`
**User story:** As a user, I want Kiro to test the world for real.
#### Acceptance criteria
1. WHEN called with route, controller (PPO / sensor controller / both), scene and limits THEN it SHALL start a real Unreal run and return a job id immediately.
2. WHEN polled THEN it SHALL return status, progress, elapsed time; cancel SHALL be supported.
3. WHEN done THEN it SHALL return outcome (success / fall / timeout), failure position, floor ids, bridge checkpoint sequence, policy and scene hashes, and report path.

## Requirement 4 — Agent behavior
1. Steering SHALL tell the agent that only tool results count as evidence, and that a failed run is not proof of impossibility.
2. A demo loop SHALL show: inspect → widen river → playtest fails at the bridge → agent proposes longer bridge → patch → playtest passes → roof edit still preserved.

## Requirement 5 — Safety
1. The server SHALL run locally, accept only scene files under `unreal/SketchWorld/Content/Scenes/` and never accept asset paths or arbitrary file paths.
