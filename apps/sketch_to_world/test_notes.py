"""House height from written notes (R-13 stretch): parsing and house choice, fixed strings, no model."""
import unittest

from notes import attach_heights, parse_height


SCENE = dict(world_size_m=[60, 40], entities=[
    dict(id="terrain_1", type="terrain", center_m=[30, 20, 0], size_m=[60, 40, 1]),
    dict(id="house_1", type="house", center_m=[54, 8, 0], size_m=[5, 5, 3]),
    dict(id="house_2", type="house", center_m=[46, 8, 0], size_m=[5, 5, 3])])


class ParseHeightTests(unittest.TestCase):
    def test_forms(self):
        for text, want in [("6 m", 6.0), ("H 6 m", 6.0), ("h=6m", 6.0), ("h: 4.5 m", 4.5), ("6,5 m", 6.5),
                           ("2 floors", 6.0), ("1 floor", 3.0), ("3 kat", 9.0), ("2 katlı", 6.0)]:
            self.assertEqual(parse_height(text), want, text)

    def test_rejects(self):
        for text in ["WORLD: 60 m x 40 m", "60 m x 40 m", "1 m", "40 m", "12 floors", "house", "", None, "H six m", "6 km"]:
            self.assertIsNone(parse_height(text), text)


class AttachTests(unittest.TestCase):
    def test_nearest_house_within_8_m(self):
        # note box centered at grid (900, 325) -> (54, 13) m: 5 m below house_1
        s = attach_heights(SCENE, [dict(text="H 6 m", bbox=[860, 300, 940, 350])])
        self.assertEqual([(x["house_id"], x["height_m"]) for x in s], [("house_1", 6.0)])
        self.assertIn("needs user confirmation", s[0]["source"])

    def test_far_note_and_non_height_are_ignored(self):
        notes = [dict(text="H 6 m", bbox=[100, 800, 150, 850]), dict(text="WORLD: 60 m x 40 m", bbox=[640, 950, 980, 990]),
                 dict(text="H 6 m", bbox="bad")]
        self.assertEqual(attach_heights(SCENE, notes), [])

    def test_scene_is_not_changed(self):
        before = repr(SCENE)
        attach_heights(SCENE, [dict(text="2 floors", bbox=[740, 300, 800, 350])])
        self.assertEqual(repr(SCENE), before)


if __name__ == "__main__":
    unittest.main()
