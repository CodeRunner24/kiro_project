"""Live Unreal Editor sync (R-15). Steering: .kiro/steering/unreal-editor.md.

Drives the open SketchWorld editor through Unreal's own MCP server (apps/world_mcp/unreal_editor.py):
the project toolset SketchWorldTools calls ASketchWorldBuilder::ApplySceneJsonText (stable ids,
Signature diff, transient editor actors); SceneTools.find_actors + ActorTools.get_label verify the
result independently of the builder; EditorAppToolset captures the viewport and starts PIE.
A sync is not a playtest: physics results come only from run_playtest.
"""
import base64
import hashlib
import json
import math
import os
import time

from unreal_editor import EditorToolError, EditorUnavailable, UnrealEditor
from world_store import scene_sha256
from kiro_checks import YAW_TYPES

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
CAPTURE_DIR = os.path.join(ROOT, "runtime", "editor_captures")   # git-ignored

SW = "sketch_world_toolset.tools.SketchWorldTools"
SCENE = "editor_toolset.toolsets.scene.SceneTools"
ACTOR = "editor_toolset.toolsets.actor.ActorTools"
APP = "EditorToolset.EditorAppToolset"
BUILDER_CLASS = "/Script/SketchWorld.SketchWorldBuilder"
BUILDER_LABEL = "JSON World Builder"
CHANNELS = ["ObjectTypeQuery1"]   # find_actors needs a non-empty list
SYNC_TAG = "SketchEditorSync"
OBJECT = "editor_toolset.toolsets.object.ObjectTools"
# Same fixed catalog as ASketchWorldBuilder::ApplyJson (material_type -> asset name).
CATALOG = {"grass": "M_Grass", "water": "M_Water", "brick": "M_Brick", "wood": "M_Wood", "mud": "M_Mud", "stone": "M_Stone"}
KEY_BY_ASSET = {v: k for k, v in CATALOG.items()}
VIEWS = ("overview", "perspective")
# CaptureViewport requires an annotations config; grid and labels off = the plain engine render.
NO_ANNOTATIONS = dict(gridSpacing=0, gridExtent=0, gridHeight=0, maxLabelDistance=0,
                      classFilter=dict(refPath="/Script/SketchWorld.SketchEntity"), maxLabels=0)


def editor_errors(fn):
    """Map an unreachable editor to a structured error dict instead of raising."""
    def wrapper(*args, **kwargs):
        try:
            return fn(*args, **kwargs)
        except EditorUnavailable as e:
            return dict(error="editor_unavailable", message=str(e))
        except EditorToolError as e:
            return dict(error="editor_tool_error", message=str(e))
    wrapper.__name__, wrapper.__doc__ = fn.__name__, fn.__doc__
    return wrapper


def camera_transform(world_size_m, view):
    """Viewport camera pose in Unreal cm/degrees.

    overview: top-down, max(W, H) m above the map center.
    perspective: the angled eye/target of ASketchWorldBuilder::ConfigureCamera (perspective branch)."""
    if view not in VIEWS:
        raise ValueError(f"view must be one of {VIEWS}")
    w, h = float(world_size_m[0]) * 100, float(world_size_m[1]) * 100
    if view == "overview":
        loc, rot = (w / 2, h / 2, max(w, h)), (-90.0, -90.0, 0.0)
    else:
        target, eye = (w * 0.5, h * 0.45, 0.0), (w * 0.5, h * 1.55, max(w, h) * 0.62)
        d = [t - e for t, e in zip(target, eye)]
        rot = (math.degrees(math.atan2(d[2], math.hypot(d[0], d[1]))), math.degrees(math.atan2(d[1], d[0])), 0.0)
        loc = eye
    return dict(location=dict(x=loc[0], y=loc[1], z=loc[2]),
                rotation=dict(pitch=rot[0], yaw=rot[1], roll=rot[2]),
                scale=dict(x=1.0, y=1.0, z=1.0))


def _loads(value):
    return json.loads(value) if isinstance(value, str) else value


def _same(a, b, tol=1e-6):
    """Structural equality with a numeric tolerance (the engine re-serializes the synced document)."""
    if isinstance(a, dict) and isinstance(b, dict):
        return a.keys() == b.keys() and all(_same(a[k], b[k], tol) for k in a)
    if isinstance(a, list) and isinstance(b, list):
        return len(a) == len(b) and all(_same(x, y, tol) for x, y in zip(a, b))
    if isinstance(a, (int, float)) and isinstance(b, (int, float)) and not isinstance(a, bool) and not isinstance(b, bool):
        return abs(a - b) <= tol * max(1.0, abs(a), abs(b))
    return a == b


class EditorSync:
    def __init__(self, editor=None, capture_dir=CAPTURE_DIR):
        self.editor = editor or UnrealEditor(timeout=120)
        self.capture_dir = capture_dir
        self._builder = None

    def _find(self, **kw):
        args = dict(name="", tag="", collision_channels=CHANNELS)
        args.update(kw)
        return self.editor.call(SCENE, "find_actors", **args) or []

    def find_builder(self):
        """refPath dict of the SketchWorldBuilder in the current level; spawns one at the origin if none."""
        if self._builder:
            return self._builder
        found = self._find(actor_type=dict(refPath=BUILDER_CLASS)) or self._find(name=BUILDER_LABEL)
        if not found:
            self.editor.call(SCENE, "add_to_scene_from_class", actor_type=dict(refPath=BUILDER_CLASS),
                             name=BUILDER_LABEL, xform=dict(location=dict(x=0, y=0, z=0),
                                                            rotation=dict(pitch=0, yaw=0, roll=0),
                                                            scale=dict(x=1, y=1, z=1)))
            found = self._find(actor_type=dict(refPath=BUILDER_CLASS))
        if not found:
            raise EditorToolError("No SketchWorldBuilder in the current level and spawning one failed")
        self._builder = found[0]
        return self._builder

    def summary(self):
        return _loads(self.editor.call(SW, "get_sync_summary", builder=self.find_builder()))

    @editor_errors
    def shows(self, scene):
        """Does the open editor level hold this scene? Compares the builder's last synced document (engine memory,
        get_sync_document) with the scene, ignoring the rebased scene_revision/base_revision. The editor is shared
        (Studio, experiments, Kiro), so a capture is labelled with what the engine says it holds."""
        raw = self.editor.call(SW, "get_sync_document", builder=self.find_builder())
        doc = _loads(raw) if raw else None
        strip = lambda s: {k: v for k, v in s.items() if k not in ("scene_revision", "base_revision")}
        if not doc:
            return dict(shows_world=False, method="sync_document", reason="the editor builder has no synced document")
        same = _same(strip(doc), strip(scene))
        return dict(shows_world=same, method="sync_document", editor_document_revision=doc.get("scene_revision"),
                    editor_entity_ids=sorted(e["id"] for e in doc.get("entities", [])),
                    reason="" if same else "the editor holds a different scene; call sync_to_editor for this world first")

    def labels(self):
        """[(label, actor refPath)] of every editor-sync actor, read through the editor's own tools."""
        return [(self.editor.call(ACTOR, "get_label", actor=a), a["refPath"]) for a in self._find(tag=SYNC_TAG)]

    @editor_errors
    def transform_edits(self, scene):
        """Translate editor transforms for the authored point entities in the synced document."""
        match = self.shows(scene)
        if 'error' in match:
            return match
        if not match['shows_world']:
            return dict(error='scene_mismatch', message=match['reason'])
        operations, skipped = [], []
        point_types = {e['id']: e for e in scene['entities'] if e['type'] in YAW_TYPES}
        for label, path in sorted(self.labels()):
            entity = point_types.get(label)
            if entity is None:
                continue
            if label.startswith('placed_'):
                skipped.append(dict(id=label, reason='User-placed entities are kept separately from drawing revisions.'))
                continue
            xform = self.editor.call(ACTOR, 'get_actor_transform', actor=dict(refPath=path))
            loc, rot, scale = (xform[key] for key in ('location', 'rotation', 'scale'))
            xyz = ('x', 'y', 'z')
            fixed_z = entity['type'] in ('house', 'bridge', 'rock', 'tower')
            unsupported_z = fixed_z and abs(loc['z']) > .2
            if unsupported_z or abs(rot['pitch']) > .02 or abs(rot['roll']) > .02 or min(scale.values()) <= 0:
                skipped.append(dict(id=label, reason='Tilt, height offset or reflected scale is outside the scene geometry.'))
                continue
            center = [round(loc[axis] / 100., 3) for axis in xyz]
            if fixed_z:
                center[2] = entity['center_m'][2]
            yaw = round((rot['yaw'] + 180) % 360 - 180, 2)
            size = [round(value * scale[axis], 3) for value, axis in zip(entity['size_m'], xyz)]
            updates = {}
            if not _same(center, entity['center_m'], .0002):
                updates['center_m'] = center
            if abs((yaw - entity.get('yaw_deg', 0) + 180) % 360 - 180) > .02:
                updates['yaw_deg'] = yaw
            if not _same(size, entity['size_m'], .0002):
                updates['size_m'] = size
            if updates:
                operations.append(dict(op='update', id=label, set=updates))
        return dict(operations=operations, skipped=skipped)

    @editor_errors
    def sync(self, scene):
        """Apply the scene in the open editor, then verify actor labels == scene entity ids."""
        t0 = time.perf_counter()
        applied = _loads(self.editor.call(SW, "apply_scene_json", builder=self.find_builder(),
                                          scene_json=json.dumps(scene)))
        labels = [label for label, _ in self.labels()]
        ids = {e["id"] for e in scene["entities"]}
        missing = sorted(ids - set(labels))
        extra = sorted(l for l in labels if l not in ids) + sorted({l for l in labels if l in ids and labels.count(l) > 1})
        summary = self.summary()
        return dict(applied=applied, verified=bool(applied.get("success")) and not missing and not extra,
                    missing=missing, extra=extra, summary=summary, scene_revision=scene.get("scene_revision"),
                    wall_s=round(time.perf_counter() - t0, 3))

    def body_material(self, actor_path):
        """refPath of the Body component's first override material in the editor, or None."""
        props = _loads(self.editor.call(OBJECT, "get_properties", instance=dict(refPath=actor_path + ".Body"),
                                        properties=["OverrideMaterials"]))
        mats = (props or {}).get("OverrideMaterials") or []
        return mats[0]["refPath"] if mats and mats[0] else None

    @editor_errors
    def material_edits(self, scene):
        """Body materials changed in the editor that map to a catalog key -> proposed material_type edits.

        Skipped: actors without a single body material (curved terrain/river, forest, lake, road), entities with a
        `variant` (the variant picks the look), and non-catalog materials (they cannot be expressed in the contract)."""
        entities = {e["id"]: e for e in scene["entities"]}
        proposals, skipped = [], []
        for label, path in self.labels():
            e = entities.get(label)
            ref = self.body_material(path) if e else None
            if not ref:
                continue
            key = KEY_BY_ASSET.get(ref.rsplit(".", 1)[-1])
            if e.get("variant"):
                skipped.append(dict(entity_id=label, editor_material=ref, reason="variant sets the look"))
            elif key is None:
                skipped.append(dict(entity_id=label, editor_material=ref, reason="not a catalog material"))
            elif key != e["material_type"]:
                proposals.append(dict(entity_id=label, property="material_type", value=key,
                                      scene_value=e["material_type"], editor_material=ref))
        return dict(proposals=proposals, skipped=skipped)

    @editor_errors
    def capture(self, world_size_m, view="overview", out_path=None):
        """Set the viewport camera, capture the engine-rendered viewport, save the PNG."""
        xform = camera_transform(world_size_m, view)
        self.editor.call(APP, "SetCameraTransform", transform=xform)
        cap = self.editor.call(APP, "CaptureViewport", captureTransform=xform, bShowUI=False,
                               annotations=NO_ANNOTATIONS)
        data = base64.b64decode(cap["image"]["data"])
        if not out_path:
            os.makedirs(self.capture_dir, exist_ok=True)
            out_path = os.path.join(self.capture_dir, f"{time.strftime('%Y%m%d_%H%M%S')}_{view}.png")
        os.makedirs(os.path.dirname(os.path.abspath(out_path)), exist_ok=True)
        with open(out_path, "wb") as f:
            f.write(data)
        return dict(path=os.path.abspath(out_path), sha256=hashlib.sha256(data).hexdigest(), view=view,
                    bytes=len(data), mime=cap["image"].get("mimeType"), camera_location=cap.get("cameraLocation"),
                    camera_rotation=cap.get("cameraRotation"), camera_fov=cap.get("cameraFOV"))

    @editor_errors
    def play_in_editor(self, warmup_s=1.0):
        """Start Play In Editor in the level viewport; returns the tool response and IsPIERunning."""
        res = self.editor.call(APP, "StartPIE", options=dict(bSimulate=False, playMode="PlayMode_InViewPort",
                                                              warmupSeconds=warmup_s))
        return dict(start_response=res, running=bool(self.editor.call(APP, "IsPIERunning")))

    @editor_errors
    def stop_play(self):
        res = self.editor.call(APP, "StopPIE")
        return dict(stop_response=res, running=bool(self.editor.call(APP, "IsPIERunning")))


def pull_editor_edits(store, sync, world, mode="preview"):
    """R-04 + R-15: turn material edits made in the editor into recorded manual edits (apply) or proposals (preview)."""
    if mode not in ("preview", "apply"):
        raise ValueError("mode must be 'preview' or 'apply'")
    scene = store.effective(world)
    found = sync.material_edits(scene)
    if "error" in found:
        return dict(world=world, mode=mode, **found)
    recorded = [store.record_manual_edit(world, p["entity_id"], p["property"], p["value"]) for p in found["proposals"]] \
        if mode == "apply" else []
    return dict(world=world, mode=mode, revision=scene["scene_revision"], recorded=recorded, **found)


def stage_editor_transforms(store, sync, world, mode='preview', token=None, on_conflict='fail'):
    if mode not in ('preview', 'apply'):
        raise ValueError('mode must be preview or apply')
    scene = store.effective(world)
    proposed = sync.transform_edits(scene)
    if 'error' in proposed:
        return proposed
    operations = proposed['operations']
    revision = scene['scene_revision']
    signature = scene_sha256(dict(scene=scene, world=world, operations=operations))
    base = dict(world=world, revision=revision, preview_token=signature, **proposed)
    if mode == 'apply' and signature != token:
        return dict(**base, error='preview_changed', message='Preview the current editor transforms before applying them.')
    if not operations:
        return dict(**base, applied=False, no_change=True)
    return dict(**base, patch=store.patch(world, revision, operations, mode, on_conflict=on_conflict, origin='editor_transform'))
