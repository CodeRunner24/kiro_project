# Design: Kiro MCP world tools

## Architecture
```mermaid
flowchart LR
  K[Kiro agent] -- MCP stdio --> S[apps/world_mcp/server.py<br/>Python MCP SDK]
  S --> V[scene contract validate<br/>scripts/kiro_checks.validate_scene]
  S --> F[Scene store<br/>Content/Scenes + revision history]
  S --> J[Job runner<br/>reuse apps/route_lab Jobs + worker.py]
  J --> U[Unreal NullRHI + RL bridge]
```
- Configured in `.kiro/settings/mcp.json` (workspace), command `python apps/world_mcp/server.py`.
- Reuse, do not fork: route preview from `apps/route_lab/route_contract.py`, jobs/worker from Route Lab, validation from `scripts/kiro_checks.py`.

## Tool schemas (implemented; plus create_world, list_worlds, record_manual_edit, revert_world)
- `inspect_world({scene, entity_ids?})` → `{scene, revision, world_size_m, entities[], overrides[], dependencies[]}`
- `apply_scene_patch({scene, expected_revision, operations[], mode})` → `{mode, new_revision?, created[], updated[], unchanged[], conflicts[], errors[]}`
- `run_playtest({scene, route_m[] | route_file, controller, max_actions?})` → `{job_id}`; `get_playtest({job_id})` → status/result; `cancel_playtest({job_id})`

## Decisions (implemented)
- **File-level world store.** `apps/world_mcp/worlds/<world>/rev_NNNN.json` (generated base), `overrides.json` (user edits), `history.jsonl`. Effective scene = base + overrides. Revisions are append-only; undo (`revert_world`) creates a new revision.
- **Playtests send the effective scene inline.** `SketchRLComponent` reset accepts `scene: "inline"` and `scene_json`; the engine resets to baseline and applies it through `ASketchWorldBuilder::ApplyJson` (same parser, same signature-based updates). Revision numbers are rebased onto the engine session only.
- **Conflicts.** A patch that changes a manually edited property (or deletes an edited entity) is refused by default (`on_conflict="fail"`); `keep_user` applies the rest and keeps the edit, `take_patch` drops the override.
- **Bridge evidence.** `bridge_checks` is a 2D precheck; `get_playtest` reports `floor_sequence` and `bridge_crossings[].crossed` (land → bridge deck → land on the opposite bank) from engine floor contacts.
- Live editor patching (without a new engine process) remains a later step.

## Testing
- Unit tests with temp scene dirs: revision mismatch, invalid patch rejected, idempotent apply, path rejection.
- One recorded Kiro session using the three tools on real results (kept as evidence for the write-up).
