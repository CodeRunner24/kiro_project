---
inclusion: auto
name: world-tools
description: How to use the sketch-world MCP tools (inspect_world, apply_scene_patch, run_playtest). Use when the user asks to change, inspect or playtest the Unreal world.
---
# Using the sketch-world MCP tools

Loop: `inspect_world` → `apply_scene_patch(mode="preview")` → show the diff and `bridge_checks_after` to the user → `apply` → `sync_to_editor` → `capture_editor_view` (read the PNG) → `run_playtest` → poll `get_playtest` every few seconds → explain the engine result.

- Always pass `expected_revision` from the latest `inspect_world`. On mismatch, re-inspect; never guess.
- If a patch reports `conflicts` with a manual user edit, stop and ask the user: keep their edit (`keep_user`) or take the drawing value (`take_patch`).
- `bridge_checks` is a 2D precheck. Only `get_playtest` results (floor sequence, `bridge_crossings[].crossed`, success/fall/timeout) are evidence.
- Report both controllers: `ppo` is the learned policy; `reactive` is a hand-written reference, not RL. `both_jump` runs `ppo_jump` (learned BC+PPO policy that can jump) and `reactive_jump` (hand-written reference with a jump rule, not RL); use it when the route crosses a gap. `controller="both"` is the default and means ppo + reactive.
- For a reliable verdict pass `runs=10` (1..20; `seed` default 0). Runs differ only by a seeded start within 0.5 m of the route start. Report each controller from `result.summary` as `k/N runs, seed s` (e.g. "ppo_jump 7/10 runs, seed 0"), never as a general success rate. Give the median sim time of successful runs and the `fall_points` (last support `[x, y]` m and `fell_into`, e.g. `river_1`).
- Propose a fix from the fall points: falls clustered at a bridge end mean the deck is too short or misaligned (check `bridge_checks.end_short_of_bank`); falls between two decks mean a gap; falls far from the route mean the route itself crosses water. Re-run with the same `runs` and `seed` after the patch and report before/after k/N.
- Bridge length rule (R-20, one rule everywhere): propose `bridge_checks.proposed_length_m` = `min_length_to_reach_both_banks_m` + 2 × `bank_margin_m` (1.0 m per end, along the deck; the ends follow `yaw_deg`). Show the `apply_scene_patch` preview with `bridge_checks_after` first and apply only after the user agrees; never lengthen a bridge silently. If `deck_across_river` is false (the deck runs along the river, |yaw| above about 72.5°), there is no length proposal (`proposed_length_m` is null): ask the user about the bridge's direction instead. A bridge `size_m` the user chose ("extend to reach both banks", source `user_choice`, provenance in `inspect_world.user_override_provenance`) conflicts like any other override: ask `keep_user` or `take_patch`.
- A fall or timeout is a finding about this controller in this scene; do not say the route is impossible. Suggest a concrete fix from the data (e.g. bridge length = `proposed_length_m`) and re-test.
- `train_on_level(world, route_m)` fine-tunes a copy of the jump policy on this world revision (~155 s for 65,536 steps; the frozen policy never changes). Afterwards `run_playtest(controller="both_level", level_job=<job_id>, runs=10)` runs the frozen `ppo_jump` and the level copy `ppo_jump_level` from the same starts. Say "trained and tested on the same world, not generalization", and claim an improvement only when k/N is higher. A patch makes a new revision, and the level policy no longer applies to it.
- One playtest at a time; runs=1 takes ~10-15 s, the first one in a session up to ~50 s (engine start); each extra run adds about 1-2 s per controller.
- Default demo route (meters): `[[22.2,31.1],[38,37.5],[61.9,37.5],[71.9,43.85]]`.
- `sync_to_editor` puts the effective world into the open Unreal Editor level and verifies actor labels against entity ids; it is not a playtest. `capture_editor_view` returns an engine viewport PNG path and sha256. If either returns `error: editor_unavailable`, say the editor is closed and continue with the store and playtests.
- `pull_editor_edits(world, mode='preview')` lists body materials the user changed in the editor that map to a catalog key. Show the proposals and ask before `mode='apply'`, which records them with `record_manual_edit`. Skipped items (variant entities, non-catalog materials) are reported, never guessed.
