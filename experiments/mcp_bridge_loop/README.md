# MCP tools → real Unreal bridge loop (18 Nov 2026)

Checks the `sketch-world` MCP server (`apps/world_mcp/`) end to end. A scripted MCP stdio client (not the Kiro agent) calls the same tools the agent will use.

```powershell
python -u experiments/mcp_bridge_loop/run_loop.py   # needs built Unreal project + rl_sensor policy
python experiments/mcp_bridge_loop/make_report.py   # RESULTS.html from artifacts/
```

Loop: create world from `baseline` → record manual edit (house_1 material → stone) → playtest → patch river 12 → 22 m → playtest → patch bridge 18 → 28 m → playtest. Route: Route Lab example, meters.

| Scene | PPO (frozen) | Reactive reference (not RL) |
|---|---|---|
| Baseline | success, 10.80 s, crossed | success, 10.40 s, crossed |
| River 22 m, bridge 18 m | fall at x ≈ 40.7 m, never on deck | fall at x ≈ 40.7 m |
| Bridge 28 m | success, 10.93 s, crossed | success, 10.40 s, crossed |

- Each patch updated only the intended entity (other 3 unchanged); house material stayed `stone` across both patches.
- One run per controller per scene (deterministic, fixed start); not a success rate. Total 81.3 s; the first playtest includes engine start (49.1 s wall), later ones 10.5–10.9 s.
- Scenes are the hand-authored 100 × 75 m MVP family, not generated from a drawing.
- Raw calls and responses: `artifacts/transcript.json`; summary: `artifacts/summary.json`; plots: `artifacts/*.png`.
