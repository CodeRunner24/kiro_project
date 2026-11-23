# Design: Live Unreal Editor sync

```mermaid
flowchart LR
  K[Kiro / Studio] --> S[sketch-world MCP<br/>sync_to_editor]
  S --> E[apps/world_mcp/editor_sync.py]
  E --> U[Unreal editor MCP :8001<br/>UnrealEditor().call]
  U --> B[ASketchWorldBuilder::ApplySceneJsonText<br/>RF_Transient actors]
  E --> F[SceneTools.find_actors<br/>verify counts]
  E --> C[viewport capture PNG]
```

## Decisions (from the overnight plan, section 1)
- **Editor sync:** a new `ApplySceneJsonText` UFUNCTION rebases revisions, the same way the RL inline reset does. Editor-world actors get `RF_Transient`. The function is called through whichever editor MCP tool can call an actor UFUNCTION or run editor Python, found during discovery. If no such tool exists, the sync items stop and are reported. They are not replaced by spawning raw actors.

## Components
- `SketchWorldBuilder` UFUNCTIONs: `ApplySceneJsonText(FString)`, `GetSyncSummary()`, `ClearGenerated()`; automation test `SketchWorld.MVP.EditorSync`.
- `apps/world_mcp/editor_sync.py`: `sync`, `verify`, `capture`, `play_in_editor`; unit tests with a `FakeEditor`.
- MCP tools `sync_to_editor`, `capture_editor_view`; steering `.kiro/steering/unreal-editor.md`.
- `SceneTools.find_actors` needs `collision_channels=['ObjectTypeQuery1']`.

## Testing
- FakeEditor unit tests in kiro_checks; automation test after the C++ build; real evidence in `experiments/editor_live/` (sync r1 → capture → revision → sync keeps actor names → capture).
