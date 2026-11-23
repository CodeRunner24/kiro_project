"""Fast tests (no Unreal). Requirement ids refer to .kiro/specs/kiro-world-tools/requirements.md."""
import asyncio
import json
import math
import os
import sys
import tempfile
import unittest

import numpy as np
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

from world_store import WorldStore, ToolError, fixture_path, bridge_checks
from playtest import Playtests, validate_route
import playtest_worker as worker
import playtest_summary as summary

HERE = os.path.dirname(os.path.abspath(__file__))
RIVER = dict(op="update", id="river_1", set=dict(size_m=[22.0, 75.0, 0.2]))
BRIDGE = dict(op="update", id="bridge_1", set=dict(size_m=[28.0, 4.0, 0.4]))


class StoreTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.store = WorldStore(self.tmp.name)
        self.store.create("demo", "baseline")

    def tearDown(self):
        self.tmp.cleanup()

    def test_fixture_names_are_confined(self):  # Req 5.1
        for bad in ["../baseline", "..\\baseline", "C:/x", "/etc/passwd", "a/b", "", None, "x" * 80]:
            with self.assertRaises(ToolError, msg=repr(bad)):
                fixture_path(bad)
        with self.assertRaises(ToolError):
            self.store.create("../evil", "baseline")

    def test_inspect_reports_bridge_precheck(self):  # Req 1.1
        w = self.store.inspect("demo")
        self.assertEqual(w["revision"], 1)
        self.assertEqual(len(w["entities"]), 4)
        self.assertTrue(w["bridge_checks"][0]["reaches_both_banks"])

    def test_revision_mismatch_stops(self):  # Req 2.2
        with self.assertRaises(ToolError):
            self.store.patch("demo", 7, [RIVER], "apply")

    def test_preview_does_not_write_and_apply_does(self):  # Req 2.1, 2.4
        p = self.store.patch("demo", 1, [RIVER], "preview")
        self.assertFalse(p["applied"])
        self.assertEqual(self.store.revision("demo"), 1)
        self.assertFalse(p["bridge_checks_after"][0]["reaches_both_banks"])
        a = self.store.patch("demo", 1, [RIVER], "apply")
        self.assertTrue(a["applied"])
        self.assertEqual([u["id"] for u in a["updated"]], ["river_1"])
        self.assertEqual(sorted(a["unchanged"]), ["bridge_1", "house_1", "terrain_1"])
        self.assertEqual(self.store.revision("demo"), 2)

    def test_same_patch_twice_is_idempotent(self):  # Req 2.5
        self.store.patch("demo", 1, [RIVER], "apply")
        again = self.store.patch("demo", 2, [RIVER], "apply")
        self.assertTrue(again["no_change"])
        self.assertFalse(again["applied"])
        self.assertEqual(len(self.store.inspect("demo")["entities"]), 4)

    def test_contract_violation_applies_nothing(self):  # Req 2.3
        bad = [dict(op="update", id="house_1", set=dict(center_m=[99.0, 15.0, 0.0]))]
        r = self.store.patch("demo", 1, bad, "apply")
        self.assertFalse(r["applied"])
        self.assertIn("outside", r["contract_error"])
        self.assertEqual(self.store.revision("demo"), 1)
        path = [dict(op="add", entity=dict(id="x", type="house", center_m=[10, 10, 0], size_m=[2, 2, 2],
                                           material_type="stone", asset_path="/Game/Evil"))]
        self.assertIn("Asset paths", self.store.patch("demo", 1, path, "apply")["contract_error"])

    def test_world_op_sets_time_of_day(self):  # R-32
        night = [dict(op="world", set=dict(time_of_day="night"))]
        p = self.store.patch("demo", 1, night, "apply")
        self.assertTrue(p["applied"])
        self.assertEqual(p["world_changes"], {"time_of_day": dict(before="day", after="night")})
        self.assertEqual(self.store.inspect("demo")["time_of_day"], "night")
        self.assertEqual(self.store.effective("demo")["time_of_day"], "night")
        self.assertTrue(self.store.patch("demo", 2, night, "apply")["no_change"])
        bad = self.store.patch("demo", 2, [dict(op="world", set=dict(time_of_day="dusk"))], "apply")
        self.assertFalse(bad["applied"])
        self.assertEqual(bad["contract_error"], "time_of_day must be day or night")
        with self.assertRaises(ToolError):
            self.store.patch("demo", 2, [dict(op="world", set=dict(world_size_m=[10, 10]))], "apply")

    def test_manual_edit_survives_unrelated_patch(self):  # Req 2.4 (R-04)
        self.store.record_manual_edit("demo", "house_1", "material_type", "stone")
        self.store.patch("demo", 1, [RIVER], "apply")
        self.store.patch("demo", 2, [BRIDGE], "apply")
        house = next(e for e in self.store.effective("demo")["entities"] if e["id"] == "house_1")
        self.assertEqual(house["material_type"], "stone")

    def test_conflict_with_manual_edit_is_explicit(self):  # R-04.3
        self.store.record_manual_edit("demo", "house_1", "material_type", "stone")
        op = [dict(op="update", id="house_1", set=dict(material_type="wood"))]
        r = self.store.patch("demo", 1, op, "apply")
        self.assertFalse(r["applied"])
        self.assertEqual(r["conflicts"][0]["user_value"], "stone")
        self.store.patch("demo", 1, op, "apply", on_conflict="keep_user")
        self.assertEqual(next(e for e in self.store.effective("demo")["entities"] if e["id"] == "house_1")["material_type"], "stone")
        self.store.patch("demo", 2, [dict(op="update", id="house_1", set=dict(material_type="mud"))], "apply", on_conflict="take_patch")
        self.assertEqual(next(e for e in self.store.effective("demo")["entities"] if e["id"] == "house_1")["material_type"], "mud")
        self.assertEqual(self.store.overrides("demo"), {})

    def test_user_choice_variant_survives_drawing_revision(self):  # R-19c: a chosen look is a user override
        r = self.store.record_manual_edit("demo", "house_1", "variant", "stone", source="user_choice")
        self.assertEqual(r["source"], "user_choice")
        moved = [dict(op="update", id="house_1", set=dict(center_m=[40.0, 20.0, 0.0])), RIVER]  # a revision diff never sets variant
        a = self.store.patch("demo", 1, moved, "apply")
        self.assertTrue(a["applied"], a.get("reason"))
        self.assertEqual(a["preserved_user_overrides"], {"house_1": {"variant": "stone"}})
        house = next(e for e in self.store.effective("demo")["entities"] if e["id"] == "house_1")
        self.assertEqual((house["variant"], house["center_m"]), ("stone", [40.0, 20.0, 0.0]))
        self.assertEqual(self.store.inspect("demo")["user_override_sources"], {"house_1": {"variant": "user_choice"}})
        other = [dict(op="update", id="house_1", set=dict(variant="wood"))]
        c = self.store.patch("demo", 2, other, "apply")  # never silently overwritten: same conflict rule as R-04
        self.assertFalse(c["applied"])
        self.assertEqual(c["conflicts"][0], dict(entity="house_1", property="variant", user_value="stone", patch_value="wood"))
        with self.assertRaises(ToolError):
            self.store.record_manual_edit("demo", "house_1", "variant", "glass", source="user_choice")  # contract enum
        with self.assertRaises(ToolError):
            self.store.record_manual_edit("demo", "house_1", "variant", "wood", source="model")

    def test_revert_creates_new_revision(self):  # R-04.4
        self.store.patch("demo", 1, [RIVER], "apply")
        w = self.store.revert("demo", 1, 2)
        self.assertEqual(w["revision"], 3)
        self.assertEqual(next(e for e in w["entities"] if e["id"] == "river_1")["size_m"][0], 12.0)
        self.assertEqual(len(self.store.history("demo")), 3)

    def test_fixed_bridge_reaches_both_banks(self):
        self.store.patch("demo", 1, [RIVER], "apply")
        r = self.store.patch("demo", 2, [BRIDGE], "preview")
        self.assertTrue(r["bridge_checks_after"][0]["reaches_both_banks"])

    def test_geometry_update_fields_are_accepted(self):  # R-03, R-11: ops that revision.diff emits
        self.store.create("combined", "drawing_combined")
        path = [[31.0, 16.0], [38.0, 15.0], [44.0, 9.0]]
        r = self.store.patch("combined", 1, [dict(op="update", id="road_1", set=dict(path_m=path))], "apply")
        self.assertTrue(r["applied"], r.get("reason"))
        self.assertEqual(r["updated"][0]["changes"]["path_m"]["after"], path)
        road = next(e for e in self.store.effective("combined")["entities"] if e["id"] == "road_1")
        self.assertEqual(road["path_m"], path)

    def test_geometry_update_outside_world_is_rejected(self):  # R-03, R-11
        self.store.create("combined", "drawing_combined")
        r = self.store.patch("combined", 1, [dict(op="update", id="road_1", set=dict(path_m=[[31.0, 16.0], [60.0, 15.0]]))], "apply")
        self.assertFalse(r["applied"])
        self.assertIn("inside the world", r["contract_error"])
        self.assertEqual(self.store.revision("combined"), 1)

    def _curve(self):
        river = next(e for e in self.store.effective("demo")["entities"] if e["id"] == "river_1")
        (cx, h) = river["center_m"][0], river["size_m"][1]
        return [[cx, 0.0], [cx + 2.0, h / 2], [cx, h]]

    def test_straight_to_curved_river_raises_schema_and_back(self):  # R-12: ops shaped like revision.diff output
        old_version = self.store.base("demo")["schema_version"]
        self.assertLess(old_version, 3)
        curve = [dict(op="update", id="river_1", set=dict(path_m=self._curve(), width_m=8.0))]
        r = self.store.patch("demo", 1, curve, "apply")
        self.assertTrue(r["applied"], r.get("reason"))
        self.assertEqual(r["schema_version"], dict(before=old_version, after=3))
        river = next(e for e in self.store.effective("demo")["entities"] if e["id"] == "river_1")
        self.assertEqual((river["path_m"], river["width_m"]), (self._curve(), 8.0))
        back = self.store.patch("demo", 2, [dict(op="update", id="river_1", set={}, unset=["path_m", "width_m"])], "apply")
        self.assertTrue(back["applied"], back.get("reason"))
        river = next(e for e in self.store.effective("demo")["entities"] if e["id"] == "river_1")
        self.assertNotIn("path_m", river)
        self.assertEqual(back["updated"][0]["changes"]["path_m"]["after"], None)

    def test_outline_add_to_old_schema_world_is_accepted(self):  # R-13: was a whole-patch contract error
        lake = dict(id="lake_9", type="lake", center_m=[20.0, 60.0, 0.0], size_m=[8.0, 6.0, 0.2], material_type="water",
                    outline_m=[[16.0, 57.0], [24.0, 57.0], [20.0, 63.0]])
        r = self.store.patch("demo", 1, [dict(op="add", entity=lake)], "apply")
        self.assertTrue(r["applied"], r.get("reason"))
        self.assertEqual(r["schema_version"]["after"], 3)

    def test_unset_is_limited_to_shape_fields(self):  # R-12/R-13
        for bad in (dict(op="update", id="house_1", set={}, unset=["center_m"]),
                    dict(op="update", id="river_1", set=dict(width_m=4.0), unset=["width_m"]),
                    dict(op="update", id="river_1", set={})):
            with self.assertRaises(ToolError, msg=repr(bad)):
                self.store.patch("demo", 1, [bad], "preview")


class PlaytestTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.store = WorldStore(os.path.join(self.tmp.name, "w"))
        self.store.create("demo", "baseline")
        self.scene = self.store.effective("demo")

    def tearDown(self):
        self.tmp.cleanup()

    def test_route_validation(self):  # Req 3.1
        r = validate_route([[22.2, 31.1], [38, 37.5], [61.9, 37.5], [71.9, 43.85]], self.scene)
        self.assertLessEqual(max(map(len, [r["waypoints_m"]])), 180)
        # water start, edge start, single point, outside world, inside the house
        for bad in [[[50, 20], [70, 20]], [[0.2, 10], [20, 10]], [[22, 31]], [[22, 31], [222, 31]], [[80, 15], [90, 15]]]:
            with self.assertRaises(ToolError, msg=repr(bad)):
                validate_route(bad, self.scene)
        validate_route([[50, 37.5], [70, 37.5]], self.scene)  # starting on the bridge deck is allowed

    def test_job_record_without_engine(self):  # Req 3.1, 3.3
        jobs = Playtests(os.path.join(self.tmp.name, "runs"))
        job = jobs.start("demo", 1, self.scene, [[22.2, 31.1], [38, 37.5], [61.9, 37.5], [71.9, 43.85]], "both", launch=False)
        with open(os.path.join(jobs.path(job), "request.json"), encoding="utf-8") as f:
            req = json.load(f)
        self.assertEqual(req["scene_sha256"], __import__("world_store").scene_sha256(self.scene))
        self.assertEqual(jobs.status(job)["phase"], "queued")
        with self.assertRaises(ToolError):
            jobs.path("../x")

    def test_bridge_crossing_requires_opposite_bank(self):  # R-06
        s = lambda x, f, g=True: dict(position=[x, 37.5, 0.9], grounded=g, floor_source_id=f)
        crossed = [s(30, "terrain_1"), s(45, "bridge_1"), s(55, "bridge_1"), s(70, "terrain_1")]
        back = [s(30, "terrain_1"), s(45, "bridge_1"), s(35, "terrain_1")]
        fell = [s(30, "terrain_1"), s(45, "bridge_1"), s(58, "", False)]
        self.assertTrue(worker.bridge_crossings(crossed, self.scene)[0]["crossed"])
        self.assertFalse(worker.bridge_crossings(back, self.scene)[0]["crossed"])
        self.assertFalse(worker.bridge_crossings(fell, self.scene)[0]["crossed"])
        self.assertEqual(worker.floor_sequence(crossed), ["terrain_1", "bridge_1", "terrain_1"])

    def test_gap_bridge_deck_is_not_land(self):  # R-17, R-06: a jump into the gap is no crossing
        with open(fixture_path("gap_bridge"), encoding="utf-8") as f:
            gap = json.load(f)
        s = lambda x, f, g=True: dict(position=[x, 20.0, 0.9], grounded=g, floor_source_id=f)
        jumped = [s(20, "terrain_1"), s(27, "bridge_1"), s(32, "bridge_2"), s(40, "terrain_1")]
        fell = [s(20, "terrain_1"), s(27, "bridge_1"), s(29.8, "", False), s(30, "", False)]
        self.assertEqual([c["crossed"] for c in worker.bridge_crossings(jumped, gap)], [True, True])
        self.assertEqual([c["crossed"] for c in worker.bridge_crossings(fell, gap)], [False, False])

    def test_jump_controllers_accepted(self):  # R-17
        jobs = Playtests(os.path.join(self.tmp.name, "runs"))
        route = [[22.2, 31.1], [38, 37.5], [61.9, 37.5], [71.9, 43.85]]
        for c in ("ppo_jump", "reactive_jump", "both_jump", "both"):
            job = jobs.start("demo", 1, self.scene, route, c, launch=False)
            with open(os.path.join(jobs.path(job), "request.json"), encoding="utf-8") as f:
                self.assertEqual(json.load(f)["controller"], c)
        with self.assertRaises(ToolError):
            jobs.start("demo", 1, self.scene, route, "jump", launch=False)

    def test_missing_jump_policy_raises(self):  # R-17
        import playtest
        jobs = Playtests(os.path.join(self.tmp.name, "runs"))
        old = playtest.POLICY_JUMP
        playtest.POLICY_JUMP = os.path.join(self.tmp.name, "missing.zip")
        try:
            for c in ("ppo_jump", "both_jump"):
                with self.assertRaises(ToolError):
                    jobs.start("demo", 1, self.scene, [[22.2, 31.1], [38, 37.5]], c, launch=False)
            jobs.start("demo", 1, self.scene, [[22.2, 31.1], [38, 37.5]], "reactive_jump", launch=False)  # no model needed
        finally:
            playtest.POLICY_JUMP = old

    def test_controller_expansion(self):  # R-17: 'both' keeps its meaning
        self.assertEqual(worker.expand_controllers("both"), ["ppo", "reactive"])
        self.assertEqual(worker.expand_controllers("both_jump"), ["ppo_jump", "reactive_jump"])
        self.assertEqual(worker.expand_controllers("reactive_jump"), ["reactive_jump"])
        self.assertEqual(set(worker.KINDS), {"ppo", "reactive", "ppo_jump", "reactive_jump", "ppo_jump_level"})
        self.assertEqual(worker.expand_controllers("both_level"), ["ppo_jump", "ppo_jump_level"])
        self.assertIn("not generalization", worker.KINDS["ppo_jump_level"])
        self.assertIn("not RL", worker.KINDS["reactive_jump"])

    def test_runs_one_is_the_old_playtest(self):  # R-17 report v2: backward compatibility
        jobs = Playtests(os.path.join(self.tmp.name, "runs"))
        route = [[22.2, 31.1], [38, 37.5], [61.9, 37.5], [71.9, 43.85]]
        job = jobs.start("demo", 1, self.scene, route, "both", launch=False)
        with open(os.path.join(jobs.path(job), "request.json"), encoding="utf-8") as f:
            req = json.load(f)
        self.assertEqual((req["runs"], req["seed"]), (1, 0))
        self.assertEqual(req["run_plan"], [dict(run=0, seed=0, jitter_m=[0.0, 0.0], start_m=req["points_m"][0], draws=0)])
        for bad in (0, 21, 2.0, True, "3"):
            with self.assertRaises(ToolError, msg=repr(bad)):
                jobs.start("demo", 1, self.scene, route, "both", launch=False, runs=bad)
        with self.assertRaises(ToolError):
            jobs.start("demo", 1, self.scene, route, "both", launch=False, seed=-1)

    def test_start_jitter_is_seeded_and_bounded(self):  # R-17 report v2
        start = [22.2, 31.1]
        a, b = summary.plan_runs(start, 10, 7), summary.plan_runs(start, 10, 7)
        self.assertEqual(a, b)
        self.assertNotEqual(a, summary.plan_runs(start, 10, 8))
        self.assertEqual(a[0]["start_m"], start)
        self.assertEqual(len({tuple(p["start_m"]) for p in a}), 10)
        for p in a:
            self.assertLessEqual(math.dist(p["start_m"], start), summary.JITTER_RADIUS_M + 1e-3)
            self.assertEqual(p["seed"], 7)
        self.assertEqual(summary.plan_runs(start, 5, 7)[:5], a[:5])  # a prefix: more runs never change earlier starts
        # invalid starts (e.g. water) are redrawn from the same generator
        west = summary.plan_runs(start, 10, 7, problem=lambda p: "water" if p[0] > start[0] else None)
        self.assertTrue(all(p["start_m"][0] <= start[0] for p in west))
        with self.assertRaises(ValueError):
            summary.plan_runs(start, 3, 7, problem=lambda p: "never")

    def test_aggregate_math_and_fall_points(self):  # R-17 report v2
        s = lambda x, f, g=True: dict(position=[x, 37.5, 0.9 if g else -0.8], grounded=g, floor_source_id=f)
        fell = [s(30, "terrain_1"), s(44, "bridge_1"), s(45.5, "", False), s(46, "", False)]
        self.assertEqual(summary.fall_point(fell, self.scene),
                         dict(last_support_m=[44, 37.5], last_floor="bridge_1", final_m=[46, 37.5], fell_into="river_1"))
        row = lambda c, i, res, t, j=0: dict(controller=c, controller_kind=c + " kind", run=i, result=res, simulation_s=t, jumps=j,
                                            bridge_crossings=[dict(crossed=res == "success")],
                                            fall_point=summary.fall_point(fell, self.scene) if res == "fall" else None)
        rows = [row("ppo", 0, "success", 10.0), row("ppo", 1, "fall", 4.0), row("ppo", 2, "success", 12.0, 2),
                row("ppo", 3, "timeout", 40.0), row("reactive", 0, "fall", 3.0)]
        ppo, rx = summary.aggregate(rows, 5)
        self.assertEqual((ppo["runs"], ppo["successes"], ppo["falls"], ppo["timeouts"]), (4, 2, 1, 1))
        self.assertEqual(ppo["label"], "2/4 runs, seed 5")
        self.assertEqual(ppo["success_rate"], 0.5)
        self.assertEqual(ppo["success_sim_s"], dict(median=11.0, min=10.0, max=12.0))
        self.assertEqual((ppo["jumps"], ppo["bridge_crossed_runs"]), (2, 2))
        self.assertEqual([f["run"] for f in ppo["fall_points"]], [1])
        self.assertEqual(ppo["fall_points"][0]["fell_into"], "river_1")
        self.assertEqual((rx["label"], rx["success_sim_s"]), ("0/1 runs, seed 5", None))

    def test_train_on_level_job_and_level_policy_gate(self):  # R-17 'train on this level'
        jobs = Playtests(os.path.join(self.tmp.name, "runs"))
        route = [[22.2, 31.1], [38, 37.5], [61.9, 37.5], [71.9, 43.85]]
        for bad in (1000, 8000, 200000, True):
            with self.assertRaises(ToolError, msg=repr(bad)):
                jobs.start_training("demo", 1, self.scene, route, steps=bad, launch=False)
        job = jobs.start_training("demo", 1, self.scene, route, steps=8192, launch=False)
        with open(os.path.join(jobs.path(job), "request.json"), encoding="utf-8") as f:
            self.assertEqual(json.load(f)["kind"], "train_level")
        with self.assertRaises(ToolError):  # no level_job
            jobs.start("demo", 1, self.scene, route, "both_level", launch=False)
        with self.assertRaises(ToolError):  # training not finished
            jobs.start("demo", 1, self.scene, route, "both_level", launch=False, level_job=job)
        with self.assertRaises(ToolError):  # level_job with a normal controller
            jobs.start("demo", 1, self.scene, route, "both", launch=False, level_job=job)
        # simulate a finished training job for this exact scene
        folder = jobs.path(job)
        open(os.path.join(folder, "policy_level.zip"), "wb").close()
        meta = dict(kind="train_level", world_revision=1, scene_sha256=__import__("world_store").scene_sha256(self.scene),
                    level_policy_sha256="x")
        with open(os.path.join(folder, "result.json"), "w", encoding="utf-8") as f:
            json.dump(dict(metadata=meta, results=[]), f)
        ok = jobs.start("demo", 1, self.scene, route, "both_level", launch=False, level_job=job, runs=10)
        with open(os.path.join(jobs.path(ok), "request.json"), encoding="utf-8") as f:
            self.assertEqual(json.load(f)["level_job"], job)
        self.assertEqual(jobs.status(job)["phase"], "queued")
        other = dict(self.scene, entities=[dict(e, size_m=[22.0, 75.0, 0.2]) if e["id"] == "river_1" else e for e in self.scene["entities"]])
        with self.assertRaises(ToolError):  # trained on another revision
            jobs.start("demo", 2, other, route, "ppo_jump_level", launch=False, level_job=job)

    def test_reactive_jump_rule(self):  # R-17: copy of bc_jump.reactive_jump
        obs = np.zeros(31, dtype=np.float32); obs[0] = 1.0; obs[6] = 1.0; obs[7:15] = 1.0; obs[15:] = 1.0
        self.assertLess(worker.reactive_jump_action(worker.ReactiveSensor(), obs)[2], 0)  # ground ahead: no jump
        obs[7] = 0.0  # +X ground ray lost
        a = worker.reactive_jump_action(worker.ReactiveSensor(), obs)
        self.assertGreater(a[2], 0)
        self.assertEqual(a.shape, (3,))


class StdioTests(unittest.TestCase):
    def test_tools_listed_over_stdio(self):  # Req 1-3 exposed via MCP
        async def run():
            params = StdioServerParameters(command=sys.executable, args=[os.path.join(HERE, "server.py")])
            async with stdio_client(params) as (read, write):
                async with ClientSession(read, write) as session:
                    init = await asyncio.wait_for(session.initialize(), 30)
                    tools = await session.list_tools()
                    listed = await session.call_tool("list_worlds", {})
                    return init.serverInfo.name, {t.name for t in tools.tools}, listed
        name, tools, listed = asyncio.run(run())
        self.assertEqual(name, "sketch-world")
        self.assertTrue({"inspect_world", "apply_scene_patch", "run_playtest", "get_playtest", "cancel_playtest",
                         "create_world", "record_manual_edit", "revert_world", "list_worlds",
                         "sync_to_editor", "capture_editor_view", "pull_editor_edits"} <= tools)  # R-15
        self.assertFalse(listed.isError)


if __name__ == "__main__":
    unittest.main(verbosity=2)
