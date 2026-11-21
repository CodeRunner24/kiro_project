"""Legend synonym mapping and confirmation rules (R-19a). Fixed strings and synthetic masks, no model."""
import unittest

import cv2
import numpy as np

from extract import entities_from_masks
from legend import add_reason, confirmation_reasons, flag, map_label, refine_symbol_box


class MapLabelTests(unittest.TestCase):
    def test_synonyms(self):
        for label, typ in [("Meadow", "meadow"), ("flowers", "meadow"), ("Wheat field", "field"), ("wheat", "field"), ("Beach", "sand"),
                           ("Windmill", "windmill"), ("water wheel", "watermill"), ("Well", "well"), ("camp fire", "campfire"), ("Tent", "tent"),
                           ("Lantern", "lamp"), ("street lamp", "lamp"), ("Market stall", "stall"), ("çadır", "tent"), ("KUYU", "well"),
                           ("Köprü", "bridge"), ("İLK EV", "house"), ("tower:", "tower")]:
            m = map_label(label)
            self.assertEqual((m["status"], m["type"]), ("mapped", typ), label)

    def test_unmapped_label_is_a_question(self):
        m = map_label("shrine")
        self.assertEqual(m["status"], "unmapped")
        self.assertIsNone(m["type"])
        self.assertIn("shrine", m["question"])
        self.assertIn("ignore", m["options"])

    def test_ambiguous_labels_are_questions(self):
        for label in ("grass", "green area", "mill", "water"):
            m = map_label(label)
            self.assertEqual(m["status"], "ambiguous", label)
            self.assertIsNone(m["type"])
            self.assertGreaterEqual(len(m["candidates"]), 2)
            self.assertTrue(m["question"])
        self.assertEqual(map_label("tent and well")["status"], "ambiguous")   # two types in one label

    def test_theme_labels(self):  # R-32
        for label in ("Night", "moon", "GECE"):
            m = map_label(label)
            self.assertEqual((m["status"], m["theme"]), ("theme", dict(time_of_day="night")), label)
        for label in ("haunted", "Spooky forest", "perili orman"):
            m = map_label(label)
            self.assertEqual((m["status"], m["theme"]["variant"]), ("theme", "haunted"), label)
            self.assertIn("forest", m["theme"]["types"])
            self.assertIn("terrain", m["theme"]["types"])


class ConfirmationTests(unittest.TestCase):
    def test_trusted_entity_has_no_reason(self):
        e = flag(dict(type="house"), confirmation_reasons(dict(type="house"), 5000, 750000, dict(proposed="house", gemma_type="house")))
        self.assertEqual((e["needs_confirmation"], e["confirmation_reason"]), (False, ""))

    def test_each_rule(self):
        cases = [
            (dict(type="house"), dict(mask_area_px=300, image_area_px=750000), "tiny mask"),
            (dict(type="house"), dict(source=dict(proposed="tower", gemma_type="house")), "Gemma corrected"),
            (dict(type="house"), dict(source=dict(gemma_unsure=True)), "unsure"),
            (dict(type="tent"), dict(label=dict(label="tnt", status="unmapped")), "unmapped"),
            (dict(type="house"), dict(ambiguous_match=True), "R-14"),
            (dict(type="forest"), dict(drawn_trees=0), "without drawn trees"),
            (dict(type="windmill"), {}, "R-19b"),
            (dict(type="house"), dict(conflict="overlaps a tent"), "overlaps a tent"),
        ]
        for ent, kw, want in cases:
            r = confirmation_reasons(ent, **kw)
            self.assertTrue(any(want in x for x in r), (want, r))

    def test_cv_proposal_with_question_mark_is_not_a_correction(self):
        self.assertEqual(confirmation_reasons(dict(type="bridge"), source=dict(proposed="bridge?", gemma_type="bridge")), [])

    def test_add_reason(self):
        e = flag(dict(type="house"), [])
        add_reason(e, "ambiguous identity match with the previous revision (R-14)")
        add_reason(e, "ambiguous identity match with the previous revision (R-14)")
        self.assertTrue(e["needs_confirmation"])
        self.assertEqual(e["confirmation_reason"].count("R-14"), 1)


class HybridFlagTests(unittest.TestCase):
    def test_entities_from_masks_flags(self):
        river = np.zeros((750, 1000), np.uint8); river[:, 480:520] = 255
        house = np.zeros((750, 1000), np.uint8); house[100:180, 700:800] = 255
        tiny = np.zeros((750, 1000), np.uint8); tiny[600:615, 100:120] = 255
        forest = np.zeros((750, 1000), np.uint8); cv2.ellipse(forest, (200, 200), (100, 70), 0, 0, 360, 255, -1)
        sources = dict(house=[dict(proposed="tower", gemma_type="house"), dict(proposed="house", gemma_type="house")])
        ents = entities_from_masks(dict(river=[river], house=[house, tiny], forest=[forest]), (60, 40), (750, 1000), sources)
        by = {e["id"]: e for e in ents}
        self.assertTrue(all("needs_confirmation" in e and "confirmation_reason" in e for e in ents))
        self.assertFalse(by["terrain_1"]["needs_confirmation"])
        self.assertFalse(by["river_1"]["needs_confirmation"])
        big = next(e for e in ents if e["type"] == "house" and e["size_m"][0] > 3)
        small = next(e for e in ents if e["type"] == "house" and e["size_m"][0] < 3)
        self.assertIn("Gemma corrected", big["confirmation_reason"])
        self.assertIn("tiny mask", small["confirmation_reason"])
        self.assertIn("without drawn trees", by["forest_1"]["confirmation_reason"])


class LegendLayoutTests(unittest.TestCase):
    def test_frame_snap_and_layout_pairing(self):
        from legend import assign_symbols, legend_frame
        img = np.full((750, 1000, 3), (235, 244, 250), np.uint8)
        cv2.rectangle(img, (20, 500), (320, 730), (255, 255, 255), -1); cv2.rectangle(img, (20, 500), (320, 730), (30, 30, 30), 2)
        cols = [(40, 140, 250), (200, 120, 30), (60, 220, 250), (170, 60, 140)]
        centers = [(50, 560), (200, 560), (50, 660), (200, 660)]           # 2 x 2 legend, reading order
        for (x, y), c in zip(centers, cols):
            cv2.circle(img, (x, y), 12, c, -1)
            cv2.putText(img, "label", (x + 25, y + 6), cv2.FONT_HERSHEY_SIMPLEX, .5, (30, 30, 30), 1, cv2.LINE_AA)
        frame, how = legend_frame(img, [15, 560, 300, 740])                  # Gemma's box: shifted and cut
        self.assertLess(max(abs(a - b) for a, b in zip(frame, [20, 500, 320, 730])), 3); self.assertIn("drawn frame", how)
        gemma = [[30 + dx, 600 + dy, 60 + dx, 630 + dy] for dx, dy in ((0, 0), (120, 0), (0, 60), (120, 60))]  # right layout, wrong place/scale
        got = assign_symbols(img, frame, gemma)
        for (box, _), (x, y) in zip(got, centers):
            self.assertLess(abs((box[0] + box[2]) / 2 - x) + abs((box[1] + box[3]) / 2 - y), 6)


class SymbolBoxTests(unittest.TestCase):
    def test_snaps_to_coloured_symbol_not_text(self):
        img = np.full((750, 1000, 3), (235, 244, 250), np.uint8)
        cv2.rectangle(img, (20, 500), (320, 730), (30, 30, 30), 2)
        cv2.circle(img, (60, 560), 12, (40, 140, 250), -1)
        cv2.putText(img, "tent", (90, 568), cv2.FONT_HERSHEY_SIMPLEX, .6, (30, 30, 30), 2)
        box, how = refine_symbol_box(img, [20, 500, 320, 730], [40, 530, 140, 590])   # Gemma box covering symbol and text
        self.assertLess(abs((box[0] + box[2]) / 2 - 60), 4)
        self.assertLess(abs((box[1] + box[3]) / 2 - 560), 4)
        self.assertIn("component", how)


if __name__ == "__main__":
    unittest.main()
