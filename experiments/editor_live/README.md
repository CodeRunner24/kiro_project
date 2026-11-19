# Live Unreal Editor sync (R-15)

A store world goes into the open Unreal Editor level, gets a drawing revision, goes in again, and is captured and played, all through MCP.

```powershell
python experiments/editor_live/discover.py               # raw toolset descriptions -> artifacts/toolsets/
python experiments/editor_live/run.py --world <new name> # needs the SketchWorld editor open
python experiments/editor_live/make_report.py            # RESULTS.html (Turkish, images embedded)
```

## How it works

`apps/world_mcp/editor_sync.py` talks to Unreal Editor's own MCP server (`127.0.0.1:8001`). None of the UE 5.8 built-in toolsets can call an actor UFUNCTION (see `artifacts/toolsets/`): `ObjectTools` only gets and sets properties, and `ProgrammaticToolset` scripts cannot import `unreal`. The ToolsetRegistry accepts project toolsets, so `unreal/SketchWorld/Content/Python/init_unreal.py` registers `SketchWorldTools` (`apply_scene_json`, `get_sync_summary`, `clear_generated`). These call the C++ builder (`ASketchWorldBuilder::ApplySceneJsonText`): ids are identity, only changed signatures are rebuilt, and the revision is rebased. In an editor level the generated actors are `RF_Transient`, so the map never saves them. Verification does not trust the builder: `SceneTools.find_actors` (tag `SketchEditorSync`) plus `ActorTools.get_label` must give exactly the scene's entity ids.

## Result (one run, 2026-11-19 12:10 UTC, world `editor_live_2`, total 27.6 s)

Input: `Content/Scenes/drawing_v3_a.json` (CV scene of a code-drawn drawing, not a real hand drawing) and the revision ops from `experiments/drawing_v3/artifacts/revision/ops.json` (river 6 → 9 m wide, house_1 moved 1.5 m).

| Step | Engine result | Wall time |
|---|---|---|
| Sync r1 | created 8, verified (0 missing, 0 extra) | 3.44 s |
| Store patch r1 → r2 | updated river_1, house_1 | 0.01 s |
| Sync r2 | updated 3, unchanged 5, created 0, removed 0, verified | 3.49 s |
| Actor names before/after r2 | identical for all 8 ids (e.g. bridge_1 = `SketchEntity_2`) | — |
| Play In Editor, 5 s | started, played the synced 60 x 40 m world (log `SketchWorld PIE: applying the editor-synced scene`), stopped | — |
| Scripted stdio MCP client: `sync_to_editor` | unchanged 8, verified | 4.43 s |
| Scripted stdio MCP client: `capture_editor_view` | PNG path + sha256 | 0.84 s |

Updated 3 is the expected count: river_1 and house_1 changed, and terrain_1 depends on the river because its banks follow the river. Captures (`r1_*.png`, `r2_*.png`, `pie_perspective.png`, 1534 x 843) come from `CaptureViewport`, and their sha256 and camera pose are in `artifacts/results.json`.

`attempt1_pie_played_baseline/` is the first run, kept as recorded. Sync and identity were the same, but Play In Editor loaded `baseline.json` instead of the synced world (log: `Scene r1 | 100x75 m | ... removed 4`), because a Transient UPROPERTY is not copied into the PIE world. The fix (commit 608dcc0) keeps the synced document in process memory, keyed by the builder path without the PIE prefix. `-game` and RL runs still load the baseline.

## MCP session

`artifacts/mcp_session.jsonl` records every call. The Kiro agent in this workflow session could not use the new tools: `sync_to_editor` was not in its tool catalogue (the IDE runs a sketch-world server process started before the tools existed), and `inspect_world` returned `Not connected`. The calls above therefore come from a **scripted MCP client, not the Kiro agent**. A Kiro session needs the MCP server restarted in the IDE.

## Limits

- One run, one world. A sync is not a playtest; physical results come only from `run_playtest`.
- The sync needs the editor open. When it is closed, the tools return `error: editor_unavailable`.
- Only body material edits that map to a catalog key are pulled back (`pull_editor_edits`). Moves, scale changes and non-catalog materials made in the editor are not written to the world store. Generated actors are transient, so such edits are lost when the editor closes or when that entity is rebuilt.

## Stretch: pull a material edit back from the editor (R-04 + R-15)

```powershell
python experiments/editor_live/pull_edits.py --world <new name>
```

One run (world `editor_pull`, 28.7 s; `artifacts/pull/`). Acting as the user, the script changed house_1's Body material to `M_Stone` with Unreal's own `ObjectTools.set_properties`. `pull_editor_edits` in preview mode proposed exactly one edit, house_1 `material_type` brick → stone, and skipped nothing. Apply mode recorded it with `record_manual_edit`. The drawing_v3 a → b revision then moved house_1 and widened the river. The store reported no conflict and kept the override. Sync r2 updated 3 and left 5 unchanged, house_1 kept the same actor, and the house's Body material read back from the editor was `M_Stone`. The evidence is that engine read-back. The top-down capture `pull/r2_overview.png` shows only the roofs.

Proposals cover only actors with a single body material (house, bridge, tower, props). Entities with a `variant` and non-catalog materials are listed as skipped, never guessed.
