"""Tests for the Studio backend that need neither Reflex nor Unreal (R-16 launcher, R-18 timeline, R-19c choices)."""
import os
import sys
import tempfile
import unittest
from pathlib import Path

import cv2

import pipeline
from world_store import WorldStore

sys.path.insert(0, str(pipeline.ROOT / "apps/sketch_to_world"))
from test_extract import painted  # noqa: E402


class PlayCommandTest(unittest.TestCase):
    def test_command_line(self):
        cmd = pipeline.play_command("studio_abc123_play")
        self.assertIsInstance(cmd, list)  # passed to Popen as a list: no shell
        self.assertEqual(cmd[0], str(pipeline.UE))
        self.assertEqual(cmd[1], str(pipeline.PROJECT))
        for arg in ("/Game/SketchWorld/Maps/Demo", "-game", "-windowed", "-ResX=1600", "-ResY=900",
                    "-SketchBaseline=studio_abc123_play.json", "-SketchRevision=studio_abc123_play.json"):
            self.assertIn(arg, cmd)
        self.assertFalse(any(a.startswith("-SketchRLPort") for a in cmd))  # play mode, not an RL run

    def test_fixture_is_a_bare_name(self):
        for bad in ("../baseline", "a/b", r"a\b", "x.json", "x y", "x;calc", "", "-SketchRLPort=1", "a" * 81, None, 3):
            with self.assertRaises(ValueError, msg=repr(bad)):
                pipeline.play_command(bad)


class HumanInTheLoopTest(unittest.TestCase):
    """R-19c: look choices are user overrides that survive a drawing revision; confirmations and type changes (R-19a flags);
    R-18 timeline badges. Synthetic painted map (apps/sketch_to_world/test_extract.painted), temp store and sessions."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.saved = pipeline.STORE, pipeline.SESSIONS
        pipeline.STORE = WorldStore(os.path.join(self.tmp.name, "worlds"))
        pipeline.SESSIONS = Path(self.tmp.name) / "sessions"
        self.sess = pipeline.Session()
        cv2.imwrite(str(self.sess.path("drawing.png")), painted())
        self.scene = pipeline.interpret(self.sess, self.sess.path("drawing.png"), [50.0, 30.0], "cv")

    def tearDown(self):
        pipeline.STORE, pipeline.SESSIONS = self.saved
        (pipeline.SCENES / f"studio_{self.sess.id}.json").unlink(missing_ok=True)
        self.tmp.cleanup()

    def test_choice_survives_revision(self):
        groups = {g["type"]: g for g in pipeline.variant_groups(self.scene)}
        self.assertEqual(groups["terrain"]["options"], ["lawn", "meadow_flowers", "dry_grass", "autumn"])
        self.assertEqual(groups["terrain"]["current"], "")
        pipeline.set_variant(self.sess, "terrain", "autumn")
        pipeline.create_world(self.sess)
        world = pipeline.world_name(self.sess)
        self.assertEqual(pipeline.STORE.override_sources(world), {"terrain_1": {"variant": "user_choice"}})
        river = next(e for e in pipeline.STORE.effective(world)["entities"] if e["type"] == "river")
        ops = [dict(op="update", id=river["id"], set=dict(size_m=[river["size_m"][0] + 2, *river["size_m"][1:]]))]
        r = pipeline.apply_ops(self.sess, ops)
        self.assertTrue(r["applied"], r.get("reason"))
        self.assertEqual(r["preserved_user_overrides"], {"terrain_1": {"variant": "autumn"}})
        terrain = next(e for e in pipeline.STORE.effective(world)["entities"] if e["type"] == "terrain")
        self.assertEqual(terrain["variant"], "autumn")
        pipeline.set_variant(self.sess, "terrain", "lawn", built=True)  # after the build: recorded at once
        self.assertEqual(pipeline.STORE.overrides(world)["terrain_1"]["variant"], "lawn")
        with self.assertRaises(pipeline.DrawingError):
            pipeline.set_variant(self.sess, "terrain", "", built=True)
        with self.assertRaises(pipeline.DrawingError):
            pipeline.set_variant(self.sess, "terrain", "glass")

    def test_confirm_and_change_type(self):
        forest = next(e for e in self.scene["entities"] if e["type"] == "forest")
        pipeline.confirm_entity(self.sess, forest["id"])
        self.assertEqual(pipeline.confirmations(pipeline._scene(self.sess)), [])
        new_id = pipeline.change_type(self.sess, forest["id"], "meadow")
        e = next(x for x in pipeline._scene(self.sess)["entities"] if x["id"] == new_id)
        self.assertEqual((new_id, e["type"]), ("meadow_1", "meadow"))
        self.assertNotIn("tree_points_m", e)
        self.assertIn("user changed type forest -> meadow", e["provenance"]["type"])
        with self.assertRaises(pipeline.DrawingError):
            pipeline.change_type(self.sess, "river_1", "lake")

    def test_badges(self):
        ok = dict(controller="ppo_jump", runs=10, successes=10, falls=0, fall_points=[])
        fell = dict(controller="reactive_jump", runs=10, successes=6, falls=4, fall_points=[dict(last_support_m=[30.52, 20.0])])
        text, cls = pipeline.playtest_badge(dict(summary=[ok, fell]))
        self.assertEqual((text, cls), ("PPO crossed 10/10 · ref 6/10, fell at x=30.5", "fall"))
        self.assertEqual(pipeline.playtest_badge(dict(summary=[dict(ok, successes=3)]))[1], "timeout")


if __name__ == "__main__":
    unittest.main()
