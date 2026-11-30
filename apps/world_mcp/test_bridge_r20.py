"""R-20 bridge rule: yaw-aware 2D precheck, bank margin, proposal, size_m user choice (no Unreal)."""
import math
import tempfile
import unittest

from world_store import WorldStore, ToolError, bridge_checks, route_crossing_checks, BANK_MARGIN_M, MIN_ACROSS_COS

RIVER = dict(op="update", id="river_1", set=dict(size_m=[13.0, 75.0, 0.2]))


def bridge(store, world="demo"):
    return next(e for e in store.effective(world)["entities"] if e["id"] == "bridge_1")


class RouteCrossingTests(unittest.TestCase):
    def test_bank_to_bank_deck_can_miss_route(self):
        river = dict(id="river_1", type="river", center_m=[25, 15, 0], size_m=[10, 30, .2])
        deck = dict(id="bridge_1", type="bridge", center_m=[25, 13, 0], size_m=[14, 3, .4])
        route = [[2, 10], [48, 10]]
        (miss,) = route_crossing_checks([river, deck], route)
        self.assertTrue(miss["bridges"][0]["reaches_both_banks"])
        self.assertTrue(miss["bridges"][0]["leaves_deck_side"])
        self.assertEqual(miss["bridges"][0]["unsupported_route_m"], 10)
        self.assertFalse(miss["supported"])
        deck["center_m"][1] = 10
        (covered,) = route_crossing_checks([river, deck], route)
        self.assertTrue(covered["supported"])
        self.assertEqual(covered["bridges"][0]["unsupported_route_m"], 0)

    def test_two_crossings_can_use_separate_bridges(self):
        river = dict(id="river_1", type="river", center_m=[25, 15, 0], size_m=[10, 30, .2],
                     path_m=[[24, 0], [25, 10], [25, 20], [26, 30]], width_m=10)
        decks = [dict(id=f"bridge_{y}", type="bridge", center_m=[25, y, 0], size_m=[14, 3, .4])
                 for y in (10, 20)]
        route = [[2, 10], [48, 10], [48, 20], [2, 20]]
        crossings = route_crossing_checks([river, *decks], route)
        self.assertEqual([c["water_route_m"] for c in crossings], [10, 10])
        self.assertTrue(all(c["supported"] for c in crossings))


class BridgeRuleTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.store = WorldStore(self.tmp.name)
        self.store.create("demo", "baseline")  # river 12 m wide at x 50, bridge 18 m at x 50

    def tearDown(self):
        self.tmp.cleanup()

    def test_yaw_zero_values_unchanged_plus_new_fields(self):
        c = self.store.inspect("demo")["bridge_checks"][0]
        self.assertEqual((c["min_length_to_reach_both_banks_m"], c["west_end_over_land_m"], c["east_end_over_land_m"]),
                         (12.0, 3.0, 3.0))
        self.assertTrue(c["reaches_both_banks"])
        self.assertEqual((c["bank_margin_m"], c["proposed_length_m"], c["end_short_of_bank"]), (1.0, 14.0, False))
        self.assertEqual(BANK_MARGIN_M, 1.0)

    def test_tilted_deck_ends_follow_yaw(self):
        p = self.store.patch("demo", 1, [dict(op="update", id="bridge_1", set=dict(yaw_deg=10.0))], "preview")
        c = p["bridge_checks_after"][0]
        loss = 9.0 * (1 - math.cos(math.radians(10)))
        self.assertAlmostEqual(c["west_end_over_land_m"], 3.0 - loss, places=3)
        self.assertAlmostEqual(c["east_end_over_land_m"], 3.0 - loss, places=3)
        self.assertAlmostEqual(c["min_length_to_reach_both_banks_m"], 12.0 / math.cos(math.radians(10)), places=3)
        self.assertAlmostEqual(c["proposed_length_m"], c["min_length_to_reach_both_banks_m"] + 2.0, places=3)

    def test_tilted_deck_of_proposed_length_is_not_flagged(self):  # margin is along the deck axis, like the proposal
        tilt = [dict(op="update", id="bridge_1", set=dict(yaw_deg=10.0, size_m=[10.0, 4.0, 0.4]))]
        c = self.store.patch("demo", 1, tilt, "preview")["bridge_checks_after"][0]
        self.assertTrue(c["end_short_of_bank"])
        ext = [dict(op="update", id="bridge_1", set=dict(yaw_deg=10.0, size_m=[c["proposed_length_m"], 4.0, 0.4]))]
        e = self.store.patch("demo", 1, ext, "preview")["bridge_checks_after"][0]
        self.assertFalse(e["end_short_of_bank"])
        self.assertAlmostEqual(e["west_end_over_land_m"], math.cos(math.radians(10)), places=2)  # 1.0 m along the deck

    def test_short_deck_on_curved_river_is_flagged(self):  # drawing_v3_a-like: deck 1 m longer than the local channel
        self.store.create("v3", "drawing_v3_a")
        b = bridge(self.store, "v3")
        c0 = self.store.inspect("v3")["bridge_checks"][0]
        self.assertFalse(c0["end_short_of_bank"])
        short = [dict(op="update", id="bridge_1", set=dict(size_m=[7.0, *b["size_m"][1:]]))]
        c = self.store.patch("v3", 1, short, "preview")["bridge_checks_after"][0]
        self.assertTrue(c["end_short_of_bank"])
        self.assertLess(min(c["west_end_over_land_m"], c["east_end_over_land_m"]), BANK_MARGIN_M)
        self.assertEqual(c["proposed_length_m"], round(c["min_length_to_reach_both_banks_m"] + 2.0, 3))
        self.assertEqual(c["min_length_to_reach_both_banks_m"], c0["min_length_to_reach_both_banks_m"])  # same center

    def test_size_m_user_choice_survives_and_conflicts(self):
        prov = dict(reason="bridge_end_short_of_bank", drawn_size_m=[18.0, 4.0, 0.4], proposed_length_m=20.0)
        r = self.store.record_manual_edit("demo", "bridge_1", "size_m", [20, 4, 0.4], source="user_choice", provenance=prov)
        self.assertEqual(r["value"], [20.0, 4.0, 0.4])
        self.store.patch("demo", 1, [RIVER], "apply")  # unrelated patch
        self.assertEqual(bridge(self.store)["size_m"], [20.0, 4.0, 0.4])
        w = self.store.inspect("demo")
        self.assertEqual(w["user_override_sources"], {"bridge_1": {"size_m": "user_choice"}})
        self.assertEqual(w["user_override_provenance"], {"bridge_1": {"size_m": prov}})
        self.assertEqual(w["bridge_checks"][0]["bridge_length_m"], 20.0)
        other = [dict(op="update", id="bridge_1", set=dict(size_m=[16.0, 4.0, 0.4]))]
        c = self.store.patch("demo", 2, other, "apply")
        self.assertFalse(c["applied"])
        self.assertEqual(c["conflicts"][0], dict(entity="bridge_1", property="size_m",
                                                 user_value=[20.0, 4.0, 0.4], patch_value=[16.0, 4.0, 0.4]))
        k = self.store.patch("demo", 2, other, "apply", on_conflict="keep_user")
        self.assertTrue(k["applied"])
        self.assertEqual(bridge(self.store)["size_m"], [20.0, 4.0, 0.4])

    def test_size_m_only_as_bridge_user_choice(self):
        for eid, source in (("bridge_1", "manual_edit"), ("house_1", "user_choice")):
            with self.assertRaises(ToolError) as cm:
                self.store.record_manual_edit("demo", eid, "size_m", [20.0, 4.0, 0.4], source=source)
            self.assertIn("size_m can only be a user_choice on a bridge (R-20)", str(cm.exception))
        with self.assertRaises(ToolError):
            self.store.record_manual_edit("demo", "bridge_1", "size_m", "20", source="user_choice")
        self.assertEqual(self.store.inspect("demo")["user_override_provenance"], {})

    def test_deck_along_the_river_gets_no_proposal(self):  # |cos yaw| < MIN_ACROSS_COS: no 1/cos blow-up near 90 deg
        for yaw in (85.0, 90.0, -89.9):
            with self.subTest(yaw=yaw):
                along = [dict(op="update", id="bridge_1", set=dict(yaw_deg=yaw))]
                c = self.store.patch("demo", 1, along, "preview")["bridge_checks_after"][0]
                self.assertFalse(c["deck_across_river"])
                self.assertIsNone(c["min_length_to_reach_both_banks_m"])
                self.assertIsNone(c["proposed_length_m"])
                self.assertFalse(c["end_short_of_bank"])
                self.assertFalse(c["reaches_both_banks"])
        steep = [dict(op="update", id="bridge_1", set=dict(yaw_deg=70.0))]  # |cos 70| = 0.342: still across
        c = self.store.patch("demo", 1, steep, "preview")["bridge_checks_after"][0]
        self.assertTrue(c["deck_across_river"])
        self.assertAlmostEqual(c["min_length_to_reach_both_banks_m"], 12.0 / math.cos(math.radians(70)), places=2)
        self.assertEqual(MIN_ACROSS_COS, 0.3)

    def test_bridge_checks_pure_function(self):
        ents = self.store.effective("demo")["entities"]
        self.assertEqual(bridge_checks(ents), self.store.inspect("demo")["bridge_checks"])


if __name__ == "__main__":
    unittest.main()
