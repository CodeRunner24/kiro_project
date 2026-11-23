"""Editor MCP tools that call the SketchWorldBuilder UFUNCTIONs (R-15).

UE 5.8's built-in toolsets cannot call an actor UFUNCTION (ObjectTools only gets/sets properties;
ProgrammaticToolset scripts cannot import `unreal`). The ToolsetRegistry accepts project toolsets,
so this one exposes the builder's BlueprintCallable functions. All scene work stays in C++
(ASketchWorldBuilder::ApplyJson: stable ids, Signature diff, transient editor actors).
"""
import unreal

import toolset_registry


@unreal.uclass()
class SketchWorldTools(unreal.ToolsetDefinition):
    """Sketch World: apply a scene JSON to the JSON World Builder in the open level, read its
    sync summary, and clear generated actors."""

    @toolset_registry.tool_call
    @staticmethod
    def apply_scene_json(builder: unreal.SketchWorldBuilder, scene_json: str) -> str:
        """Applies a Sketch World scene (contract JSON text) to the builder, rebased onto its revision.

        Args:
            builder: The SketchWorldBuilder actor in the current level.
            scene_json: The scene document as JSON text.

        Returns:
            JSON text {success, error, created, updated, unchanged, removed, revision, entity_count}.
        """
        return builder.apply_scene_json_text(scene_json)

    @toolset_registry.tool_call
    @staticmethod
    def get_sync_summary(builder: unreal.SketchWorldBuilder) -> str:
        """Lists the builder's generated entities.

        Args:
            builder: The SketchWorldBuilder actor in the current level.

        Returns:
            JSON text {revision, entities: [{id, actor_name, label}]}.
        """
        return builder.get_sync_summary()

    @toolset_registry.tool_call
    @staticmethod
    def get_sync_document(builder: unreal.SketchWorldBuilder) -> str:
        """Returns the last scene document applied by apply_scene_json in this editor level (rebased revision).

        Args:
            builder: The SketchWorldBuilder actor in the current level.

        Returns:
            Scene JSON text, or an empty string when nothing was synced since the editor started or the last clear.
        """
        return builder.get_editor_sync_document()

    @toolset_registry.tool_call
    @staticmethod
    def clear_generated(builder: unreal.SketchWorldBuilder) -> bool:
        """Destroys all generated entities, markers and dressing; the revision restarts at 0.

        Args:
            builder: The SketchWorldBuilder actor in the current level.

        Returns:
            True when done.
        """
        builder.clear_generated()
        return True
