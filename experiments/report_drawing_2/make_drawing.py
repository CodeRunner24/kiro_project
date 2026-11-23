"""A new test drawing made by code in a crayon-like style (not a human drawing).

Known layout (pixels on the 1000 x 750 map) is saved to artifacts/truth.json and never shown to the model.
"""
import json
import math
from pathlib import Path

import cv2
import numpy as np

OUT = Path(__file__).resolve().parent / "artifacts"
rng = np.random.default_rng(7)
W, H = 1000, 750


def crayon_fill(img, mask, color, jitter=18):
    noise = rng.normal(0, jitter, (H, W, 1)).astype(np.float32)
    strokes = (np.sin((np.arange(W)[None, :] + np.arange(H)[:, None]) / 3.0) * 8).astype(np.float32)[..., None]
    tex = np.clip(np.array(color, np.float32) + noise + strokes, 0, 255).astype(np.uint8)
    img[mask > 0] = tex[mask > 0]


def outline(img, mask, color, t=3):
    cnts, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
    cv2.drawContours(img, cnts, -1, color, t, cv2.LINE_AA)


def main(river_extra=0, name="drawing"):
    OUT.mkdir(parents=True, exist_ok=True)
    img = np.full((H, W, 3), (232, 242, 248), np.uint8)
    truth = {}
    # Wavy river, center ~ x=430, width ~110.
    river = np.zeros((H, W), np.uint8)
    pts_l = [(int(375 - river_extra / 2 + 18 * math.sin(y / 70)), y) for y in range(0, H, 5)]
    pts_r = [(int(485 + river_extra / 2 + 18 * math.sin(y / 70 + 0.4)), y) for y in range(H - 1, -1, -5)]
    cv2.fillPoly(river, [np.array(pts_l + pts_r)], 255)
    crayon_fill(img, river, (235, 150, 50)); outline(img, river, (200, 110, 20))
    truth["river"] = dict(center_x_px=430, width_px=110 + river_extra)
    # Forest bottom-left with drawn trees.
    forest = np.zeros((H, W), np.uint8)
    cv2.ellipse(forest, (170, 560), (130, 110), 0, 0, 360, 255, -1)
    crayon_fill(img, forest, (90, 205, 130)); outline(img, forest, (40, 150, 60))
    for cx, cy in [(120, 520), (200, 580), (150, 620), (230, 500)]:
        cv2.rectangle(img, (cx - 5, cy), (cx + 5, cy + 35), (40, 80, 120), -1)
        cv2.circle(img, (cx, cy - 5), 26, (50, 160, 60), -1); cv2.circle(img, (cx, cy - 5), 26, (30, 110, 40), 2)
    truth["forest"] = dict(center_px=[170, 560], size_px=[260, 220])
    # Tilted bridge (10 deg) across the river.
    deck = np.zeros((H, W), np.uint8)
    box = cv2.boxPoints(((430, 300), (230, 48), 10)).astype(np.int32)
    cv2.fillPoly(deck, [box], 255)
    crayon_fill(img, deck, (140, 200, 248), 10)
    for i in range(-4, 5):  # planks
        c, s = math.cos(math.radians(10)), math.sin(math.radians(10))
        x, y = 430 + i * 24 * c, 300 + i * 24 * s
        cv2.line(img, (int(x + 22 * s), int(y - 22 * c)), (int(x - 22 * s), int(y + 22 * c)), (60, 100, 150), 2)
    cv2.polylines(img, [box], True, (50, 80, 120), 3)
    truth["bridge"] = dict(center_px=[430, 300], length_px=230, width_px=48, yaw_deg=10)
    # Two houses on the right.
    for i, (x, y) in enumerate([(820, 150), (880, 420)], 1):
        cv2.rectangle(img, (x - 50, y - 35), (x + 50, y + 45), (80, 225, 252), -1)
        cv2.rectangle(img, (x - 50, y - 35), (x + 50, y + 45), (30, 30, 30), 3)
        roof = np.array([[x - 62, y - 35], [x, y - 90], [x + 62, y - 35]])
        cv2.fillPoly(img, [roof], (140, 195, 248)); cv2.polylines(img, [roof], True, (30, 30, 30), 3)
        cv2.rectangle(img, (x - 12, y + 5), (x + 12, y + 45), (60, 100, 170), -1)
        truth[f"house_{i}"] = dict(walls_px=[x - 50, y - 35, x + 50, y + 45])
    # Curved dirt road from the bridge's east end to house 1.
    road = [(560, 322), (640, 320), (700, 300), (745, 250), (790, 200)]
    cv2.polylines(img, [np.array(road)], False, (70, 115, 170), 24, cv2.LINE_AA)
    truth["road"] = dict(path_px=road, width_px=24)
    # Red route: bottom-left -> over the bridge -> towards house 2.
    route = [(40, 330), (150, 300), (250, 280), (320, 282), (430, 300), (540, 320), (640, 360), (760, 430), (800, 520)]
    route_s = cv2.approxPolyDP(np.array(route, np.int32).reshape(-1, 1, 2), 1, False)
    cv2.polylines(img, [route_s], False, (40, 20, 225), 6, cv2.LINE_AA)
    truth["route_px"] = route
    # Scale note.
    cv2.putText(img, "WORLD: 60 m x 40 m", (560, 718), cv2.FONT_HERSHEY_SCRIPT_SIMPLEX, 1.1, (40, 40, 40), 2, cv2.LINE_AA)
    truth["world_size_m"] = [60, 40]
    cv2.rectangle(img, (0, 0), (W - 1, H - 1), (30, 30, 30), 4)
    cv2.imwrite(str(OUT / f"{name}.png"), img)
    (OUT / ("truth.json" if name == "drawing" else f"{name}.truth.json")).write_text(json.dumps(truth, indent=2), encoding="utf-8")
    print("ok")


if __name__ == "__main__":
    import sys
    main(int(sys.argv[1]), sys.argv[2]) if len(sys.argv) > 2 else main()
