"""Drawing v3 inputs (code-drawn synthetic images, NOT hand drawings or photos) with known truth (R-12, R-13, R-14).

    python experiments/drawing_v3/make_drawings.py

Writes artifacts/drawing_v3_a.png, artifacts/drawing_v3_b.png (1000 x 750 px, world 60 m x 40 m),
artifacts/truth.json (all true geometry in meters) and artifacts/truth_{forest,lake}_{a,b}.png (true region masks).
Palette = apps/sketch_to_world/test_extract.py (BGR). Drawing b differs from a only in:
the river curve shifts 1 m left near the bridge and widens 6 -> 9 m, and house_2 moves 1.5 m down.
"""
import json
import math
from pathlib import Path

import cv2
import numpy as np

OUT = Path(__file__).resolve().parent / "artifacts"
W_PX, H_PX = 1000, 750
WORLD = (60.0, 40.0)
SX, SY = WORLD[0] / W_PX, WORLD[1] / H_PX          # 0.06 m/px, 0.0533 m/px
PAPER, BLUE, GREEN, YELLOW, TAN, BROWN, RED = (235, 244, 250), (240, 150, 40), (60, 200, 110), (60, 220, 250), (130, 190, 250), (60, 110, 175), (40, 20, 230)
INK = (30, 30, 30)
BRIDGE_Y = 31.1


def river_center(y, version):
    """True centerline x (m) at y (m): an S-curve; b shifts 1 m left near the bridge."""
    c = 28 + 7 * math.sin(0.9 * math.pi * (y - 20) / 20)
    return c - 1.0 * math.exp(-((y - BRIDGE_Y) / 6) ** 2) if version == "b" else c


RIVER_WIDTH = dict(a=6.0, b=9.0)          # horizontal channel width (m), the contract's constant width_m
BRIDGE = dict(center=[35.0, BRIDGE_Y], length=14.0, width=3.0)
HOUSES = dict(a=dict(house_1=(46.0, 8.0), house_2=(54.0, 8.0)), b=dict(house_1=(46.0, 8.0), house_2=(54.0, 9.5)))
HOUSE_WALLS, ROOF_H, ROOF_W = (5.0, 3.5), 1.5, 5.6   # walls w x h (m), roof triangle height and base width above the walls
FOREST = [((8.0, 4.5), (6.0, 2.5)), ((4.5, 11.0), (2.5, 7.0))]   # union of two ellipses (center, semi-axes) = concave L
LAKE = [((8.0, 36.0), (4.0, 2.2)), ((13.0, 34.5), (2.5, 3.0))]    # union of two ellipses = kidney shape
ROAD, ROAD_W = [(46.0, 28.5), (50.0, 21.0), (47.0, 13.5)], 1.2
ROUTE = [(2.0, 28.0), (22.0, BRIDGE_Y), (57.0, BRIDGE_Y)]


def px(p):
    return (int(round(p[0] / SX)), int(round(p[1] / SY)))


def ellipses_mask(spec):
    m = np.zeros((H_PX, W_PX), np.uint8)
    for (cx, cy), (ax, ay) in spec:
        cv2.ellipse(m, px((cx, cy)), (int(round(ax / SX)), int(round(ay / SY))), 0, 0, 360, 255, -1)
    return m


def house_bbox(c):
    """Footprint the extractor reports: walls + roof icon bbox (elevation icon, see extract.py)."""
    x, y = c
    top = y - HOUSE_WALLS[1] / 2 - ROOF_H + 0.75   # walls centered 0.75 m below the icon center
    return [x - ROOF_W / 2, top, x + ROOF_W / 2, top + ROOF_H + HOUSE_WALLS[1]]


def draw(version):
    img = np.full((H_PX, W_PX, 3), PAPER, np.uint8)
    w = RIVER_WIDTH[version]
    for yp in range(H_PX):
        c = river_center((yp + 0.5) * SY, version)
        img[yp, int(round((c - w / 2) / SX)):int(round((c + w / 2) / SX))] = BLUE
    img[ellipses_mask(LAKE) > 0] = BLUE
    img[ellipses_mask(FOREST) > 0] = GREEN
    bc, bl, bw = BRIDGE["center"], BRIDGE["length"], BRIDGE["width"]
    cv2.rectangle(img, px((bc[0] - bl / 2, bc[1] - bw / 2)), px((bc[0] + bl / 2, bc[1] + bw / 2)), TAN, -1)
    for c in HOUSES[version].values():
        x0, y0, x1, y1 = house_bbox(c)
        walls_top = y0 + ROOF_H
        cv2.rectangle(img, px((c[0] - HOUSE_WALLS[0] / 2, walls_top)), px((c[0] + HOUSE_WALLS[0] / 2, y1)), YELLOW, -1)
        cv2.fillPoly(img, [np.array([px((x0, walls_top)), px((c[0], y0)), px((x1, walls_top))], np.int32)], TAN)
    cv2.polylines(img, [np.array([px(p) for p in ROAD], np.int32)], False, BROWN, int(round(ROAD_W / ((SX + SY) / 2))))
    cv2.polylines(img, [np.array([px(p) for p in ROUTE], np.int32)], False, RED, 6)
    cv2.putText(img, "WORLD: 60 m x 40 m", (640, 730), cv2.FONT_HERSHEY_SIMPLEX, 0.9, INK, 2, cv2.LINE_AA)
    return img


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    truth = dict(note="code-drawn synthetic images (not hand drawings or photos); geometry in meters, X right, Y down",
                 image_size_px=[W_PX, H_PX], world_size_m=list(WORLD), m_per_px=[SX, SY], versions={})
    for v in ("a", "b"):
        cv2.imwrite(str(OUT / f"drawing_v3_{v}.png"), draw(v))
        cv2.imwrite(str(OUT / f"truth_forest_{v}.png"), ellipses_mask(FOREST))
        cv2.imwrite(str(OUT / f"truth_lake_{v}.png"), ellipses_mask(LAKE))
        ys = [round(i * 0.25, 2) for i in range(int(WORLD[1] / 0.25) + 1)]
        truth["versions"][v] = dict(
            image=f"drawing_v3_{v}.png",
            river=dict(width_m=RIVER_WIDTH[v], centerline_m=[[round(river_center(y, v), 4), y] for y in ys],
                       formula="28 + 7 sin(0.9 pi (y - 20) / 20)" + (" - exp(-((y - 31.1) / 6)^2)" if v == "b" else "")),
            bridge=dict(center_m=BRIDGE["center"], length_m=BRIDGE["length"], width_m=BRIDGE["width"], yaw_deg=0),
            houses={k: dict(center_m=[(house_bbox(c)[0] + house_bbox(c)[2]) / 2, (house_bbox(c)[1] + house_bbox(c)[3]) / 2],
                            bbox_m=[round(q, 3) for q in house_bbox(c)]) for k, c in HOUSES[v].items()},
            forest=dict(ellipses=FOREST, mask=f"truth_forest_{v}.png", area_m2=round(float((ellipses_mask(FOREST) > 0).sum()) * SX * SY, 2)),
            lake=dict(ellipses=LAKE, mask=f"truth_lake_{v}.png", area_m2=round(float((ellipses_mask(LAKE) > 0).sum()) * SX * SY, 2)),
            road=dict(path_m=ROAD, width_m=ROAD_W), route_m=ROUTE)
    (OUT / "truth.json").write_text(json.dumps(truth, indent=2), encoding="utf-8")
    print("wrote", sorted(p.name for p in OUT.glob("drawing_v3_*.png")), "truth.json")


if __name__ == "__main__":
    main()
