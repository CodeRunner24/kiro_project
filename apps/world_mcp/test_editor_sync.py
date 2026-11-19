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
        if tool == "CaptureViewport":
            return dict(image=dict(mimeType="image/png", data=base64.b64encode(PNG).decode()),
                        cameraLocation=args["captureTransform"]["location"], cameraRotation={}, cameraFOV=90)
        if tool == "IsPIERunning":
            return True
        return None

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

    def test_capture_saves_engine_png_with_hash(self):  # R-15
        fake = FakeEditor()
        out = EditorSync(fake, capture_dir=self.tmp.name).capture([100, 75], "overview")
        with open(out["path"], "rb") as f:
            self.assertEqual(f.read(), PNG)
        self.assertEqual(out["sha256"], hashlib.sha256(PNG).hexdigest())
        cam = [a for _, t, a in fake.calls if t == "SetCameraTransform"][0]["transform"]
        self.assertEqual(cam["location"], dict(x=5000.0, y=3750.0, z=10000.0))
        self.assertEqual(cam["rotation"]["pitch"], -90.0)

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
