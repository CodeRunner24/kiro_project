# Requirements: Live Unreal Editor sync (R-15)

Builds on R-02, R-07 (`scene-to-unreal`, `kiro-world-tools`).

## Introduction
Today a world is built only in `-game`/NullRHI processes. The user and the agent cannot see the world in the open Unreal Editor. This spec syncs the MCP world into the open editor through Unreal's own editor MCP server (port 8001), verifies it with `find_actors`, captures the viewport and starts Play-In-Editor.

## Requirement 15 — Live editor (R-15)
**User story:** As a user, I want my current world revision to appear in the open Unreal Editor, so I can look at it and edit it there.

#### Acceptance criteria
1. The builder SHALL expose an `ApplySceneJsonText` UFUNCTION that applies a scene JSON string and rebases revisions the same way the RL inline reset does.
2. Actors created in the editor world SHALL carry `RF_Transient`, so syncing never dirties or saves the map.
3. `GetSyncSummary` and `ClearGenerated` UFUNCTIONs SHALL report and remove the generated actors.
4. WHEN a world is synced twice with one changed entity THEN actor names of unchanged entities SHALL stay the same.
5. The sync SHALL be verified by `SceneTools.find_actors`; the result SHALL report `verified` with expected and found counts.
6. The function SHALL be called through an editor MCP tool that can call an actor UFUNCTION or run editor Python, found and recorded during discovery. IF no such tool exists THEN the sync items SHALL stop and be reported; they SHALL NOT be replaced by spawning raw actors.
7. The sketch-world MCP server SHALL offer `sync_to_editor` and `capture_editor_view`.
8. Play-In-Editor SHALL be started and stopped through `StartPIE`/`StopPIE` when the toolset offers them.
9. (stretch) `pull_editor_edits` SHALL read manual editor changes back as overrides.

## Open
- Editor toolsets are not known at spec time; discovery output is saved raw under `experiments/editor_live/artifacts/toolsets/`.
