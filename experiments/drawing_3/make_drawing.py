"""Drawing 3 (code-drawn, not a human drawing): symbol language + legend for the new object types.

Legend (also drawn on the paper): gray blob = rock, blue round = lake, purple triangle = tower,
gray dashes = fence, brown rings = hill. Known layout in artifacts/truth.json (never shown to models).
"""
import json
import math
from pathlib import Path

import cv2
import numpy as np

OUT = Path(__file__).resolve().parent / "artifacts"
rng = np.random.default_rng(11)
W, H = 1000, 750
PAPER, INK = (232, 242, 248), (35, 35, 35)


def texture(img, mask, color, j=12):
    n = rng.normal(0, j, (H, W, 1)).astype(np.float32)
    s = (np.sin((np.arange(W)[None] + np.arange(H)[:, None]) / 3.0) * 6).astype(np.float32)[..., None]
    img[mask > 0] = np.clip(np.array(color, np.float32) + n + s, 0, 255).astype(np.uint8)[mask > 0]


def blob(cx, cy, r, k=9, jit=.25):
    a = np.linspace(0, 2 * np.pi, k, endpoint=False)
    rr = r * (1 + rng.uniform(-jit, jit, k))
    return np.array([(cx + rr[i] * math.cos(a[i]), cy + rr[i] * math.sin(a[i])) for i in range(k)], np.int32)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    img = np.full((H, W, 3), PAPER, np.uint8); T = {}
    m = np.zeros((H, W), np.uint8)
    cv2.fillPoly(m, [np.array([(int(470 + 14 * math.sin(y / 60)), y) for y in range(0, H, 5)] + [(int(560 + 14 * math.sin(y / 60 + .5)), y) for y in range(H - 1, -1, -5)])], 255)
    texture(img, m, (235, 150, 50)); T["river"] = dict(center_x_px=515, width_px=90)
    box = cv2.boxPoints(((515, 330), (190, 44), -6)).astype(np.int32); dm = np.zeros((H, W), np.uint8); cv2.fillPoly(dm, [box], 255)
    texture(img, dm, (140, 200, 248), 6); cv2.polylines(img, [box], True, (50, 80, 120), 3); T["bridge"] = dict(center_px=[515, 330], length_px=190, yaw_deg=-6)
    fm = np.zeros((H, W), np.uint8); cv2.ellipse(fm, (170, 170), (125, 95), 0, 0, 360, 255, -1); texture(img, fm, (90, 205, 130)); cv2.ellipse(img, (170, 170), (125, 95), 0, 0, 360, (40, 150, 60), 3)
    trees = [(120, 140), (200, 120), (160, 210), (240, 190), (95, 205)]
    for x, y in trees:
        cv2.rectangle(img, (x - 4, y), (x + 4, y + 28), (40, 80, 120), -1); cv2.circle(img, (x, y - 4), 22, (50, 160, 60), -1); cv2.circle(img, (x, y - 4), 22, (30, 110, 40), 2)
    T["forest"] = dict(center_px=[170, 170], size_px=[250, 190], trees_px=trees)
    hx, hy = 820, 170
    cv2.rectangle(img, (hx - 50, hy - 35), (hx + 50, hy + 45), (80, 225, 252), -1); cv2.rectangle(img, (hx - 50, hy - 35), (hx + 50, hy + 45), INK, 3)
    roof = np.array([[hx - 62, hy - 35], [hx, hy - 90], [hx + 62, hy - 35]]); cv2.fillPoly(img, [roof], (140, 195, 248)); cv2.polylines(img, [roof], True, INK, 3)
    T["house"] = dict(walls_px=[hx - 50, hy - 35, hx + 50, hy + 45])
    fence = [(730, 60), (730, 250), (910, 250)]
    for (x0, y0), (x1, y1) in zip(fence, fence[1:]):
        L = math.dist((x0, y0), (x1, y1)); n = int(L // 22)
        for i in range(n):
            a, b = i / n, (i + .55) / n
            cv2.line(img, (int(x0 + (x1 - x0) * a), int(y0 + (y1 - y0) * a)), (int(x0 + (x1 - x0) * b), int(y0 + (y1 - y0) * b)), (110, 110, 110), 6)
    T["fence"] = dict(path_px=fence)
    road = [(612, 334), (690, 330), (760, 300), (800, 220)]
    cv2.polylines(img, [np.array(road)], False, (70, 115, 170), 22, cv2.LINE_AA); T["road"] = dict(path_px=road, width_px=22)
    lm = np.zeros((H, W), np.uint8); cv2.ellipse(lm, (840, 560), (95, 70), 0, 0, 360, 255, -1); texture(img, lm, (235, 150, 50)); cv2.ellipse(img, (840, 560), (95, 70), 0, 0, 360, (200, 110, 20), 3)
    T["lake"] = dict(center_px=[840, 560], size_px=[190, 140])
    rocks = [(330, 470, 26), (390, 530, 20), (300, 560, 30)]
    for x, y, r in rocks:
        p = blob(x, y, r); rmk = np.zeros((H, W), np.uint8); cv2.fillPoly(rmk, [p], 255); texture(img, rmk, (150, 150, 150), 8); cv2.polylines(img, [p], True, (80, 80, 80), 2)
    T["rocks"] = [dict(center_px=[x, y], radius_px=r) for x, y, r in rocks]
    tx, ty = 660, 520
    cv2.rectangle(img, (tx - 26, ty - 10), (tx + 26, ty + 40), (160, 90, 150), -1); cv2.rectangle(img, (tx - 26, ty - 10), (tx + 26, ty + 40), INK, 3)
    tri = np.array([[tx - 34, ty - 10], [tx, ty - 60], [tx + 34, ty - 10]]); cv2.fillPoly(img, [tri], (130, 60, 120)); cv2.polylines(img, [tri], True, INK, 3)
    T["tower"] = dict(bbox_px=[tx - 34, ty - 60, tx + 34, ty + 40])
    for i, r in enumerate((80, 58, 36)):
        cv2.ellipse(img, (190, 470), (r + 25, r), 0, 0, 360, (60, 110, 160), 3)
    T["hill"] = dict(center_px=[190, 470], size_px=[210, 160])
    route = [(40, 380), (160, 360), (300, 340), (430, 336), (515, 330), (600, 322), (690, 380), (720, 470), (760, 640)]
    cv2.polylines(img, [np.array(route)], False, (40, 20, 225), 6, cv2.LINE_AA); T["route_px"] = route
    # legend box (bottom-left) and scale note
    cv2.rectangle(img, (20, 600), (330, 735), (255, 255, 255), -1); cv2.rectangle(img, (20, 600), (330, 735), INK, 2)
    cv2.putText(img, "LEGEND", (32, 622), cv2.FONT_HERSHEY_SIMPLEX, .55, INK, 2)
    items = [("rock", (150, 150, 150)), ("lake", (235, 150, 50)), ("tower", (130, 60, 120)), ("fence", (110, 110, 110)), ("hill", (60, 110, 160))]
    for i, (name, col) in enumerate(items):
        y = 640 + i * 19; x = 40 if i < 3 else 190; y = 640 + (i % 3) * 30
        if name == "fence": cv2.line(img, (x, y), (x + 12, y), col, 5); cv2.line(img, (x + 18, y), (x + 30, y), col, 5)
        elif name == "hill": cv2.ellipse(img, (x + 14, y), (14, 9), 0, 0, 360, col, 2)
        elif name == "tower": cv2.fillPoly(img, [np.array([[x, y + 8], [x + 14, y - 10], [x + 28, y + 8]])], col)
        else: cv2.circle(img, (x + 14, y), 10, col, -1)
        cv2.putText(img, name, (x + 40, y + 6), cv2.FONT_HERSHEY_SIMPLEX, .55, INK, 1, cv2.LINE_AA)
    cv2.putText(img, "WORLD: 80 m x 60 m", (600, 718), cv2.FONT_HERSHEY_SCRIPT_SIMPLEX, 1.1, (40, 40, 40), 2, cv2.LINE_AA)
    cv2.rectangle(img, (0, 0), (W - 1, H - 1), (30, 30, 30), 4)
    T["world_size_m"] = [80, 60]; T["legend_px"] = [20, 600, 330, 735]
    cv2.imwrite(str(OUT / "drawing.png"), img); (OUT / "truth.json").write_text(json.dumps(T, indent=2), encoding="utf-8")
    print("ok")


if __name__ == "__main__":
    main()
