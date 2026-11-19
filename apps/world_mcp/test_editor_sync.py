"""R-15 editor sync tests without Unreal: a FakeEditor records calls and returns canned responses."""
import base64
import hashlib
import json
import os
import tempfile
import unittest

import editor_sync as es
from editor_sync import EditorSync, camera_transform
from unreal_editor import EditorUnavailable
from world_store import WorldStore

BUILDER = {"refPath": "/Game/SketchWorld/Maps/Demo.Demo:PersistentLevel.SketchWorldBuilder_0"}
PNG = b"\x89PNG\r\n\x1a\nfake"


class FakeEditor:
    def __init__(self, labels=None, unavailable=False):
        self.calls, self.labels, self.unavailable = [], labels, unavailable

    def call(self, toolset, tool, **args):
        self.calls.append((toolset, tool, args))
        if self.unavailable:
            raise EditorUnavailable("Unreal Editor MCP not reachable at http://127.0.0.1:8001/mcp")
        if tool == "find_actors":
            if args.get("actor_type"):
                return [BUILDER]
            labels = self.labels if self.labels is not None else [e["id"] for e in json.loads(self.scene_json())["entities"]]
            return [{"refPath": f"/Game/Demo.Demo:PersistentLevel.{label}#"} for label in labels]
        if tool == "get_label":
            return args["actor"]["refPath"].rsplit(".", 1)[1].rstrip("#")
        if tool == "apply_scene_json":
            n = len(json.loads(args["scene_json"])["entities"])
            return json.dumps(dict(success=True, error="", created=n, updated=0, unchanged=0, removed=0,
                                   revision=1, entity_count=n))
        if tool == "get_sync_summary":
            return json.dumps(dict(revision=1, entities=[]))
        if tool == "get_sync_document":  # the builder keeps the last applied document, rebased (revision 7 here)
            sent = [a["scene_json"] for _, t, a in self.calls if t == "apply_scene_json"]
            return json.dumps({**json.loads(sent[-1]), "scene_revision": 7, "base_revision": 6}) if sent else ""
        if tool == "CaptureViewport":
            return dict(image=dict(mimeType="image/png", data=base64.b64encode(PNG).decode()),
                        cameraLocation=args["captureTransform"]["location"], cameraRotation={}, cameraFOV=90)
        if tool == "IsPIERunning":
            return True
        if tool == "get_properties":
            label = args["instance"]["refPath"].rsplit(".", 2)[1].rstrip("#")
            ref = self.materials.get(label)
            return json.dumps(dict(OverrideMaterials=[dict(refPath=ref)] if ref else []))
        return None

    materials = {}

    def scene_json(self):
        return next(a["scene_json"] for _, t, a in self.calls if t == "apply_scene_json")


class EditorSyncTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.store = WorldStore(os.path.join(self.tmp.name, "worlds"))
        self.store.create("demo", "baseline")
        self.scene = self.store.effective("demo")

    def tearDown(self):
        self.tmp.cleanup()

    def test_sync_payload_is_the_effective_scene(self):  # R-15
        fake = FakeEditor()
        out = EditorSync(fake).sync(self.scene)
        sent = [a for ts, t, a in fake.calls if t == "apply_scene_json"]
        self.assertEqual(len(sent), 1)
        self.assertEqual(json.loads(sent[0]["scene_json"]), self.scene)
        self.assertEqual(sent[0]["builder"], BUILDER)
        self.assertEqual(fake.calls[0][0], es.SCENE)
        self.assertIn(es.CHANNELS[0], fake.calls[0][2]["collision_channels"])
        self.assertTrue(out["verified"])
        self.assertEqual((out["missing"], out["extra"]), ([], []))

    def test_verification_detects_missing_and_extra_labels(self):  # R-15
        ids = [e["id"] for e in self.scene["entities"]]
        out = EditorSync(FakeEditor(labels=ids[1:] + ["stray_actor"])).sync(self.scene)
        self.assertFalse(out["verified"])
        self.assertEqual(out["missing"], [ids[0]])
        self.assertEqual(out["extra"], ["stray_actor"])
        dup = EditorSync(FakeEditor(labels=ids + [ids[0]])).sync(self.scene)
        self.assertFalse(dup["verified"])
        self.assertEqual(dup["extra"], [ids[0]])

    def test_unavailable_editor_is_a_structured_error(self):  # R-15
        sync = EditorSync(FakeEditor(unavailable=True))
        for out in (sync.sync(self.scene), sync.capture([100, 75]), sync.play_in_editor(), sync.stop_play()):
            self.assertEqual(out["error"], "editor_unavailable")
            self.assertIn("127.0.0.1:8001", out["message"])

    def test_shows_compares_the_editor_document_with_the_world(self):  # R-15 review: captures name what the editor holds
        sync = EditorSync(FakeEditor())
        self.assertFalse(sync.shows(self.scene)["shows_world"])  # nothing synced yet
        sync.sync(self.scene)
        same = sync.shows(self.scene)
        self.assertTrue(same["shows_world"], same)
        self.assertEqual(same["editor_document_revision"], 7)  # rebased revision is ignored
        other = self.store.patch("demo", 1, [dict(op="update", id="river_1", set=dict(size_m=[22.0, 75.0, 0.2]))], "apply")
        self.assertTrue(other["applied"])
        moved = sync.shows(self.store.effective("demo"))
        self.assertFalse(moved["shows_world"])
        self.assertIn("sync_to_editor", moved["reason"])
        self.assertEqual(EditorSync(FakeEditor(unavailable=True)).shows(self.scene)["error"], "editor_unavailable")

    def test_capture_saves_engine_png_with_hash(self):  # R-15
        fake = FakeEditor()
        out = EditorSync(fake, capture_dir=self.tmp.name).capture([100, 75], "overview")
        with open(out["path"], "rb") as f:
            self.assertEqual(f.read(), PNG)
        self.assertEqual(out["sha256"], hashlib.sha256(PNG).hexdigest())
        cam = [a for _, t, a in fake.calls if t == "SetCameraTransform"][0]["transform"]
        self.assertEqual(cam["location"], dict(x=5000.0, y=3750.0, z=10000.0))
        self.assertEqual(cam["rotation"]["pitch"], -90.0)

    def _editor_with_materials(self, materials):
        fake = FakeEditor(labels=[e["id"] for e in self.scene["entities"]])
        fake.materials = materials
        return fake

    def test_pull_proposes_only_catalog_material_changes(self):  # R-04, R-15 stretch
        mat = "/Game/SketchWorld/Materials/{0}.{0}".format
        scene = json.loads(json.dumps(self.scene))
        scene["entities"].append(dict(id="house_9", type="house", material_type="brick", variant="wood"))
        fake = self._editor_with_materials({"house_1": mat("M_Stone"), "bridge_1": mat("M_Wood"),
                                            "river_1": "/Game/Other/M_Glass.M_Glass", "house_9": mat("M_Wood")})
        fake.labels.append("house_9")
        out = EditorSync(fake).material_edits(scene)
        self.assertEqual([(p["entity_id"], p["value"], p["scene_value"]) for p in out["proposals"]],
                         [("house_1", "stone", "brick")])
        self.assertEqual(sorted((s["entity_id"], s["reason"]) for s in out["skipped"]),
                         [("house_9", "variant sets the look"), ("river_1", "not a catalog material")])

    def test_pull_apply_records_manual_edit_that_survives_a_revision(self):  # R-04, R-15 stretch
        fake = self._editor_with_materials({"house_1": "/Game/SketchWorld/Materials/M_Stone.M_Stone"})
        preview = es.pull_editor_edits(self.store, EditorSync(fake), "demo", "preview")
        self.assertEqual((len(preview["proposals"]), preview["recorded"]), (1, []))
        self.assertNotIn("house_1", self.store.overrides("demo"))
        applied = es.pull_editor_edits(self.store, EditorSync(fake), "demo", "apply")
        self.assertEqual(len(applied["recorded"]), 1)
        rev = self.store.revision("demo")
        self.store.patch("demo", rev, [dict(op="update", id="river_1", set=dict(size_m=[22.0, 75.0, 0.2]))], "apply")
        house = next(e for e in self.store.effective("demo")["entities"] if e["id"] == "house_1")
        self.assertEqual(house["material_type"], "stone")
        with self.assertRaises(ValueError):
            es.pull_editor_edits(self.store, EditorSync(fake), "demo", "merge")

    def test_perspective_camera_matches_builder(self):  # R-15: ConfigureCamera perspective eye/target
        cam = camera_transform([100, 75], "perspective")
        for axis, want in (("x", 5000.0), ("y", 11625.0), ("z", 6200.0)):
            self.assertAlmostEqual(cam["location"][axis], want, places=6)
        self.assertAlmostEqual(cam["rotation"]["yaw"], -90.0)
        self.assertTrue(-45 < cam["rotation"]["pitch"] < -30)
        with self.assertRaises(ValueError):
            camera_transform([100, 75], "side")


if __name__ == "__main__":
    unittest.main(verbosity=2)
