# Sketch World

## Inspiration

I wanted to draw a level on paper, change my mind about a river or bridge, and see what that change did to a character trying to cross it. A picture of a level could show where the bridge was supposed to go. I wanted the engine to tell me whether the crossing worked.

## What it does

Sketch World turns a top-down map into an editable Unreal level. The map can contain a route, river, bridge, houses and forest. You can revise the drawing, keep a tree or material you placed, and send the same route through the real Unreal playtester. Studio shows where the tester fell and lets you review a proposed bridge extension. You can also play the route yourself or race a replay of the learned tester.

## How we built it

Fast CV measures colors, shapes and routes in the drawing. The hybrid path uses SAM 3.1 masks and local Gemma 4 for tasks such as checking labels and reading a scale note. A versioned scene contract stores the geometry in meters. Unreal C++ builds the level, with Reflex providing the Studio interface and the MCP server exposing inspection, playtests and patch previews.

The learned BC+PPO tester acts through sensors and CharacterMovement in Unreal. On 15 held-out fixtures with 1.0–2.4 m gaps, PPO trained without demonstrations crossed 5/15. Behavior cloning followed by PPO crossed 15/15, matching the hand-written reference. Each fixture contributed one deterministic run per controller. [Held-out tests](../experiments/rl_worlds/README.md)

## How Kiro was used

Kiro specs gave each feature a requirement ID. Steering files described the scene contract and evidence rules. Hooks checked the contract and reminded us when C++ needed a build. The Kiro workflow produced the paper-to-world, ghost replay, and Kiroween work. Codex carried the paused race step through local verification and packaging, then used the same MCP server to apply and retest a user-approved bridge patch on Drawing 2-B. The Kiro custom-agent recording remains pending. [Kiro workflow evidence](KIRO.md) · [Codex MCP record](../experiments/kiro_level_doctor/README.md)

## Challenges

A bridge could look short even when the collider reached the banks. We measured the visible deck and the physical deck separately. In another case the bridge was physically too short after widening the river. On code-drawn Drawing 2-B, the learned jump tester crossed 6/10 starts before the fix and 10/10 afterward, seed 0. The two job IDs are `db7f9b5deb644d6290c5066ee3e1e69c` and `bc13ea0addc646198101b477b041df22`. [Recorded playtests](../experiments/playtest_report_v2/README.md)

## Accomplishments and what we learned

Repository checks on 22 Nov 2026 passed with 104 scenes (25 tracked fixtures and 79 Studio runtime scenes), 0 scene problems and 180 Python tests across 9 folders.

The Drawing 2-B experiment kept a previously placed tree in the revised Unreal fixture. A separate race smoke test put a scripted player beside PPO run 0 from job `bc13ea0addc646198101b477b041df22`, where the recorded finish times were 9.83 s and 10.00 s. The result is specific to that route and recorded ghost. [Tree revision](../experiments/paper_to_world/README.md) · [Race](../experiments/race_tester/README.md)

Sketch2Scene by Xu et al. uses a diffusion-generated isometric reference to recover terrain, textures and object placement for an interactive engine scene. Sketch World takes the edit-and-test loop as its focus, with persistent manual edits, measured controller runs at each revision and previewable MCP patches. [Sketch2Scene paper](https://arxiv.org/html/2408.04567v2)

## What's next

Run the same loop on a real paper drawing and phone photo, record the Level Doctor approval and retest, and record a human race. The current demo uses code-drawn maps and recorded engine runs. The ghost videos replay recorded trajectories. The current measurements cover the specific fixtures and starts shown in the reports. [Remaining recordings](USER_TODO.md)
