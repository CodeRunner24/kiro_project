"""Drawing vocab (R-19a): code-drawn synthetic image (NOT a hand drawing or photo) with a legend of new symbols.

    python experiments/drawing_vocab/make_drawing.py

Writes artifacts/drawing_vocab.png (1000 x 750 px, world 60 m x 40 m) and artifacts/truth.json (every object's bbox in
meters, plus region masks truth_meadow.png / truth_forest.png). Base objects: straight river, bridge, house, forest with
drawn trees, red route. New legend symbols: windmill, tent (2), campfire, well, lamp (3), meadow (green area with flowers),
and 'shrine' (a label the vocabulary does not know, so it must become a question).
"""
import json
import math
from pathlib import Path

import cv2
import numpy as np

OUT = Path(__file__).resolve().parent / "artifacts"
W_PX, H_PX, WORLD = 1000, 750, (60.0, 40.0)
SX, SY = WORLD[0] / W_PX, WORLD[1] / H_PX
PAPER, BLUE, GREEN, YELLOW, TAN, RED = (235, 244, 250), (240, 150, 40), (60, 200, 110), (60, 220, 250), (130, 190, 250), (40, 20, 230)
INK, GRAY, ORANGE, BROWN, DARKGREEN = (30, 30, 30), (150, 150, 150), (40, 140, 250), (40, 80, 130), (40, 140, 50)
MEADOW, FLOWER1, FLOWER2, PURPLE = (150, 230, 170), (255, 255, 255), (200, 120, 200), (170, 60, 140)


def px(x, y):
    return (int(round(x / SX)), int(round(y / SY)))


def L(m):  # meters -> px (mean scale)
    return int(round(m / ((SX + SY) / 2)))


def windmill(img, x, y, s=1.0):
    """Gray body + 4 dark blades crossing at the hub. Returns bbox px."""
    cx, cy = px(x, y)
    cv2.rectangle(img, (cx - L(.7 * s), cy), (cx + L(.7 * s), cy + L(2.2 * s)), GRAY, -1)
    cv2.rectangle(img, (cx - L(.7 * s), cy), (cx + L(.7 * s), cy + L(2.2 * s)), INK, 2)
    r = L(2.0 * s)
    for a in (45, 135, 225, 315):
        ex, ey = int(cx + r * math.cos(math.radians(a))), int(cy + r * math.sin(math.radians(a)))
        cv2.line(img, (cx, cy), (ex, ey), (90, 60, 50), max(2, L(.35 * s)))
    cv2.circle(img, (cx, cy), max(2, L(.3 * s)), INK, -1)
    return [cx - r, cy - r, cx + r, max(cy + r, cy + L(2.2 * s))]


def tent(img, x, y, s=1.0):
    cx, cy = px(x, y); hw, hh = L(1.5 * s), L(1.2 * s)
    pts = np.array([[cx - hw, cy + hh], [cx, cy - hh], [cx + hw, cy + hh]], np.int32)
    cv2.fillPoly(img, [pts], ORANGE); cv2.polylines(img, [pts], True, INK, 2); cv2.line(img, (cx, cy - hh), (cx, cy + hh), INK, 1)
    return [cx - hw, cy - hh, cx + hw, cy + hh]


def campfire(img, x, y, s=1.0):
    cx, cy = px(x, y); r = L(1.0 * s)
    cv2.line(img, (cx - r, cy - r // 2), (cx + r, cy + r // 2), BROWN, max(3, L(.3 * s)))
    cv2.line(img, (cx - r, cy + r // 2), (cx + r, cy - r // 2), BROWN, max(3, L(.3 * s)))
    cv2.circle(img, (cx, cy), L(.55 * s), (20, 120, 255), -1); cv2.circle(img, (cx, cy), max(2, L(.25 * s)), (60, 230, 255), -1)
    return [cx - r, cy - r // 2 - 2, cx + r, cy + r // 2 + 2]


def well(img, x, y, s=1.0):
    cx, cy = px(x, y); r = L(1.2 * s)
    cv2.circle(img, (cx, cy), r, GRAY, -1); cv2.circle(img, (cx, cy), r, INK, 2); cv2.circle(img, (cx, cy), L(.6 * s), (200, 120, 30), -1)
    return [cx - r, cy - r, cx + r, cy + r]


def lamp(img, x, y, s=1.0):
    cx, cy = px(x, y)
    cv2.rectangle(img, (cx - max(1, L(.12 * s)), cy), (cx + max(1, L(.12 * s)), cy + L(1.6 * s)), INK, -1)
    cv2.circle(img, (cx, cy), L(.5 * s), YELLOW, -1); cv2.circle(img, (cx, cy), L(.5 * s), INK, 1)
    return [cx - L(.5 * s), cy - L(.5 * s), cx + L(.5 * s), cy + L(1.6 * s)]


def shrine(img, x, y, s=1.0):
    cx, cy = px(x, y); r1, r2 = L(1.3 * s), L(.55 * s)
    pts = np.array([[cx + (r1 if k % 2 == 0 else r2) * math.sin(math.pi * k / 5), cy - (r1 if k % 2 == 0 else r2) * math.cos(math.pi * k / 5)]
                    for k in range(10)], np.int32)
    cv2.fillPoly(img, [pts], PURPLE); cv2.polylines(img, [pts], True, INK, 1)
    return [int(pts[:, 0].min()), int(pts[:, 1].min()), int(pts[:, 0].max()), int(pts[:, 1].max())]


def meadow_mask(cx=45.0, cy=31.0, ax=8.0, ay=4.0):
    m = np.zeros((H_PX, W_PX), np.uint8); cv2.ellipse(m, px(cx, cy), (int(ax / SX), int(ay / SY)), 0, 0, 360, 255, -1)
    return m


def forest_mask():
    m = np.zeros((H_PX, W_PX), np.uint8); cv2.ellipse(m, px(10, 8), (int(7 / SX), int(5 / SY)), 0, 0, 360, 255, -1)
    return m


def to_m(b):
    return [round(b[0] * SX, 3), round(b[1] * SY, 3), round(b[2] * SX, 3), round(b[3] * SY, 3)]


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    rng = np.random.default_rng(7)
    img = np.full((H_PX, W_PX, 3), PAPER, np.uint8)
    T = dict(note="code-drawn synthetic image (not a hand drawing or photo); bboxes in meters [x0, y0, x1, y1]",
             world_size_m=list(WORLD), image_size_px=[W_PX, H_PX], objects=[])
    add = lambda typ, b, **kw: T["objects"].append(dict(type=typ, bbox_m=to_m(b), **kw))
    cv2.rectangle(img, px(27, 0), px(33, 40), BLUE, -1); add("river", [*px(27, 0), *px(33, 40)])
    fm = forest_mask(); img[fm > 0] = GREEN
    for tx, ty in [(6, 6), (10, 5), (14, 7), (8, 10), (12, 10)]:
        c = px(tx, ty); cv2.rectangle(img, (c[0] - 3, c[1]), (c[0] + 3, c[1] + 18), BROWN, -1); cv2.circle(img, c, 14, DARKGREEN, -1)
    ys, xs = np.nonzero(fm); add("forest", [xs.min(), ys.min(), xs.max() + 1, ys.max() + 1], mask="truth_forest.png")
    mm = meadow_mask(); img[mm > 0] = MEADOW
    ys, xs = np.nonzero(mm)
    for _ in range(70):
        k = rng.integers(len(xs)); cv2.circle(img, (int(xs[k]), int(ys[k])), 3, FLOWER1 if rng.random() < .5 else FLOWER2, -1)
    add("meadow", [xs.min(), ys.min(), xs.max() + 1, ys.max() + 1], mask="truth_meadow.png")
    cv2.rectangle(img, px(24, 18.5), px(36, 21.5), TAN, -1); add("bridge", [*px(24, 18.5), *px(36, 21.5)])
    hx, hy = 45, 8
    cv2.rectangle(img, px(hx - 2.5, hy - 1), px(hx + 2.5, hy + 2.5), YELLOW, -1)
    cv2.fillPoly(img, [np.array([px(hx - 2.8, hy - 1), px(hx, hy - 2.5), px(hx + 2.8, hy - 1)], np.int32)], TAN)
    add("house", [*px(hx - 2.8, hy - 2.5), *px(hx + 2.8, hy + 2.5)])
    add("windmill", windmill(img, 40, 13))
    add("tent", tent(img, 21, 27)); add("tent", tent(img, 24.5, 31))
    add("campfire", campfire(img, 22.5, 35.5))
    add("well", well(img, 20, 9))
    for lx, ly in [(22, 16.2), (38, 22.3), (50, 22.3)]:
        add("lamp", lamp(img, lx, ly))
    add("shrine", shrine(img, 56, 12), label="shrine")
    cv2.polylines(img, [np.array([px(3, 20), px(57, 20)], np.int32)], False, RED, 6)
    T["route_m"] = [[3, 20], [57, 20]]
    # legend (bottom-left) with 7 rows in two columns: symbol, then label
    lb = [*px(1, 29.5), *px(19.2, 39.5)]
    cv2.rectangle(img, (lb[0], lb[1]), (lb[2], lb[3]), (255, 255, 255), -1); cv2.rectangle(img, (lb[0], lb[1]), (lb[2], lb[3]), INK, 2)
    cv2.putText(img, "LEGEND", (lb[0] + 8, lb[1] + 20), cv2.FONT_HERSHEY_SIMPLEX, .55, INK, 2)
    rows = [("windmill", windmill), ("tent", tent), ("campfire", campfire), ("well", well), ("lamp", lamp), ("meadow", None), ("shrine", shrine)]
    legend_entries = []
    for i, (name, fn) in enumerate(rows):
        col, row = divmod(i, 4)
        sx_m, sy_m = 2.6 + col * 9.0, 32.6 + row * 1.9
        if fn is None:
            b0, b1 = px(sx_m - 1.0, sy_m - .7), px(sx_m + 1.0, sy_m + .7)
            cv2.rectangle(img, b0, b1, MEADOW, -1); cv2.circle(img, (b0[0] + 8, b0[1] + 6), 3, FLOWER2, -1); cv2.circle(img, (b1[0] - 8, b1[1] - 6), 3, FLOWER1, -1)
            sb = [*b0, *b1]
        else:
            sb = fn(img, sx_m, sy_m - (.5 if name in ("lamp", "windmill") else 0), s=.35 if name == "windmill" else .55)
        cv2.putText(img, name, px(sx_m + 1.8, sy_m + .35), cv2.FONT_HERSHEY_SIMPLEX, .5, INK, 1, cv2.LINE_AA)
        legend_entries.append(dict(label=name, symbol_bbox_px=[int(v) for v in sb]))
    T["legend"] = dict(bbox_px=lb, entries=legend_entries)
    cv2.putText(img, "WORLD: 60 m x 40 m", (640, 730), cv2.FONT_HERSHEY_SIMPLEX, 0.9, INK, 2, cv2.LINE_AA)
    cv2.imwrite(str(OUT / "drawing_vocab.png"), img)
    cv2.imwrite(str(OUT / "truth_meadow.png"), mm); cv2.imwrite(str(OUT / "truth_forest.png"), fm)
    (OUT / "truth.json").write_text(json.dumps(T, indent=2), encoding="utf-8")
    print(len(T["objects"]), "objects")


if __name__ == "__main__":
    main()
