"""Synthetic painted maps with known geometry (spec: .kiro/specs/drawing-to-world/)."""
import math
import unittest

import cv2
import numpy as np

from extract import build_scene, DrawingError, ROUTE_EDGE_MARGIN_M, route_from_mask
from kiro_checks import validate_scene

PAPER, BLUE, GREEN, YELLOW, TAN, BROWN, RED = (235, 244, 250), (240, 150, 40), (60, 200, 110), (60, 220, 250), (130, 190, 250), (60, 110, 175), (40, 20, 230)


# S-curve river centerline (px) for river_curve=True: vertical, diagonal, vertical (bridge row 420), diagonal, vertical.
S_CURVE = [(380, 0), (380, 200), (500, 330), (500, 500), (620, 630), (620, 749)]


def l_forest(img, color):
    """Concave L-shaped green blob: two overlapping ellipses (R-13 outline test)."""
    cv2.ellipse(img, (200, 150), (150, 50), 0, 0, 360, color, -1)
    cv2.ellipse(img, (100, 300), (50, 180), 0, 0, 360, color, -1)
    return img


def painted(bridge_angle=0.0, branched_road=False, river=True, river_half=60, river_curve=False, forest_l=False):
    img = np.full((750, 1000, 3), PAPER, np.uint8)
    if river and river_curve:
        cv2.polylines(img, [np.array(S_CURVE)], False, BLUE, 120)   # 120 px = 6 m perpendicular width
    elif river:
        cv2.rectangle(img, (500 - river_half, 0), (500 + river_half, 749), BLUE, -1)  # default 120 px wide, center 500
    if forest_l:
        l_forest(img, GREEN)
    else:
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


def seg_dist(p, path):
    """Distance from point p to the polyline path (meters)."""
    best = math.inf
    for a, b in zip(path, path[1:]):
        a, b, q = np.array(a, float), np.array(b, float), np.array(p, float)
        t = np.clip(np.dot(q - a, b - a) / max(np.dot(b - a, b - a), 1e-12), 0, 1)
        best = min(best, float(np.linalg.norm(q - (a + t * (b - a)))))
    return best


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

    def test_round_yellow_disc_is_a_moon(self):  # R-32
        img = painted(); cv2.circle(img, (300, 620), 40, YELLOW, -1)
        s, _ = scene(img)
        self.assertEqual(s["time_of_day"], "night")
        self.assertEqual(len([e for e in s["entities"] if e["type"] == "house"]), 1)
        self.assertIn("bbox_px", s["theme_provenance"])
        self.assertIsNone(validate_scene(s))

    def test_yellow_square_stays_a_house(self):  # R-32: a square scores ~0.64 < 0.8
        img = painted(); cv2.rectangle(img, (260, 580), (340, 660), YELLOW, -1)
        s, _ = scene(img)
        self.assertNotIn("time_of_day", s)
        self.assertEqual(len([e for e in s["entities"] if e["type"] == "house"]), 2)

    def test_tilted_bridge_yaw(self):
        s, _ = scene(painted(bridge_angle=12))
        b = next(x for x in s["entities"] if x["type"] == "bridge")
        self.assertAlmostEqual(abs(b.get("yaw_deg", 0)), 12, delta=2.5)

    def test_short_bridge_is_still_a_bridge(self):
        s, _ = scene(painted(river_half=130))   # river 260 px wider than the 240 px deck
        b = [x for x in s["entities"] if x["type"] == "bridge"]
        self.assertEqual(len(b), 1)
        self.assertLess(b[0]["size_m"][0], next(x for x in s["entities"] if x["type"] == "river")["size_m"][0])

    def test_short_bridge_is_flagged_with_proposal(self):  # R-20: flagged, never lengthened silently
        from world_store import bridge_checks
        s, _ = scene(painted(river_half=130))
        b = next(x for x in s["entities"] if x["type"] == "bridge")
        self.assertTrue(b["needs_confirmation"])
        self.assertTrue(b["confirmation_reason"].startswith("bridge_end_short_of_bank"), b["confirmation_reason"])
        (c,) = bridge_checks(s["entities"])
        self.assertEqual(b["provenance"]["bridge_end_check"]["proposed_length_m"], c["proposed_length_m"])
        self.assertIn(f"extend to reach both banks: {c['proposed_length_m']} m", b["confirmation_reason"])
        self.assertLess(b["size_m"][0], c["proposed_length_m"])  # the drawn length is kept

    def test_bridge_reaching_both_banks_is_not_flagged(self):  # R-20
        s, _ = scene(painted())
        b = next(x for x in s["entities"] if x["type"] == "bridge")
        self.assertNotIn("bridge_end_short_of_bank", b.get("confirmation_reason", ""))
        self.assertNotIn("bridge_end_check", b.get("provenance", {}))

    def test_deck_along_the_river_is_flagged_without_proposal(self):  # R-20: no 1/cos yaw proposal near 90 deg
        from extract import flag_bridge_ends
        river = dict(id="river_1", type="river", center_m=[25.0, 15.0, 0.0], size_m=[6.0, 30.0, 0.2])
        b = dict(id="bridge_1", type="bridge", center_m=[25.0, 15.0, 0.0], size_m=[12.0, 3.0, 0.4], yaw_deg=85.0)
        flag_bridge_ends([river, b])
        self.assertTrue(b["needs_confirmation"])
        self.assertTrue(b["confirmation_reason"].startswith("bridge_not_across_river"), b["confirmation_reason"])
        self.assertNotIn("bridge_end_short_of_bank", b["confirmation_reason"])
        self.assertNotIn("bridge_end_check", b.get("provenance", {}))
        self.assertEqual(b["size_m"][0], 12.0)

    def test_hybrid_short_bridge_is_flagged(self):  # R-20, hybrid masks
        from extract import entities_from_masks
        river = np.zeros((750, 1000), np.uint8); river[:, 480:520] = 255   # 4 m wide (0.1 m/px)
        bridge = np.zeros((750, 1000), np.uint8); bridge[400:430, 475:525] = 255  # 5 m deck: 0.5 m over land per end
        ents = entities_from_masks(dict(river=[river], bridge=[bridge]), (100, 75), (750, 1000))
        (b,) = [e for e in ents if e["type"] == "bridge"]
        self.assertIn("bridge_end_short_of_bank", b["confirmation_reason"])
        self.assertTrue(b["needs_confirmation"])

    def test_scene_without_river_keeps_terrain_and_route(self):
        dry, _ = scene(painted(river=False))
        self.assertEqual(sum(e["type"] == "terrain" for e in dry["entities"]), 1)
        self.assertFalse(any(e["type"] in ("river", "bridge") for e in dry["entities"]))
        self.assertGreaterEqual(len(dry["route_m"]), 2)

    def test_branched_road_rejected(self):
        with self.assertRaises(DrawingError):
            scene(painted(branched_road=True))

    def test_straight_river_stays_schema_2(self):  # R-12: lowest schema that holds the scene
        s, _ = scene(painted())
        self.assertEqual(s["schema_version"], 2)
        self.assertNotIn("path_m", next(x for x in s["entities"] if x["type"] == "river"))

    def test_curved_river_path(self):  # R-12
        s, rep = scene(painted(river_curve=True))
        e = {x["id"]: x for x in s["entities"]}
        r = e["river_1"]
        self.assertIn("path_m", r)
        self.assertEqual(s["schema_version"], 3)
        self.assertIsNone(validate_scene(s))
        self.assertLess(abs(r["width_m"] - 6.0), 0.3)
        self.assertIn("bridge_1", e)
        sx, sy = 0.05, 0.04
        true = [(x0 + (x1 - x0) * t, y0 + (y1 - y0) * t) for (x0, y0), (x1, y1) in zip(S_CURVE, S_CURVE[1:]) for t in np.linspace(0, 1, 20)]
        dists = [seg_dist((x * sx, y * sy), r["path_m"]) for x, y in true]
        self.assertLess(float(np.mean(dists)), 0.5)
        self.assertIn("polyline_max_error_m", rep["objects"]["river_1"])

    def test_concave_forest_outline(self):  # R-13
        s, _ = scene(painted(forest_l=True))
        f = next(x for x in s["entities"] if x["type"] == "forest")
        self.assertIn("outline_m", f)
        self.assertLessEqual(len(f["outline_m"]), 64)
        self.assertEqual(s["schema_version"], 3)
        self.assertIsNone(validate_scene(s))
        truth = l_forest(np.zeros((750, 1000), np.uint8), 255) > 0
        got = np.zeros((750, 1000), np.uint8)
        cv2.fillPoly(got, [np.round(np.array([[x / 0.05, y / 0.04] for x, y in f["outline_m"]])).astype(np.int32)], 255)
        got = got > 0
        self.assertGreaterEqual((truth & got).sum() / (truth | got).sum(), 0.85)

    def test_ellipse_forest_has_no_outline(self):  # the bbox ellipse already fits: stays schema 2
        s, _ = scene(painted())
        self.assertNotIn("outline_m", next(x for x in s["entities"] if x["type"] == "forest"))

    def test_cv_lake_is_not_part_of_the_river(self):  # R-13: blue region off the map edges = lake
        img = painted()
        truth = np.zeros((750, 1000), np.uint8)
        cv2.ellipse(truth, (200, 600), (110, 50), 0, 0, 360, 255, -1); cv2.ellipse(truth, (300, 600), (40, 70), 0, 0, 360, 255, -1)
        img[truth > 0] = BLUE
        s, _ = scene(img)
        e = {x["id"]: x for x in s["entities"]}
        self.assertAlmostEqual(e["river_1"]["center_m"][0], 25.0, delta=0.15)
        self.assertNotIn("path_m", e["river_1"])
        self.assertIn("outline_m", e["lake_1"])
        got = np.zeros((750, 1000), np.uint8)
        cv2.fillPoly(got, [np.round(np.array([[x / 0.05, y / 0.04] for x, y in e["lake_1"]["outline_m"]])).astype(np.int32)], 255)
        self.assertGreaterEqual(((truth > 0) & (got > 0)).sum() / ((truth > 0) | (got > 0)).sum(), 0.85)
        self.assertIsNone(validate_scene(s))

    def test_hybrid_lake_outline(self):  # R-13, hybrid masks
        from extract import entities_from_masks
        river = np.zeros((750, 1000), np.uint8); river[:, 480:520] = 255
        lake = np.zeros((750, 1000), np.uint8); cv2.rectangle(lake, (650, 100), (900, 400), 255, -1); cv2.rectangle(lake, (650, 100), (780, 300), 0, -1)
        ents = entities_from_masks(dict(river=[river], lake=[lake]), (100, 75), (750, 1000))
        (lk,) = [e for e in ents if e["type"] == "lake"]
        self.assertIn("outline_m", lk)
        got = np.zeros((750, 1000), np.uint8)
        cv2.fillPoly(got, [np.round(np.array([[x / 0.1, y / 0.1] for x, y in lk["outline_m"]])).astype(np.int32)], 255)
        self.assertGreaterEqual(((lake > 0) & (got > 0)).sum() / ((lake > 0) | (got > 0)).sum(), 0.85)

    def test_provenance_marks_cv_geometry(self):
        s, _ = scene(painted())
        for e in s["entities"]:
            self.assertIn("geometry", e["provenance"])
            self.assertNotIn("asset_path", e)

def dashes(points, dash=14, gap=10, thick=5):
    """Gray dashed polyline mask (uint8) through the given px points."""
    mk = np.zeros((750, 1000), np.uint8)
    for (x0, y0), (x1, y1) in zip(points, points[1:]):
        L = math.hypot(x1 - x0, y1 - y0); ux, uy = (x1 - x0) / L, (y1 - y0) / L; s = 0.0
        while s < L:
            e = min(s + dash, L)
            cv2.line(mk, (int(x0 + ux * s), int(y0 + uy * s)), (int(x0 + ux * e), int(y0 + uy * e)), 255, thick)
            s = e + gap
    return mk


class RouteEdgeTests(unittest.TestCase):
    def test_route_drawn_from_the_paper_border_stays_inside_the_reset_area(self):
        mask = np.zeros((750, 1000), np.uint8)
        cv2.line(mask, (0, 740), (999, 5), 255, 9)
        route = route_from_mask(mask, [60.0, 40.0])
        self.assertGreaterEqual(len(route), 2)
        for x, y in route:
            self.assertTrue(ROUTE_EDGE_MARGIN_M <= x <= 60 - ROUTE_EDGE_MARGIN_M, route)
            self.assertTrue(ROUTE_EDGE_MARGIN_M <= y <= 40 - ROUTE_EDGE_MARGIN_M, route)


class FencePolylineTests(unittest.TestCase):
    def test_l_shaped_dashed_fence_is_one_polyline_with_corner(self):
        from extract import entities_from_masks
        river = np.zeros((750, 1000), np.uint8); river[:, 480:520] = 255
        fence = dashes([(700, 100), (700, 330), (900, 330)])
        ents = entities_from_masks(dict(river=[river], fence=[fence]), (100, 75), (750, 1000))
        fences = [e for e in ents if e["type"] == "fence"]
        self.assertEqual(len(fences), 1)
        path = fences[0]["path_m"]
        self.assertEqual(len(path), 3)
        corner = min(path, key=lambda p: math.hypot(p[0] - 70, p[1] - 33))
        self.assertLess(math.hypot(corner[0] - 70, corner[1] - 33), 1.0)
        ends = sorted([path[0], path[-1]])
        self.assertLess(math.hypot(ends[0][0] - 70, ends[0][1] - 10), 1.0)
        self.assertLess(math.hypot(ends[1][0] - 90, ends[1][1] - 33), 1.0)

    def test_l_fence_split_by_road_gap_is_merged(self):
        from extract import entities_from_masks
        river = np.zeros((750, 1000), np.uint8); river[:, 480:520] = 255
        fence = np.maximum(dashes([(700, 100), (700, 330), (760, 330)]), dashes([(800, 330), (900, 330)]))  # 4 m gap (road)
        ents = entities_from_masks(dict(river=[river], fence=[fence]), (100, 75), (750, 1000))
        fences = [e for e in ents if e["type"] == "fence"]
        self.assertEqual(len(fences), 1)
        self.assertEqual(len(fences[0]["path_m"]), 3)
        self.assertAlmostEqual(max(p[0] for p in fences[0]["path_m"]), 90.0, delta=1.0)

    def test_straight_dashed_fence_stays_two_points(self):
        from extract import entities_from_masks
        river = np.zeros((750, 1000), np.uint8); river[:, 480:520] = 255
        ents = entities_from_masks(dict(river=[river], fence=[dashes([(100, 600), (400, 600)])]), (100, 75), (750, 1000))
        (f,) = [e for e in ents if e["type"] == "fence"]
        self.assertEqual(len(f["path_m"]), 2)
        self.assertAlmostEqual(abs(f["path_m"][1][0] - f["path_m"][0][0]), 30.0, delta=0.8)


if __name__ == "__main__":
    unittest.main()

