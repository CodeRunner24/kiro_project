---
inclusion: fileMatch
fileMatchPattern: ['apps/world_mcp/unreal_editor.py', 'apps/world_mcp/editor_sync.py', 'experiments/editor_live/**']
---
# Unreal Editor MCP (R-15)

Unreal Editor 5.8 serves its own MCP server at `http://127.0.0.1:8001/mcp` (streamable HTTP), and only while the SketchWorld editor is open. Packaged and `-game` runs do not serve it. Python client: `apps/world_mcp/unreal_editor.py` → `UnrealEditor().call(toolset, tool, **args)`. Toolsets are reached through the `call_tool` meta tool; `list_toolsets` returns plain text lines `- Module.Toolset: description`, and descriptions are localized (Turkish on this machine). Raw descriptions: `experiments/editor_live/artifacts/toolsets/`.

## Which tool does what
- **Scene sync:** project toolset `sketch_world_toolset.tools.SketchWorldTools` (`unreal/SketchWorld/Content/Python`, registered by `init_unreal.py` at editor start). Tools: `apply_scene_json(builder, scene_json)`, `get_sync_summary(builder)`, `get_sync_document(builder)` (last synced scene; `capture_editor_view` compares it with the world), `clear_generated(builder)`. They call the builder UFUNCTIONs `ApplySceneJsonText`, `GetSyncSummary`, `GetEditorSyncDocument` and `ClearGenerated`. None of the built-in toolsets can call an actor UFUNCTION: `ObjectTools` only lists, gets and sets properties, and `ProgrammaticToolset.execute_tool_script` runs a sandbox that may import only json/math/re/time/datetime/copy (no `unreal`).
- Object arguments are `{"refPath": "/Game/SketchWorld/Maps/Demo.Demo:PersistentLevel.SketchWorldBuilder_0"}`.
- **Find:** `editor_toolset.toolsets.scene.SceneTools.find_actors` needs `name` and `tag` (empty strings allowed) and a non-empty `collision_channels`, e.g. `['ObjectTypeQuery1']`. Generated actors carry the tags `SketchGenerated`, `SketchEditorSync` (editor level only) and `sourceId:<id>`, and the label equals the entity id.
- **Read materials:** `editor_toolset.toolsets.object.ObjectTools.get_properties(instance={refPath: <actor path>.Body}, properties=['OverrideMaterials'])`; `set_properties` writes them (used as the user's edit in `experiments/editor_live/pull_edits.py`).
- **See and play:** `EditorToolset.EditorAppToolset`: `SetCameraTransform`, `CaptureViewport` (returns base64 PNG in `returnValue.image.data` plus camera pose and labeled actors), `StartPIE`/`StopPIE`/`IsPIERunning`.

## Rules
- Generated actors in the editor level are `RF_Transient`. Never save the map with them, and never call `ActorTools.save_actor` on them. The Demo map must stay as committed.
- Before any C++ build, close the SketchWorld editor gracefully (`CloseMainWindow()` on the process whose command line contains `SketchWorld.uproject`, wait up to 120 s). Never kill it. Never touch other editors.
- After a restart, poll `SceneTools.get_current_level` until it answers. Start the editor detached (`Invoke-CimMethod Win32_Process Create`); in the agent shell, keep commands short and run long waits in the background.
- A viewport capture is evidence only because the engine rendered it. Record its sha256, the camera pose and the scene revision. A sync is not a playtest: use `run_playtest` for physical results.
- If the editor is closed, tools return `error: editor_unavailable`. Report that; do not fall back to spawning raw actors.
