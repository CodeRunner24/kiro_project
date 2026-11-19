"""R-12: curved river (schema 3 path_m) in bridge checks, playtest start checks and bridge crossings. No Unreal."""
import copy
import json
import unittest

from world_store import fixture_path, bridge_checks, river_x_at, river_half_width, river_bank_polygon
from playtest import start_problem
import playtest_worker as worker


def scene():
    with open(fixture_path("curved_river"), encoding="utf-8") as f:
        return json.load(f)


class CurvedRiverTests(unittest.TestCase):
    def setUp(self):
        self.scene = scene()
        self.river = next(e for e in self.scene["entities"] if e["type"] == "river")

    def test_local_center_and_width(self):
        self.assertEqual(river_x_at(self.river, 0), 30.0)
        self.assertAlmostEqual(river_x_at(self.river, 9), 26.0)   # between (27,6) and (25,12)
        self.assertEqual(river_x_at(self.river, 29), 36.0)        # straight section under the bridge
        self.assertEqual(river_half_width(self.river), 3.0)
        self.assertEqual(len(river_bank_polygon(self.river)), 2 * len(self.river["path_m"]))
        straight = dict(center_m=[30, 20, 0], size_m=[8, 40, 0.2])
        self.assertEqual((river_x_at(straight, 5), river_half_width(straight), river_bank_polygon(straight)), (30, 4, None))

    def test_bridge_reaches_both_local_banks(self):
        c = bridge_checks(self.scene["entities"])[0]
        self.assertEqual(c["river_width_m"], 6.0)  # local width, not the 17 m bounding box
        self.assertTrue(c["reaches_both_banks"])
        self.assertEqual((c["west_end_over_land_m"], c["east_end_over_land_m"]), (3.0, 3.0))

    def test_bridge_shorter_than_local_width_fails(self):
        s = copy.deepcopy(self.scene)
        next(e for e in s["entities"] if e["id"] == "bridge_1")["size_m"][0] = 5.5
        self.assertFalse(bridge_checks(s["entities"])[0]["reaches_both_banks"])

    def test_start_in_channel_rejected_bank_inside_bbox_accepted(self):
        self.assertIn("water", start_problem([25.0, 12.0], self.scene))  # channel center at y=12
        self.assertIsNone(start_problem([36.0, 12.0], self.scene))       # inside the bbox (22..39) but on the bank

    def test_bridge_crossing_uses_local_center(self):
        s = lambda x, f: dict(position=[x, 29.0, 0.9], grounded=True, floor_source_id=f)
        # Entry at x=31 is west of the local center 36 but east of the bbox center 30.5.
        trace = [s(31, "terrain_1"), s(34, "bridge_1"), s(38, "bridge_1"), s(41, "terrain_1")]
        self.assertTrue(worker.bridge_crossings(trace, self.scene)[0]["crossed"])
        back = [s(31, "terrain_1"), s(34, "bridge_1"), s(32, "terrain_1")]
        self.assertFalse(worker.bridge_crossings(back, self.scene)[0]["crossed"])


if __name__ == "__main__":
    unittest.main()
