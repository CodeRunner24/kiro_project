# sketch-world MCP server

Gives the Kiro agent the real Sketch World: a versioned scene store and real Unreal playtests. Spec: `.kiro/specs/kiro-world-tools/`.

## Register in Kiro
Ctrl+Shift+P → **Kiro: Open workspace MCP config (JSON)** → paste and save:
```json
{ "mcpServers": { "sketch-world": { "command": "python", "args": ["apps/world_mcp/server.py"], "disabled": false, "autoApprove": [] } } }
```
Requires `pip install -r apps/world_mcp/requirements.txt` and, for playtests, the built Unreal project and `experiments/rl_sensor/artifacts/policy.zip` (see `apps/route_lab/README.md`).

## Tools
| Tool | Purpose |
|---|---|
| `list_worlds`, `create_world` | Worlds under `worlds/` start from a validated fixture in `Content/Scenes` |
| `inspect_world` | Revision, entities (m), user overrides, dependencies, 2D bridge precheck, history |
| `apply_scene_patch` | add/update/delete with `expected_revision`, `mode=preview|apply`, `on_conflict=fail|keep_user|take_patch` |
| `record_manual_edit` | Store a user edit (material_type/description) that patches must not silently overwrite |
| `revert_world` | Undo as a new revision |
| `run_playtest`, `get_playtest`, `cancel_playtest` | Real Unreal run with frozen PPO and/or reactive reference controller |

## Bridge precheck and bridge length choice (R-20)
`bridge_checks` (in `inspect_world` and `apply_scene_patch.bridge_checks_after`) is a 2D precheck, not physical proof.
Per bridge and river: `west_end_over_land_m` / `east_end_over_land_m` (x distance of each deck end past the river edge
at the bridge row; the ends follow `yaw_deg`), `reaches_both_banks`, `min_length_to_reach_both_banks_m` (deck length),
`bank_margin_m` (1.0), `proposed_length_m` = min + 2 × 1.0 m, and `end_short_of_bank` (an end less than 1.0 m over land
along the deck). The extraction flags such a bridge `bridge_end_short_of_bank`; nothing lengthens it silently.
When |cos yaw| < 0.3 (`MIN_ACROSS_COS`, |yaw| above about 72.5°) the deck runs along the river: `deck_across_river` is
false, `min_length_to_reach_both_banks_m` and `proposed_length_m` are null, `end_short_of_bank` is false, and the
extraction flags the bridge `bridge_not_across_river` for the user to confirm.
`size_m` is overridable only on a bridge and only with `source="user_choice"` (the Studio's "Extend to reach both
banks"; `WorldStore.record_manual_edit(..., provenance={...})`, else `ToolError`). Its provenance is stored in
`worlds/<name>/override_provenance.json` and returned by `inspect_world` as `user_override_provenance`. A patch that sets
another bridge length reports a conflict like any override. The MCP tool `record_manual_edit` keeps string values
(material/description/variant); the agent changes geometry through `apply_scene_patch`.

Runtime data (`worlds/`, `runs/`) is git-ignored. Tests: `python -m unittest test_server` in this folder (also run by `scripts/kiro_checks.py`).
