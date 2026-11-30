"""Tests for the Studio backend that need neither Reflex nor Unreal (R-16 launcher, R-18 timeline, R-19c choices)."""
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import cv2
import numpy as np

import pipeline
from world_store import WorldStore

sys.path.insert(0, str(pipeline.ROOT / "apps/sketch_to_world"))
from test_extract import painted, TAN, BROWN, RED  # noqa: E402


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


class IndependentRouteTests(unittest.TestCase):
    def test_disconnected_red_strokes_do_not_supply_half_a_route(self):
        with tempfile.TemporaryDirectory() as folder, mock.patch.object(pipeline, "SESSIONS", Path(folder)):
            sess = pipeline.Session()
            ink = np.full((600, 800, 3), 255, np.uint8)
            cv2.line(ink, (40, 300), (290, 300), (0, 0, 255), 10)
            cv2.line(ink, (465, 300), (755, 300), (0, 0, 255), 10)
            drawing = sess.path("drawing.png")
            cv2.imwrite(str(drawing), ink)
            scene = pipeline.interpret(sess, drawing, [80.0, 60.0], "cv")
            route = json.loads(sess.path("route.json").read_text(encoding="utf-8"))
            self.assertEqual(route["status"], "invalid")
            self.assertIn("separate strokes", route["error"])
            self.assertEqual(scene["route_m"], [])

    def test_hybrid_recovers_tent_and_ink_roads_without_moving_route(self):
        image = np.full((720, 960, 3), 255, np.uint8)
        orange, dark = (0, 132, 255), (40, 45, 60)
        for x in (200, 400, 650):
            cv2.fillConvexPoly(image, np.array([[x - 26, 429], [x + 26, 429], [x, 378]]), orange)
        for x in (200, 400):
            cv2.fillConvexPoly(image, np.array([[x - 8, 429], [x + 8, 429], [x, 405]]), dark)
        cv2.line(image, (50, 150), (850, 150), BROWN, 13)
        cv2.line(image, (50, 210), (470, 210), BROWN, 13)
        cv2.line(image, (80, 580), (840, 580), RED, 9)
        mask = pipeline.route_mask(cv2.cvtColor(image, cv2.COLOR_BGR2HSV))
        route = pipeline.route_from_mask(mask, [60, 40])
        road = np.zeros_like(mask)
        cv2.rectangle(road, (40, 108), (880, 195), 255, -1)
        hill = np.zeros_like(mask)
        cv2.circle(hill, (200, 416), 10, 255, -1)
        with tempfile.TemporaryDirectory() as folder:
            out = Path(folder)
            cv2.imwrite(str(out / 'final_road_1.png'), road)
            cv2.imwrite(str(out / 'final_hill_1.png'), hill)
            (out / 'hybrid_log.json').write_text(json.dumps({'legend_bbox_px': [356, 352, 448, 467]}), encoding='utf-8')
            scene = pipeline.scene_from_hybrid_masks(out, mask, [60, 40], route, [], drawing=image)
        self.assertEqual(scene['route_m'], route)
        (tent,) = [e for e in scene['entities'] if e['type'] == 'tent']
        self.assertAlmostEqual(tent['center_m'][0], 12.5, places=1)
        self.assertIn('confirm its type', tent['confirmation_reason'])
        self.assertFalse(any(e['type'] == 'hill' for e in scene['entities']))
        roads = [e for e in scene['entities'] if e['type'] == 'road']
        self.assertEqual(len(roads), 2)
        self.assertTrue(all('brown ink' in e['provenance']['geometry'] for e in roads))
        self.assertEqual({round(e['center_m'][1], 1) for e in roads}, {8.3, 11.7})

    def test_redraw_replaces_disconnected_route_and_rejects_edge_start(self):
        with tempfile.TemporaryDirectory() as folder, mock.patch.object(pipeline, "SESSIONS", Path(folder)):
            sess = pipeline.Session()
            ink = np.full((600, 800, 3), 255, np.uint8)
            drawing = sess.path("drawing.png")
            cv2.imwrite(str(drawing), ink)
            pipeline.interpret(sess, drawing, [80.0, 60.0], "cv")
            with self.assertRaisesRegex(ValueError, "start must be at least"):
                pipeline.correct_route(sess, "redraw", [[0, .3], [.5, .3]], revision=0)
            self.assertEqual(pipeline._scene(sess)["route_m"], [])
            pipeline.correct_route(sess, "redraw", [[.1, .3], [.5, .3], [.7, .45]], revision=0)
            self.assertEqual(pipeline._scene(sess)["route_m"], [[8, 18], [40, 18], [56, 27]])
            self.assertEqual(json.loads(sess.path("manual_route.json").read_text()), pipeline._scene(sess)["route_m"])

    def test_explicit_type_choice_survives_unique_matching_redraw(self):
        scene = json.loads((pipeline.ROOT / 'unreal/SketchWorld/Content/Scenes/baseline.json').read_text(encoding='utf-8'))
        house = next(e for e in scene['entities'] if e['type'] == 'house')
        previous = json.loads(json.dumps(scene))
        prior_house = next(e for e in previous['entities'] if e['id'] == house['id'])
        pipeline.change_entity_type(prior_house, 'well', {e['id'] for e in previous['entities']})
        redrawn = pipeline.retain_type_corrections(previous, scene)
        self.assertEqual(house['type'], 'house')
        well = next(e for e in redrawn['entities'] if e['type'] == 'well')
        self.assertEqual(well['center_m'], house['center_m'])
        self.assertEqual(well['provenance']['user_type_from'], 'house')

    def test_asset_kit_preserves_an_individual_choice(self):
        with tempfile.TemporaryDirectory() as folder, mock.patch.object(pipeline, 'SESSIONS', Path(folder)):
            sess = pipeline.Session()
            scene = json.loads((pipeline.ROOT / 'unreal/SketchWorld/Content/Scenes/baseline.json').read_text(encoding='utf-8'))
            cv2.imwrite(str(sess.path('drawing.png')), np.full((400, 500, 3), 255, np.uint8))
            pipeline._save_scene(sess, scene)
            pipeline.set_variant(sess, 'house', 'stone')
            self.assertIn('terrain_1', pipeline.apply_asset_kit(sess, 'market'))
            entities = {e['id']: e for e in pipeline._scene(sess)['entities']}
            self.assertEqual(entities['house_1']['variant'], 'stone')
            self.assertEqual(entities['terrain_1']['variant'], 'dry_grass')

    def test_documented_gameplay_marks_preserve_the_three_distinct_shapes(self):
        from gameplay_ink import scan_gameplay_ink
        image = np.full((600, 800, 3), 255, np.uint8)

        def bgr(hue):
            return tuple(int(v) for v in cv2.cvtColor(np.uint8([[[hue, 255, 255]]]), cv2.COLOR_HSV2BGR)[0, 0])

        cv2.circle(image, (90, 110), 14, bgr(95), 4)
        cv2.rectangle(image, (190, 180), (218, 208), bgr(146), 4)
        cv2.polylines(image, [np.array([[400,385],[415,400],[400,415],[385,400]])], True, bgr(28), 4)
        cv2.rectangle(image, (600, 400), (632, 419), bgr(28), 4)  # same gold, wrong outline
        result = scan_gameplay_ink(image, [60, 40])
        self.assertEqual({mark['kind'] for mark in result}, {'start', 'checkpoint', 'collectible'})
        self.assertEqual(len(result), 3)

    def test_drawing_revision_reports_a_manual_transform_conflict(self):
        ref = {'entities': [{'id': 'house_1', 'center_m': [10, 5, 0], 'yaw_deg': 0}]}
        current = {'scene_revision': 4, 'entities': [{'id': 'house_1', 'center_m': [12, 5, 0], 'yaw_deg': 25}]}
        history = [
            dict(revision=2, source='editor_transform', operations=[dict(op='update', id='house_1',
                 set={'center_m': [12, 5, 0], 'yaw_deg': 25})]),
            dict(revision=3, source='studio_transform', operations=[dict(op='update', id='house_1', set={'yaw_deg': 40})]),
            dict(revision=4, source='revert_world:2', operations=[]),
        ]
        proposed = [dict(op='update', id='house_1', set={'center_m': [14, 5, 0], 'material_type': 'wood'}, unset=['yaw_deg'])]
        kept, conflicts, preserved = pipeline.protect_drawn_geometry(proposed, history, ref, current)
        self.assertEqual(kept, [dict(op='update', id='house_1', set={'material_type': 'wood'})])
        self.assertEqual(conflicts[0]['user_value'], [12, 5, 0])
        self.assertEqual(conflicts[0]['patch_value'], [14, 5, 0])
        self.assertEqual(conflicts[1], dict(entity='house_1', property='yaw_deg', user_value=25, patch_value=None))
        self.assertIn('yaw_deg', preserved['house_1'])
        self.assertEqual(proposed[0]['set']['center_m'], [14, 5, 0])

    def test_cv_keeps_route_when_brown_road_is_branched(self):
        with tempfile.TemporaryDirectory() as folder, mock.patch.object(pipeline, "SESSIONS", Path(folder)):
            sess = pipeline.Session()
            drawing = sess.path("drawing.png")
            cv2.imwrite(str(drawing), painted(branched_road=True))
            scene = pipeline.interpret(sess, drawing, [50.0, 30.0], "cv")
            route = json.loads(sess.path("route.json").read_text(encoding="utf-8"))
            diagnostics = json.loads(sess.path("scene_diagnostics.json").read_text(encoding="utf-8"))
            self.assertEqual(route["status"], "extracted")
            self.assertEqual(route["route_m"], scene["route_m"])
            self.assertGreaterEqual(len(scene["route_m"]), 2)
            roads = [e for e in scene["entities"] if e["type"] == "road"]
            self.assertGreaterEqual(len(roads), 3)
            counts = {tuple(p): sum(p in e["path_m"] for e in roads)
                      for e in roads for p in (e["path_m"][0], e["path_m"][-1])}
            self.assertGreaterEqual(max(counts.values()), 3)
            self.assertIsNone(diagnostics["error"])

    def test_hybrid_mask_is_separate_and_false_river_is_discarded(self):
        with tempfile.TemporaryDirectory() as folder, mock.patch.object(pipeline, "SESSIONS", Path(folder)):
            sess = pipeline.Session()
            drawing = sess.path("drawing.png")
            cv2.imwrite(str(drawing), painted(river=False))
            source = drawing.read_bytes()

            def fake_model(image, out, mask):
                self.assertEqual(image.read_bytes(), source)
                self.assertEqual(mask.name, "route_mask.png")
                out.mkdir()
                cv2.imwrite(str(out / "final_river_1.png"), cv2.imread(str(mask), cv2.IMREAD_GRAYSCALE))

            with mock.patch.object(pipeline, "_run_hybrid", side_effect=fake_model):
                scene = pipeline.interpret(sess, drawing, [50.0, 30.0], "hybrid")
            route = json.loads(sess.path("route.json").read_text(encoding="utf-8"))
            diagnostics = json.loads(sess.path("scene_diagnostics.json").read_text(encoding="utf-8"))
            self.assertEqual(route["status"], "extracted")
            self.assertIn("red gameplay route", diagnostics["warnings"][0])
            self.assertNotIn("river", [entity["type"] for entity in scene["entities"]])
            self.assertEqual(scene["route_m"], route["route_m"])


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

    def test_play_world_notes_a_start_on_water(self):
        """R-16: play_world logs that Unreal spawns at the bank when the route starts in the river (no game window is opened)."""
        scene = pipeline._scene(self.sess)
        river = next(e for e in scene["entities"] if e["type"] == "river")
        scene["route_m"][0] = [river["center_m"][0], 3.0]  # in the channel, away from the bridge
        pipeline._save_scene(self.sess, scene)
        pipeline.create_world(self.sess)
        # the play fixture goes to the temp folder: an open Unreal Editor may hold new files in Content/Scenes
        with mock.patch.object(pipeline.subprocess, "Popen", return_value=mock.Mock(pid=4321)) as popen, \
                mock.patch.object(pipeline, "SCENES", Path(self.tmp.name)):
            self.assertEqual(pipeline.play_world(self.sess), 4321)
        self.assertTrue((Path(self.tmp.name) / f"studio_{self.sess.id}_play.json").exists())
        self.assertEqual(popen.call_args.args[0], pipeline.play_command(f"studio_{self.sess.id}_play"))
        entry = self.sess.read_log()[-1]
        self.assertEqual(entry["kind"], "play")
        self.assertIn("oyuncu kıyıda başlar", entry["text"])
        self.assertIn("water", entry["data"]["start_problem"])

    def test_race_world_needs_a_playtest_and_passes_the_ghost(self):
        """R-33: race_world refuses without a playtest of the current revision; with one it writes ppo_jump run 0 as the
        ghost and launches the play window with -SketchGhosts=<abs> and -SketchRace (fake job result, no game window)."""
        pipeline.create_world(self.sess)
        with self.assertRaises(pipeline.ToolError):
            pipeline.race_world(self.sess)
        rev = pipeline.STORE.effective(pipeline.world_name(self.sess))["scene_revision"]
        trace = [dict(simulation_time_s=0.9 + 0.1333 * i, position=[2.0 + i, 5.0, 0.9], velocity=[3.0, 0, 0], grounded=True) for i in range(3)]
        result = dict(metadata=dict(seed=0), summary=[], results=[
            dict(controller="reactive_jump", run=0, result="success", trace=trace),
            dict(controller="ppo_jump", run=0, result="success", trace=trace)])
        pipeline.record_timeline(self.sess, rev, "f" * 32, result)
        with mock.patch.object(pipeline.JOBS, "status", return_value=dict(phase="completed", result=result)) as status, \
                mock.patch.object(pipeline.subprocess, "Popen", return_value=mock.Mock(pid=99)) as popen, \
                mock.patch.object(pipeline, "SCENES", Path(self.tmp.name)):
            self.assertEqual(pipeline.race_world(self.sess), 99)
        status.assert_called_once_with("f" * 32, include_trace=True)
        cmd = popen.call_args.args[0]
        ghost = self.sess.path("race_ghost.json").resolve()
        self.assertIn(f"-SketchGhosts={ghost}", cmd)
        self.assertIn("-SketchRace", cmd)
        self.assertEqual(cmd[:-2], pipeline.play_command(f"studio_{self.sess.id}_play"))
        doc = json.loads(ghost.read_text(encoding="utf-8"))
        self.assertEqual(len(doc["ghosts"]), 1)
        self.assertIn("job " + "f" * 32, doc["ghosts"][0]["label"])
        self.assertEqual(doc["ghosts"][0]["samples"][0], [0.0, 2.0, 5.0, 0.9, 3.0, 0, 0, 1])
        self.assertEqual(self.sess.read_log()[-1]["kind"], "race")

    def test_plan_revision_flags_a_shape_change(self):
        """R-12/R-13: a straight river redrawn curved is listed in revision_plan.json 'reshaped' (the Studio gates the apply on it)
        and the revision interpretation carries the reason."""
        pipeline.create_world(self.sess)
        path = Path(self.tmp.name) / "curved.png"
        cv2.imwrite(str(path), painted(river_curve=True))
        pipeline.plan_revision(self.sess, path, [50.0, 30.0], "cv")
        reshaped = pipeline.revision_plan(self.sess)["reshaped"]
        self.assertEqual([(m["old_id"], m["shape_change"]) for m in reshaped], [("river_1", "straight → curved")])
        new = pipeline._scene(pipeline.Session(f"{self.sess.id}_rev"))
        river = next(e for e in new["entities"] if e["id"] == reshaped[0]["new_extraction_id"])
        self.assertTrue(river["needs_confirmation"])
        self.assertIn("shape changed since the previous revision: straight → curved", river["confirmation_reason"])

    def test_choice_survives_revision(self):
        groups = {g["type"]: g for g in pipeline.variant_groups(self.scene)}
        self.assertEqual(groups["terrain"]["options"], ["lawn", "meadow_flowers", "dry_grass", "autumn", "haunted"])  # R-32 haunted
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


class ExtendBridgeTest(unittest.TestCase):
    """R-20: a bridge short of a bank is flagged; 'extend to reach both banks' is a size_m user choice (drawn length kept in
    the base revision) that survives a revision with the same drawing. Synthetic painted map (river 260 px, deck 240 px)."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.saved = pipeline.STORE, pipeline.SESSIONS
        pipeline.STORE = WorldStore(os.path.join(self.tmp.name, "worlds"))
        pipeline.SESSIONS = Path(self.tmp.name) / "sessions"
        self.sess = pipeline.Session()
        self.drawing = Path(self.tmp.name) / "short.png"
        cv2.imwrite(str(self.drawing), painted(river_half=130))
        cv2.imwrite(str(self.sess.path("drawing.png")), painted(river_half=130))
        self.scene = pipeline.interpret(self.sess, self.sess.path("drawing.png"), [50.0, 30.0], "cv")

    def tearDown(self):
        pipeline.STORE, pipeline.SESSIONS = self.saved
        (pipeline.SCENES / f"studio_{self.sess.id}.json").unlink(missing_ok=True)
        self.tmp.cleanup()

    def test_preview_repairs_crossing_only_after_approval(self):
        world = pipeline.world_name(self.sess)
        pipeline.create_world(self.sess)
        original = pipeline.STORE.effective(world)
        options = pipeline.preview_crossing_repairs(self.sess)
        self.assertIn("align", {c["kind"] for c in options})
        self.assertEqual(pipeline.STORE.effective(world), original)
        applied = pipeline.apply_crossing_repair(self.sess, "align")
        self.assertTrue(applied["applied"])
        self.assertTrue(all(c["supported"] for c in applied["crossing_checks_after"]))
        with self.assertRaisesRegex(ValueError, "fresh route repair preview"):
            pipeline.apply_crossing_repair(self.sess, "align")

    def test_extend_is_a_user_choice_kept_across_revision(self):
        (c,) = [x for x in pipeline.confirmations(self.scene) if x["id"] == "bridge_1"]
        self.assertIn("bridge_end_short_of_bank", c["reason"])
        drawn = next(e for e in self.scene["entities"] if e["id"] == "bridge_1")["size_m"]
        (check,) = pipeline.bridge_checks(self.scene["entities"])
        self.assertEqual(c["proposal_m"], check["proposed_length_m"])
        self.assertEqual(pipeline.extend_bridge(self.sess, "bridge_1"), check["proposed_length_m"])
        b = next(e for e in pipeline._scene(self.sess)["entities"] if e["id"] == "bridge_1")
        self.assertEqual((b["size_m"][0], b["provenance"]["drawn_size_m"], b["needs_confirmation"]),
                         (check["proposed_length_m"], drawn, False))
        self.assertEqual(self.sess.read_log()[-1]["kind"], "choice")
        pipeline.create_world(self.sess)
        world = pipeline.world_name(self.sess)
        base = next(e for e in pipeline.STORE.base(world)["entities"] if e["id"] == "bridge_1")
        eff = next(e for e in pipeline.STORE.effective(world)["entities"] if e["id"] == "bridge_1")
        self.assertEqual((base["size_m"], eff["size_m"][0]), (drawn, check["proposed_length_m"]))
        w = pipeline.STORE.inspect(world)
        self.assertEqual(w["user_override_sources"], {"bridge_1": {"size_m": "user_choice"}})
        prov = w["user_override_provenance"]["bridge_1"]["size_m"]
        self.assertEqual((prov["reason"], prov["drawn_size_m"], prov["proposed_length_m"]),
                         ("bridge_end_short_of_bank", drawn, check["proposed_length_m"]))
        self.assertFalse(w["bridge_checks"][0]["end_short_of_bank"])
        ops, _ = pipeline.plan_revision(self.sess, self.drawing, [50.0, 30.0], "cv")  # same drawing again
        self.assertFalse([o for o in ops if o.get("id") == "bridge_1"], ops)
        self.assertEqual(pipeline.revision_plan(self.sess)["preserved"], {"bridge_1": {"size_m": "user_choice"}})
        r = pipeline.apply_revision(self.sess)
        self.assertTrue(r["applied"] if ops else r["no_change"], r)
        eff = next(e for e in pipeline.STORE.effective(world)["entities"] if e["id"] == "bridge_1")
        self.assertEqual(eff["size_m"][0], check["proposed_length_m"])

    def test_redrawn_bridge_length_conflicts_with_extension(self):
        """A later drawing with a longer bridge (> 0.35 m) does not silently replace the size_m user choice."""
        p = pipeline.extend_bridge(self.sess, "bridge_1")
        pipeline.create_world(self.sess)
        world = pipeline.world_name(self.sess)
        drawn = next(e for e in pipeline.STORE.base(world)["entities"] if e["id"] == "bridge_1")["size_m"]
        img = painted(river_half=130)  # same map, deck redrawn 280 px long instead of 240 px
        cv2.fillPoly(img, [cv2.boxPoints(((500, 420), (280, 50), 0.0)).astype(np.int32)], TAN)
        cv2.polylines(img, [np.array([[640, 420], [760, 420], [850, 300], [850, 215]])], False, BROWN, 22)
        cv2.polylines(img, [np.array([[40, 650], [300, 430], [700, 430], [960, 650]])], False, RED, 6)
        longer = Path(self.tmp.name) / "longer.png"
        cv2.imwrite(str(longer), img)
        ops, _ = pipeline.plan_revision(self.sess, longer, [50.0, 30.0], "cv")
        (op,) = [o for o in ops if o.get("id") == "bridge_1"]
        self.assertGreater(op["set"]["size_m"][0] - drawn[0], 0.35, op)
        conflicts = pipeline.revision_plan(self.sess)["conflicts"]
        self.assertIn(("bridge_1", "size_m"), [(c["entity"], c["property"]) for c in conflicts], conflicts)
        r = pipeline.apply_revision(self.sess)
        self.assertFalse(r["applied"], r)
        eff = next(e for e in pipeline.STORE.effective(world)["entities"] if e["id"] == "bridge_1")
        self.assertEqual(eff["size_m"][0], p)

    def test_extend_after_build_records_override(self):
        pipeline.create_world(self.sess)
        world = pipeline.world_name(self.sess)
        p = pipeline.extend_bridge(self.sess, "bridge_1", built=True)
        self.assertEqual(pipeline.STORE.override_sources(world), {"bridge_1": {"size_m": "user_choice"}})
        self.assertEqual(pipeline.STORE.overrides(world)["bridge_1"]["size_m"][0], p)
        self.assertEqual(pipeline.STORE.override_provenance(world)["bridge_1"]["size_m"]["revision"], 1)
        ops, c = pipeline.suggest_bridge_fix(self.sess)
        self.assertEqual(ops[0]["set"]["size_m"][0], c["proposed_length_m"])
        self.assertEqual(c["proposed_length_m"], round(c["min_length_to_reach_both_banks_m"] + 2 * 1.0, 3))


class VerdictTest(unittest.TestCase):
    """R-29: plain-language playtest verdict (monster bubble, crossing meter) and the to-scale bridge sketch."""
    META = dict(seed=0, jitter_radius_m=0.5)

    @staticmethod
    def entry(controller, successes, falls, fell_into=None, runs=10):
        pts = [dict(last_support_m=[13.6, 20.0], fell_into=fell_into)] if falls else []
        return dict(controller=controller, runs=runs, successes=successes, falls=falls, fall_points=pts)

    def test_walking_fall_into_river(self):
        result = dict(summary=[self.entry("ppo", 0, 10, "river_1"), self.entry("reactive", 0, 10, "river_1")], metadata=self.META)
        ents = [dict(id="river_1", type="river")]
        v = pipeline.playtest_verdict(result, ents, "en")
        self.assertEqual(v["lead"], "The tester fell into the river.")
        self.assertEqual(v["sentence"], "0 of 10 runs crossed.")
        self.assertEqual((v["k"], v["n"], v["seed"], v["jitter_m"]), (0, 10, 0, 0.5))
        self.assertTrue(v["learned_fail"]); self.assertFalse(v["all_success"])
        self.assertEqual([l["label"] for l in v["lines"]],
                         ["walking, learned tester (PPO)", "walking, hand-written reference, not RL"])
        self.assertEqual([l["kn"] for l in v["lines"]], ["0/10", "0/10"])
        self.assertEqual(v["lines"][0]["cls"], "fall")
        tr = pipeline.playtest_verdict(result, ents, "tr")
        self.assertEqual(tr["lead"], "Karakter suya düştü.")
        self.assertEqual(tr["lines"][1]["label"], "yürüyerek, elle yazılmış referans, RL değil")

    def test_all_crossed_with_jumps(self):
        result = dict(summary=[self.entry("ppo_jump", 10, 0), self.entry("reactive_jump", 10, 0)], metadata=self.META)
        v = pipeline.playtest_verdict(result, [], "en")
        self.assertEqual(v["lead"], "It's alive!")
        self.assertEqual(v["sentence"], "10 of 10 runs crossed, for both testers.")
        self.assertTrue(v["all_success"]); self.assertFalse(v["learned_fail"])
        self.assertTrue(all(l["label"].startswith("with jumps") for l in v["lines"]))
        self.assertEqual(pipeline.playtest_verdict(result, [], "tr")["lead"], "Yaşıyor!")

    def test_learned_crossed_reference_not(self):
        result = dict(summary=[self.entry("ppo", 10, 0), self.entry("reactive", 6, 4, "river_1")], metadata=self.META)
        v = pipeline.playtest_verdict(result, [], "en")
        self.assertEqual(v["lead"], "The learned tester crossed.")
        self.assertIn("crossed 6 of 10", v["sentence"])

    def test_level_copy_label(self):
        result = dict(summary=[self.entry("ppo_jump", 9, 1), self.entry("ppo_level", 9, 1)], metadata=self.META)
        v = pipeline.playtest_verdict(result, [], "en")
        self.assertIn("not generalization", v["lines"][1]["label"])
        self.assertEqual(v["lead"], "The tester fell.")

    def test_bridge_sketch(self):
        r2 = pipeline.bridge_sketch(dict(bridge_length_m=13.541, river_width_m=18.72, west_end_over_land_m=-2.199,
                                         east_end_over_land_m=-2.979, reaches_both_banks=False))
        self.assertGreater(r2["deck_left"], r2["river_left"])
        self.assertLess(r2["deck_left"] + r2["deck_width"], r2["river_left"] + r2["river_width"])
        self.assertFalse(r2["ok"]); self.assertEqual((r2["bridge_m"], r2["river_m"]), (13.5, 18.7))
        r3 = pipeline.bridge_sketch(dict(bridge_length_m=24.5, river_width_m=18.72, west_end_over_land_m=3.28,
                                         east_end_over_land_m=2.5, reaches_both_banks=True))
        self.assertLess(r3["deck_left"], r3["river_left"])
        self.assertGreater(r3["deck_left"] + r3["deck_width"], r3["river_left"] + r3["river_width"])
        self.assertTrue(r3["ok"])
        self.assertIsNone(pipeline.bridge_sketch(None))


if __name__ == "__main__":
    unittest.main()
