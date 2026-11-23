"""Sketch World MCP server (R-07). Spec: .kiro/specs/kiro-world-tools/.

Gives the Kiro agent the real scene store and real Unreal playtests over stdio.

Run manually:  python apps/world_mcp/server.py
Kiro config:   .kiro/settings/mcp.json  ->  {"command": "python", "args": ["apps/world_mcp/server.py"]}
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mcp.server.fastmcp import FastMCP  # noqa: E402

from world_store import WorldStore, ToolError, list_fixtures, fixture_path  # noqa: E402,F401
from playtest import Playtests  # noqa: E402
from route_obstacles import rock_repairs  # noqa: E402
from editor_sync import EditorSync, pull_editor_edits as pull_edits  # noqa: E402
from editor_sync import stage_editor_transforms  # noqa: E402

INSTRUCTIONS = (
    "Tools for the Sketch World Unreal scene (meters; X right, Y down). Workflow: inspect_world -> "
    "apply_scene_patch(mode='preview') -> apply -> sync_to_editor -> capture_editor_view -> run_playtest -> "
    "get_playtest. Only tool results are evidence: "
    "never report a scene change or playtest outcome a tool did not return. bridge_checks are 2D prechecks, not "
    "physical proof. A failed playtest is not proof a route is impossible. If a patch conflicts with a manual user "
    "edit, ask the user before choosing on_conflict. The 'reactive' controller is a hand-written reference, not RL. "
    "sync_to_editor puts the world into the open Unreal Editor level; it is not a playtest. capture_editor_view "
    "returns a PNG path rendered by the engine viewport: read the image file to see the world."
)


def build_server(store=None, playtests=None, editor_sync=None):
    store = store or WorldStore()
    playtests = playtests or Playtests()
    editor_sync = editor_sync or EditorSync()
    mcp = FastMCP("sketch-world", instructions=INSTRUCTIONS)

    @mcp.tool()
    def list_worlds() -> dict:
        """List editable worlds and the scene fixtures a new world can start from."""
        return dict(worlds={w: store.revision(w) for w in store.list()}, fixtures=list_fixtures())

    @mcp.tool()
    def create_world(name: str, from_scene: str = "baseline") -> dict:
        """Create an editable world (revision 1) from a validated scene fixture in Content/Scenes."""
        return store.create(name, from_scene)

    @mcp.tool()
    def inspect_world(world: str, entity_ids: list[str] | None = None) -> dict:
        """Read the real current world: revision, entities (meters), user overrides, dependencies,
        2D bridge prechecks and recent history. Call before any patch."""
        return store.inspect(world, entity_ids)

    @mcp.tool()
    def apply_scene_patch(world: str, expected_revision: int, operations: list[dict], mode: str = "preview",
                          on_conflict: str = "fail") -> dict:
        """Preview or apply a validated, versioned patch.
        operations: {"op":"update","id":ID,"set":{center_m|size_m|material_type|description|drawing_color|
                    yaw_deg|path_m|width_m|tree_points_m|outline_m|variant},"unset":[path_m|width_m|outline_m]},
                    {"op":"add","entity":{...full entity...}}, {"op":"delete","id":ID},
                    {"op":"world","set":{"time_of_day":"day"|"night"}} changes lighting and fog.
                    {"op":"world","set":{"route_m":[[x,y], ...]}} changes the gameplay route in meters.
        unset removes a shape field (curved river -> straight, outline removed). A river path_m or an outline_m raises
        the world to schema_version 3 (returned as schema_version before/after).
        expected_revision must equal the current revision. Contract violations apply nothing.
        on_conflict (when a patch touches a manual user edit): fail (default) | keep_user | take_patch.
        Returns created/updated/unchanged/deleted, conflicts, bridge_checks_after and new_revision."""
        return store.patch(world, expected_revision, operations, mode, on_conflict)

    @mcp.tool()
    def record_manual_edit(world: str, entity_id: str, property: str, value: str) -> dict:
        """Record a manual user edit (material_type, description or variant) that later patches must not silently overwrite."""
        return store.record_manual_edit(world, entity_id, property, value)

    @mcp.tool()
    def place_entity(world: str, type: str, center_m: list[float], variant: str | None = None) -> dict:
        """Place one entity by hand (R-30): type 'forest' = one tree at center_m [x, y] (3 x 3 x 6 m; variant
        oak|pine|autumn|mixed) or 'rock'. Stored as a user addition (source manual_add): drawing revisions and reverts
        keep it, and patches cannot change it. Rejected on water, in a house or outside the playable area.
        Returns the inspect_world result with 'placed' (the new entity) and placed_entities."""
        ent = store.place_entity(world, type, center_m, variant=variant, source="manual_add",
                                 provenance=dict(tool="mcp:place_entity"))
        return dict(placed=ent, **store.inspect(world))

    @mcp.tool()
    def revert_world(world: str, to_revision: int, expected_revision: int) -> dict:
        """Undo: create a new revision equal to an earlier one. History is kept."""
        return store.revert(world, to_revision, expected_revision)

    @mcp.tool()
    def run_playtest(world: str, route_m: list[list[float]], controller: str = "both", runs: int = 1, seed: int = 0,
                     level_job: str | None = None) -> dict:
        """Start a real Unreal playtest of the current effective world along route_m ([[x,y],...] meters, ordered).
        controller: ppo (frozen learned policy, walks only) | reactive (hand-written reference, not RL) | both (ppo + reactive)
        | ppo_jump (frozen learned BC+PPO policy that can jump) | reactive_jump (hand-written reference with a jump rule,
        not RL) | both_jump (ppo_jump + reactive_jump). Results report jumps per controller.
        runs: 1..20 runs per controller (default 1). Run 0 starts at the route start; runs 1.. start at a seeded random
        point within 0.5 m of it (numpy default_rng(seed)), so runs differ only by the start. Same frozen policies.
        ppo_jump_level | both_level (ppo_jump + ppo_jump_level) use the policy of a completed train_on_level job
        (level_job) trained on exactly this world revision; that policy is trained and tested on the same world, not
        generalization.
        Returns job_id immediately; poll get_playtest. Typical wall time 10-40 s for runs=1, about 1-2 s more per run."""
        scene = store.effective(world)
        job = playtests.start(world, scene["scene_revision"], scene, route_m, controller, runs=runs, seed=seed, level_job=level_job)
        return dict(job_id=job, world=world, revision=scene["scene_revision"], runs=runs, seed=seed,
                    message="started; poll get_playtest")

    @mcp.tool()
    def train_on_level(world: str, route_m: list[list[float]], steps: int = 65536, seed: int = 31) -> dict:
        """'Train on this level': fine-tune a COPY of the frozen jump policy (ppo_jump) on the current effective world
        and route in real Unreal (steps: multiple of 1024 in 8192..131072; ~155 s for 65,536). The frozen policy is
        never changed. Poll get_playtest(job_id); then compare with
        run_playtest(controller='both_level', level_job=job_id, runs=10). Report the result as trained and tested on
        the same world, not generalization, and only claim an improvement when k/N is higher."""
        scene = store.effective(world)
        job = playtests.start_training(world, scene["scene_revision"], scene, route_m, steps=steps, seed=seed)
        return dict(job_id=job, world=world, revision=scene["scene_revision"], steps=steps, seed=seed,
                    message="training started; poll get_playtest")

    @mcp.tool()
    def get_playtest(job_id: str, include_trace: bool = False) -> dict:
        """Status and, when completed, engine results: result.summary has one aggregate per controller (runs, successes,
        falls, timeouts, label 'k/N runs, seed s', median/min/max sim time of successful runs, jumps, bridge_crossed_runs,
        fall_points with the last support [x, y] m and the water entity fallen into); result.results has every run
        (start, jitter, success/fall/timeout, floor sequence, bridge entry->deck->exit crossing). Hashes and file paths.
        Report rates as 'k/N runs, seed s' for this world and route only, never as a general success rate."""
        return playtests.status(job_id, include_trace)

    @mcp.tool()
    def preview_route_obstacle_repairs(world: str, job_id: str) -> dict:
        """Preview a relocation for a rock found in a completed Unreal stall on the current saved route.

        Returns patch operations and measured stall points. Ask the user before applying any operation.
        After applying, run the same controller, runs and seed again. Treat candidate geometry as provisional.
        """
        scene = store.effective(world)
        status = playtests.status(job_id)
        result = status.get("result")
        revision = scene["scene_revision"]
        options = []
        if status["phase"] == "completed" and result and result["metadata"]["world"] == world:
            for choice in rock_repairs(scene, result):
                patch = store.patch(world, revision, choice["operations"], "preview")
                if not patch.get("reason"):
                    options.append({k: v for k, v in choice.items() if k != "scene"} | {"patch_preview": patch})
        return dict(world=world, expected_revision=revision, job_id=job_id, options=options)

    @mcp.tool()
    def pull_editor_transforms(world: str, mode: str = 'preview', preview_token: str | None = None,
                               on_conflict: str = 'fail') -> dict:
        """Preview Unreal Editor point-entity transforms, then apply an explicitly approved preview token.

        Requires the currently active world to have been synced to this editor. Preview checks the scene contract.
        A stale preview or a changed actor must be reviewed again. Ask before resolving conflicts or applying.
        """
        return stage_editor_transforms(store, editor_sync, world, mode, preview_token, on_conflict)

    @mcp.tool()
    def cancel_playtest(job_id: str) -> dict:
        """Cancel a running playtest."""
        return playtests.cancel(job_id)

    @mcp.tool()
    def sync_to_editor(world: str) -> dict:
        """Put the current effective world into the open Unreal Editor level (stable ids: unchanged entities keep
        their actors). Returns created/updated/unchanged/removed, verified (editor actor labels == entity ids),
        missing/extra labels and wall time. Not a playtest. error='editor_unavailable' when the editor is closed."""
        scene = store.effective(world)
        return dict(world=world, revision=scene["scene_revision"], **editor_sync.sync(scene))

    @mcp.tool()
    def capture_editor_view(world: str, view: str = "perspective") -> dict:
        """Capture the Unreal Editor viewport (view: perspective | overview) framed on the world's size.
        Returns the PNG path and sha256; read the image file to see it. Call sync_to_editor first.
        editor_check.shows_world says whether the editor level holds this world's current effective scene (the
        editor is shared); when it is false, a warning is returned and the image is not this world revision."""
        scene = store.effective(world)
        if view not in ("perspective", "overview"):
            raise ToolError("view must be 'perspective' or 'overview'")
        check = editor_sync.shows(scene)
        out = dict(world=world, revision=scene["scene_revision"], editor_check=check,
                   **editor_sync.capture(scene["world_size_m"], view))
        if not check.get("shows_world"):
            out["warning"] = (f"The editor does not hold {world} r{scene['scene_revision']} "
                              f"({check.get('reason') or check.get('message') or check.get('error')}); do not label this image as that revision.")
        return out

    @mcp.tool()
    def pull_editor_edits(world: str, mode: str = "preview") -> dict:
        """Read body materials the user changed in the open Unreal Editor and map them to catalog material_type keys.
        preview: list proposed manual edits. apply: record them with record_manual_edit, so later drawing revisions
        keep them. Non-catalog materials and variant entities are listed as skipped, never guessed."""
        try:
            return pull_edits(store, editor_sync, world, mode)
        except ValueError as e:
            raise ToolError(str(e)) from e

    return mcp


mcp = build_server()

if __name__ == "__main__":
    print("sketch-world MCP ready (stdio)", file=sys.stderr)
    mcp.run()
