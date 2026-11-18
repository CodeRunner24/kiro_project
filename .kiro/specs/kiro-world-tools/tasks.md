# Tasks: Kiro MCP world tools

- [ ] 1. Scaffold `apps/world_mcp/server.py` with the Python MCP SDK; register in `.kiro/settings/mcp.json`
  - _Requirements: 5.1_
- [ ] 2. `inspect_world` over scene files and revision history
  - _Requirements: 1.1, 1.2_
- [ ] 3. `apply_scene_patch` preview/apply with expected revision, contract validation and idempotency; unit tests
  - _Requirements: 2.1–2.5_
- [ ] 4. `run_playtest` / `get_playtest` / `cancel_playtest` reusing Route Lab jobs and worker
  - _Requirements: 3.1–3.3_
- [ ] 5. Add steering for tool use (evidence only from tool results)
  - _Requirements: 4.1_
- [ ] 6. Record the demo loop (river widen → fail → fix → pass, roof preserved) in a real Kiro session
  - _Requirements: 4.2_
