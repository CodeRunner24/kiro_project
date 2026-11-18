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

## Tool schemas (draft)
- `inspect_world({scene, entity_ids?})` → `{scene, revision, world_size_m, entities[], overrides[], dependencies[]}`
- `apply_scene_patch({scene, expected_revision, operations[], mode})` → `{mode, new_revision?, created[], updated[], unchanged[], conflicts[], errors[]}`
- `run_playtest({scene, route_m[] | route_file, controller, max_actions?})` → `{job_id}`; `get_playtest({job_id})` → status/result; `cancel_playtest({job_id})`

## Open decisions
- Live engine vs file-level apply: first version writes a new scene revision file and the next engine load applies it; live editor patching via a socket is a later step.
- Where user overrides are stored (needed for `inspect_world` and preservation outside a single runtime session) — depends on `scene-to-unreal` task 12/16.

## Testing
- Unit tests with temp scene dirs: revision mismatch, invalid patch rejected, idempotent apply, path rejection.
- One recorded Kiro session using the three tools on real results (kept as evidence for the write-up).
