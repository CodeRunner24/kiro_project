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
- Report both controllers: `ppo` is the learned policy; `reactive` is a hand-written reference, not RL.
- A fall or timeout is a finding about this controller in this scene; do not say the route is impossible. Suggest a concrete fix from the data (e.g. bridge length ≥ `min_length_to_reach_both_banks_m`) and re-test.
- One playtest at a time; each takes ~15 s, the first one in a session up to ~50 s (engine start).
- Default demo route (meters): `[[22.2,31.1],[38,37.5],[61.9,37.5],[71.9,43.85]]`.
- `sync_to_editor` puts the effective world into the open Unreal Editor level and verifies actor labels against entity ids; it is not a playtest. `capture_editor_view` returns an engine viewport PNG path and sha256. If either returns `error: editor_unavailable`, say the editor is closed and continue with the store and playtests.
- `pull_editor_edits(world, mode='preview')` lists body materials the user changed in the editor that map to a catalog key. Show the proposals and ask before `mode='apply'`, which records them with `record_manual_edit`. Skipped items (variant entities, non-catalog materials) are reported, never guessed.
