"""Synthetic painted maps with known geometry (spec: .kiro/specs/drawing-to-world/)."""
import math
import unittest

import cv2
import numpy as np

from extract import build_scene, DrawingError

PAPER, BLUE, GREEN, YELLOW, TAN, BROWN, RED = (235, 244, 250), (240, 150, 40), (60, 200, 110), (60, 220, 250), (130, 190, 250), (60, 110, 175), (40, 20, 230)


def painted(bridge_angle=0.0, branched_road=False, river=True, river_half=60):
    img = np.full((750, 1000, 3), PAPER, np.uint8)
    if river:
        cv2.rectangle(img, (500 - river_half, 0), (500 + river_half, 749), BLUE, -1)  # default 120 px wide, center 500
    cv2.ellipse(img, (160, 180), (110, 90), 0, 0, 360, GREEN, -1)
    cv2.rectangle(img, (800, 100), (900, 200), YELLOW, -1)
    box = cv2.boxPoints(((500, 420), (240, 50), bridge_angle)).astype(np.int32)
    cv2.fillPoly(img, [box], TAN)
    cv2.polylines(img, [np.array([[640, 420], [760, 420], [850, 300], [850, 215]])], False, BROWN, 22)
    if branched_road:
        cv2.line(img, (760, 420), (760, 600), BROWN, 22)
    cv2.polylines(img, [np.array([[40, 650], [300, 430], [700, 430], [960, 650]])], False, RED, 6)
    return img


def scene(img):
    return build_scene(img, [50.0, 30.0], "user", [])


class ExtractTests(unittest.TestCase):
    def test_known_geometry(self):
        s, _ = scene(painted())
        e = {x["id"]: x for x in s["entities"]}
        self.assertAlmostEqual(e["river_1"]["center_m"][0], 25.0, delta=0.15)       # 500 px * 0.05
        self.assertAlmostEqual(e["river_1"]["size_m"][0], 6.0, delta=0.2)           # 120 px * 0.05
        self.assertAlmostEqual(e["bridge_1"]["size_m"][0], 12.0, delta=0.6)         # 240 px * 0.05
        self.assertAlmostEqual(e["house_1"]["center_m"][0], 42.5, delta=0.2)
        self.assertAlmostEqual(e["forest_1"]["size_m"][0], 11.0, delta=0.6)         # 220 px * 0.05
        road = e["road_1"]
        self.assertGreater(len(road["path_m"]), 2)
        self.assertAlmostEqual(road["width_m"], 22 * 0.045, delta=0.35)
        self.assertGreater(len(s["route_m"]), 3)
        self.assertLess(s["route_m"][0][0], s["route_m"][-1][0])                    # left end first

    def test_tilted_bridge_yaw(self):
        s, _ = scene(painted(bridge_angle=12))
        b = next(x for x in s["entities"] if x["type"] == "bridge")
        self.assertAlmostEqual(abs(b.get("yaw_deg", 0)), 12, delta=2.5)

    def test_short_bridge_is_still_a_bridge(self):
        s, _ = scene(painted(river_half=130))   # river 260 px wider than the 240 px deck
        b = [x for x in s["entities"] if x["type"] == "bridge"]
        self.assertEqual(len(b), 1)
        self.assertLess(b[0]["size_m"][0], next(x for x in s["entities"] if x["type"] == "river")["size_m"][0])

    def test_missing_river_rejected(self):
        with self.assertRaises(DrawingError):
            scene(painted(river=False))

    def test_branched_road_rejected(self):
        with self.assertRaises(DrawingError):
            scene(painted(branched_road=True))

    def test_provenance_marks_cv_geometry(self):
        s, _ = scene(painted())
        for e in s["entities"]:
            self.assertIn("geometry", e["provenance"])
            self.assertNotIn("asset_path", e)


if __name__ == "__main__":
    unittest.main(verbosity=2)
