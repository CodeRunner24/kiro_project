---
inclusion: always
---
# Product: Sketch World (Kiroween 2026, Frankenstein category)

Turn a top-down drawing of an outdoor map (terrain, forest, river, road, house, bridge) into an editable Unreal Engine world. Apply drawing revisions without losing the user's manual edits, and test the result with a trained RL character.

- Scope is outdoor worlds. The old room/door idea in `plans_rules_htmls_documents/` is NOT the accepted scope.
- Deadline: 5 Dec 2026 01:00 Turkey time (4 Dec 14:00 PT). Submission needs English description, public repo, <3 min real demo video, and a write-up of how Kiro was used.
- Requirement IDs R-01..R-11 and the current plan live in `todos/sketch_world_todo.md` (read it when planning; it is too large to include every turn). Reference requirement IDs in specs, tests and commit messages.
- The user writes in Turkish; reply in Turkish unless asked otherwise. Project reports are HTML (offline, images embedded), not Markdown.

## Current state (keep updated)
- Working: JSON → Unreal C++ actors in meters with stable IDs and override preservation; local Gemma reads labels/scale; CV extracts red route from photos; PPO controls real Unreal CharacterMovement; Route Lab web app.
- Working (R-16, R-19b): the drawn route becomes start/checkpoints/goal with a `SketchGoal reached` log; NoCollision water body, ground ring, CC0 dressing; animated Kenney mini-character as the visible tester in recordings and play mode; `pipeline.play_world`; contract types meadow/field/sand + windmill/watermill/well/campfire/tent/lamp/stall and per-type `variant`, rendered in Unreal.
- Working (R-15): live Unreal Editor sync through Unreal's own MCP (project toolset `SketchWorldTools` → `ApplySceneJsonText`, transient actors, labels verified with `find_actors`); MCP tools `sync_to_editor`, `capture_editor_view`, `pull_editor_edits`; Play In Editor plays the synced world.
- Working (R-17): playtest controllers `ppo_jump` (learned BC+PPO, jumps) / `reactive_jump` (hand-written reference, not RL) / `both_jump` (Studio default; MCP default stays `both`); `run_playtest(runs, seed)` with seeded start jitter, per-controller "k/N runs, seed s", sim-time stats and fall points (red X on the plot); fixture `gap_bridge.json`; optional `train_on_level` (fine-tuned copy, `both_level`; same-world only, not generalization). Goal-only exploration experiment postponed (open in the todo).
- Weak: precise object geometry from images (model boxes are axis-aligned and often misplaced).
- Next decided step: try SAM 3.1 locally for object masks (see `.kiro/specs/sam31-segmentation/`).
