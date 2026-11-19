import copy
import unittest

from revision import diff

BASE = dict(entities=[
    dict(id="terrain_1", type="terrain", center_m=[30, 20, 0], size_m=[60, 40, 1]),
    dict(id="river_1", type="river", center_m=[26, 20, 0], size_m=[6.7, 40, .2]),
    dict(id="bridge_1", type="bridge", center_m=[25.8, 16, 0], size_m=[13.5, 2.3, .4], yaw_deg=10),
    dict(id="house_1", type="house", center_m=[52.8, 21.3, 0], size_m=[5.8, 6.8, 3]),
    dict(id="house_2", type="house", center_m=[49.2, 6.9, 0], size_m=[5.8, 6.8, 3])])


class RevisionTests(unittest.TestCase):
    def test_same_drawing_gives_no_ops(self):
        ops, m = diff(BASE, copy.deepcopy(BASE))
        self.assertEqual(ops, [])
        self.assertEqual(len(m), 5)

    def test_jitter_is_not_a_change(self):
        new = copy.deepcopy(BASE); new["entities"][3]["center_m"][0] += 0.2
        self.assertEqual(diff(BASE, new)[0], [])

    def test_river_widening_updates_only_river(self):
        new = copy.deepcopy(BASE); new["entities"][1]["size_m"][0] = 13.8
        ops, _ = diff(BASE, new)
        self.assertEqual(ops, [dict(op="update", id="river_1", set=dict(size_m=[13.8, 40, .2]))])

    def test_ids_come_from_old_world_not_new_extraction(self):
        new = copy.deepcopy(BASE)
        new["entities"][3]["id"], new["entities"][4]["id"] = "house_2", "house_1"   # extractor numbered them the other way
        new["entities"][3]["size_m"][2] = 4
        ops, m = diff(BASE, new)
        self.assertEqual(ops[0]["id"], "house_1")

    def test_far_object_is_add_plus_delete(self):
        new = copy.deepcopy(BASE); new["entities"][4]["center_m"] = [10, 30, 0]
        ops, _ = diff(BASE, new)
        self.assertEqual(sorted(o["op"] for o in ops), ["add", "delete"])
        self.assertEqual(next(o for o in ops if o["op"] == "add")["entity"]["id"], "house_3")


def houses(*centers):
    return dict(entities=[dict(id="terrain_1", type="terrain", center_m=[30, 20, 0], size_m=[60, 40, 1])] +
                [dict(id=f"house_{i}", type="house", center_m=[x, y, 0], size_m=[5, 5, 3]) for i, (x, y) in enumerate(centers, 1)])


class OptimalMatchingTests(unittest.TestCase):  # R-14
    def test_near_swap_keeps_identity(self):
        # Nearest-first would give the first new house to house_2 (2.5 m) and then lose house_1 (9 m > gate).
        old = houses((10, 10), (16, 10))
        new = houses((13.5, 10), (19, 10))
        ops, m = diff(old, new)
        pairs = {x["new_extraction_id"]: x["old_id"] for x in m if x["type"] == "house"}
        self.assertEqual(pairs, {"house_1": "house_1", "house_2": "house_2"})
        self.assertEqual(sorted(o["op"] for o in ops), ["update", "update"])

    def test_mirrored_houses_moved_to_middle_are_ambiguous(self):
        old = houses((24, 20), (36, 20))
        new = houses((29.5, 20), (30.5, 20))
        _, m = diff(old, new)
        hm = [x for x in m if x["type"] == "house"]
        self.assertEqual(len(hm), 2)
        self.assertTrue(all(x["ambiguous"] for x in hm))
        self.assertEqual({x["old_id"] for x in hm}, {"house_1", "house_2"})

    def test_clear_match_is_not_ambiguous(self):
        _, m = diff(BASE, copy.deepcopy(BASE))
        self.assertFalse(any(x["ambiguous"] for x in m))
        self.assertTrue(all(x["margin"] == float("inf") for x in m if x["type"] in ("river", "bridge", "terrain")))


if __name__ == "__main__":
    unittest.main()
