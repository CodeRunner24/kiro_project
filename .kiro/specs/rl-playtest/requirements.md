# Requirements: RL playtest character

Covers R-05 (learned policy test) and R-06 (evidence rules for crossings).

## Introduction
A small PPO policy controls the real Unreal CharacterMovement and tries to follow a user-drawn route (ordered checkpoints) through the generated world. The goal is to find real movement problems (gaps, short bridges, obstacles), not to beat a scripted controller. Scripted controllers are kept as references and are never presented as RL.

## Requirement 1 — Real engine in the loop
**User story:** As the developer, I want the policy to act in the actual engine, so failures mean something.

#### Acceptance criteria
1. WHEN training or testing THEN actions SHALL drive Unreal CharacterMovement over a loopback TCP bridge; no Python physics substitute.
2. WHEN one action is applied THEN the engine SHALL advance exactly 4 fixed 1/30 s frames and return the state.
3. WHEN an episode resets THEN the engine SHALL reload the requested scene through the normal builder.
4. Ordinary play SHALL be unchanged unless the engine is started with `-SketchRLPort`.

## Requirement 2 — Route-following task
**User story:** As a user, I want to draw the route the tester must take.

#### Acceptance criteria
1. WHEN a route is given THEN it SHALL be resampled into ordered checkpoints at most 4 m apart; each requires a 1.25 m hit.
2. WHEN an episode ends THEN the result SHALL be one of success, fall, or timeout (300 actions / 40 simulated s).
3. WHEN reaching the goal by another path THEN it SHALL NOT count as a bridge success; bridge tests SHALL require entry → deck → exit in order, with the bridge as the supporting floor.

## Requirement 3 — Training and checkpoints
#### Acceptance criteria
1. WHEN training ends THEN the checkpoint SHALL be saved, reloaded and evaluated in a separate run; its hash SHALL be recorded.
2. WHEN extending the observation THEN the old checkpoint SHALL be preserved and the expanded network SHALL reproduce its initial actions exactly.
3. Reward profiles (balanced/safe/fast) SHALL be bounded; changing a profile SHALL require a new training run.

## Requirement 4 — Fair evaluation
#### Acceptance criteria
1. WHEN evaluating THEN held-out cases SHALL be fixed and hashed before training, and no checkpoint selection or extra training SHALL depend on them.
2. WHEN comparing controllers THEN they SHALL use paired spawn seeds and the same route checkpoints.
3. WHEN reporting THEN success rates SHALL include trial counts and seeds; random and untrained baselines SHALL be shown.
4. IF the policy fails THEN the report SHALL NOT call the route impossible; a reference controller or detour SHALL be used to check feasibility.

## Requirement 5 — Records
1. Each trial SHALL record scene and policy version, start seed, trajectory, floor source id, obstacle ray hits, fall/stuck position, time and outcome.

## Requirement 6 — Open
1. Turning and jumping actions; multiple training seeds; varied worlds generated from drawings.
2. Re-run affected crossing tests automatically after a scene revision.
3. A new pre-locked held-out set for the next iteration (the current one has been seen).
