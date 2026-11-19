---
inclusion: always
---
# Product: Sketch World (Kiroween 2026, Frankenstein category)

Turn a top-down drawing of an outdoor map (terrain, forest, river, road, house, bridge) into an editable Unreal Engine world. Apply drawing revisions without losing the user's manual edits, and test the result with a trained RL character.

- Scope is outdoor worlds. The old room/door idea in `plans_rules_htmls_documents/` is NOT the accepted scope.
- Deadline: 5 Dec 2026 01:00 Turkey time (4 Dec 14:00 PT). Submission needs English description, public repo, <3 min real demo video, and a write-up of how Kiro was used.
- Requirement IDs R-01..R-19 (next phase R-20..R-27 in `.kiro/specs/next-phase/`) and the current plan live in `todos/sketch_world_todo.md` (read it when planning; it is too large to include every turn). Reference requirement IDs in specs, tests and commit messages.
- The user writes in Turkish; reply in Turkish unless asked otherwise. Project reports are HTML (offline, images embedded), not Markdown.

## Current state (keep updated)
- Working: JSON → Unreal C++ actors in meters with stable IDs and override preservation; local Gemma reads labels/scale; CV extracts red route from photos; PPO controls real Unreal CharacterMovement; Route Lab web app.
- Working (R-16, R-19b): the drawn route becomes start/checkpoints/goal with a `SketchGoal reached` log; play mode spawns at the route start unless it is on water or in a house (then the bank); NoCollision water body, ground ring, CC0 dressing; animated Kenney mini-character as the visible tester in recordings and play mode; `pipeline.play_world`; contract types meadow/field/sand + windmill/watermill/well/campfire/tent/lamp/stall and per-type `variant`, rendered in Unreal.
- Working (R-15): live Unreal Editor sync through Unreal's own MCP (project toolset `SketchWorldTools` → `ApplySceneJsonText`, transient actors, labels verified with `find_actors`); MCP tools `sync_to_editor`, `capture_editor_view` (reports `editor_check.shows_world` from the builder's synced document), `pull_editor_edits`; Play In Editor plays the synced world.
- Working (R-17): playtest controllers `ppo_jump` (learned BC+PPO, jumps) / `reactive_jump` (hand-written reference, not RL) / `both_jump` (Studio default; MCP default stays `both`); `run_playtest(runs, seed)` with seeded start jitter, per-controller "k/N runs, seed s", sim-time stats and fall points (red X on the plot); fixture `gap_bridge.json`; optional `train_on_level` (fine-tuned copy, `both_level`; same-world only, not generalization). Goal-only exploration experiment postponed (open in the todo).
- Working (R-12..R-14, R-19a): contract v3 curved river (`path_m` + constant `width_m`) and forest/lake/region `outline_m`, extracted by CV and hybrid; optimal identity matching across revisions with ambiguity flags; revisions that switch a river straight ↔ curved or add/remove an outline (`update.set`/`update.unset`, schema raised to 3, match flagged `shape_change`); legend vocabulary and `needs_confirmation` flags.
- Working (R-18, R-19c): one-screen English-first Studio (EN/TR toggle, stepper, linked selection, inspector, world tabs, revision timeline with playtest badges, editor sync, play it yourself, tester choice, ambiguous-match gate, suggest fix + MCP call); 'Your choices' variant cards stored as `user_choice` world-store overrides and kept across revisions; 'Needs your confirmation' list. Validated in Chromium (`apps/studio/validate_ui4.py`, 15/15 checks).
- Weak: all inputs so far are code-drawn or hand-written fixtures (no real hand drawing or phone photo measured); house height from a written note is code-only (its one real Gemma run attached no suggestion: box 3.35 m off); `train_on_level` gain not reproduced on a fresh start seed (seed 0: 6/10 → 9/10; seed 1: frozen 9/10, level copy 9/10); hybrid path weak on flat-colour forests/lakes; legend vocabulary precision low; learned tester only matches the reference; Level Doctor custom agent not yet run in an IDE session with the new tools.
- Next decided step: the next phase in `.kiro/specs/next-phase/` (steering `next-phase.md`), real hand drawings and the demo video last.
