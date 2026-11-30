"""Drawing -> validated scene JSON (schema_version 2; 3 only for a curved river or outlines, R-12/R-13).
Specs: .kiro/specs/drawing-to-world/, .kiro/specs/drawing-intelligence-v3/.

Frankenstein split of responsibilities:
  * Gemma (raw record, never edited): object types, descriptions, material suggestions, written scale note.
  * Deterministic CV on the rectified map (this file): every coordinate and size.
  * scripts/kiro_checks.validate_scene: the same contract the Unreal C++ parser enforces.

Supported drawing language (palette of the combined test drawing): blue river crossing the map top to bottom
(straight or curved), blue lake (a blue region that does not reach a map edge), green forest blob,
yellow house (+ tan roof), tan bridge over the river, brown road, red route, round yellow moon (night, R-32).
Anything else is reported as unsupported, never guessed.
"""
import math
import os
import sys

import cv2
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(ROOT, "apps", "route_lab"))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
from photo_path import thin, ordered_line  # noqa: E402  (shared skeleton + ordering)
from route_contract import RouteError  # noqa: E402
from kiro_checks import validate_scene  # noqa: E402
from legend import add_reason, confirmation_reasons, flag  # noqa: E402  (R-19a confirmation rules)
sys.path.append(os.path.join(ROOT, "apps", "world_mcp"))  # appended: local modules win on name clashes
from world_store import BANK_MARGIN_M, bridge_checks, river_half_width, river_x_at, wet_route_segments  # noqa: E402

# HSV bands (OpenCV H 0..179). Measured on the combined drawing; see README for the sample points.
BANDS = {
    "river": ((95, 70, 120), (118, 255, 255)),
    "purple": ((128, 75, 80), (168, 255, 255)),
    "forest": ((33, 40, 120), (70, 255, 255)),
    "house": ((22, 100, 220), (31, 255, 255)),
    "tan": ((11, 60, 230), (22, 160, 255)),      # bridge deck and house roof (H widened after drawing 2: deck H=13)
    "brown": ((9, 80, 140), (17, 180, 234)),     # road, tree trunks, door
}
RED = [((0, 150, 120), (6, 255, 255)), ((170, 150, 120), (179, 255, 255))]
HOUSE_HEIGHT_M = 3.0          # application default; a top-down drawing gives no height
BRIDGE_THICKNESS_M = 0.4
MOON_ROUNDNESS = 0.8          # R-32: convex hull area / enclosing circle area of a drawn moon


class DrawingError(ValueError):
    pass


def band(hsv, name):
    lo, hi = BANDS[name]
    return cv2.inRange(hsv, np.array(lo), np.array(hi))


def red_mask(hsv):
    return cv2.bitwise_or(*[cv2.inRange(hsv, np.array(a), np.array(b)) for a, b in RED])


def components(mask, min_area):
    n, lab, stats, _ = cv2.connectedComponentsWithStats(mask, 8)
    out = [(lab == i).astype(np.uint8) * 255 for i in range(1, n) if stats[i, cv2.CC_STAT_AREA] >= min_area]
    return sorted(out, key=lambda m: -int(m.sum()))


def close(mask, k):
    return cv2.morphologyEx(mask, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (k, k)))


def orange_tent_masks(hsv, legend_bbox=None):
    """Find the orange triangle with a dark central doorway in the camp legend."""
    orange = cv2.inRange(hsv, (7, 185, 235), (25, 255, 255))
    h, w = orange.shape
    tents = []
    for mask in components(close(orange, 5), max(30, round(h * w * .00045))):
        contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        hull = cv2.convexHull(max(contours, key=cv2.contourArea))
        x, y, width, height = cv2.boundingRect(hull)
        if legend_bbox and (legend_bbox[0] <= x + width / 2 <= legend_bbox[2]
                            and legend_bbox[1] <= y + height / 2 <= legend_bbox[3]):
            continue
        triangle = cv2.approxPolyDP(hull, .045 * cv2.arcLength(hull, True), True).reshape(-1, 2)
        if len(triangle) != 3 or not (0.7 * height <= width <= 1.55 * height and width <= .15 * w and height <= .18 * h):
            continue
        apex, base_a, base_b = sorted(triangle, key=lambda point: point[1])
        if not (x + .28 * width <= apex[0] <= x + .72 * width and min(base_a[1], base_b[1]) >= y + .77 * height):
            continue
        doorway = hsv[y + round(.42 * height):y + height, x + round(.34 * width):x + round(.66 * width), 2]
        if doorway.size and np.mean(doorway < 125) >= .16:
            tents.append(cv2.fillConvexPoly(np.zeros_like(mask), hull, 255))
    return tents


def road_ink_masks(hsv, masks):
    """Use measured brown strokes when verified model road masks cover broad non-ink areas."""
    model_roads = masks.get("road", [])
    if not model_roads:
        return []
    model = np.maximum.reduce(model_roads)
    brown = close(band(hsv, "brown"), 7)
    props = [mask for typ in ("house", "stall", "well", "tree", "tent", "bridge", "campfire", "windmill", "watermill")
             for mask in masks.get(typ, [])]
    if props:
        brown &= ~cv2.dilate(np.maximum.reduce(props), np.ones((5, 5), np.uint8))
    recognized = []
    candidate_ink = supported_ink = 0
    for mask in components(brown, max(200, round(brown.size * .0009))):
        area = cv2.countNonZero(mask)
        overlap = cv2.countNonZero(mask & model)
        if overlap >= .27 * area:
            supported_ink += area
        else:
            narrow, long = sorted(cv2.minAreaRect(cv2.findNonZero(mask))[1])
            if long < 2.2 * max(narrow, 1):
                continue
        candidate_ink += area
        recognized.append(mask)
    if supported_ink >= .55 * candidate_ink and cv2.countNonZero(model) > 1.4 * candidate_ink:
        return recognized
    return []


def bbox(mask):
    ys, xs = np.nonzero(mask)
    return [int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1]


def dash_polyline(run, eps_px=8.0):
    """One joined run of fence dashes (uint8 mask) -> polyline in px [(x, y), ...].
    Dash centres are chained nearest-neighbour from an end and simplified (Douglas-Peucker), so a straight
    dashed line gives 2 points and an L-shaped one 3. The end points are moved to the outer edge of the end dashes.
    Fewer than 3 dashes (or one solid stroke): a single least-squares line, as before."""
    n, lab, st, cen = cv2.connectedComponentsWithStats(run, 8)
    cs = [cen[j] for j in range(1, n) if st[j, 4] >= 5]
    ys, xs = np.nonzero(run); pts = np.stack([xs, ys], 1).astype(np.float32)
    if len(cs) < 3:
        vx, vy, x0, y0 = cv2.fitLine(pts, cv2.DIST_L2, 0, .01, .01).ravel()
        proj = (pts[:, 0] - x0) * vx + (pts[:, 1] - y0) * vy; a, b = proj.min(), proj.max()
        return [(x0 + vx * a, y0 + vy * a), (x0 + vx * b, y0 + vy * b)]
    cs = np.array(cs, np.float32); mean = cs.mean(0)
    order = [int(np.argmax(((cs - mean) ** 2).sum(1)))]; left = set(range(len(cs))) - set(order)
    while left:
        last = cs[order[-1]]; nxt = min(left, key=lambda i: float(((cs[i] - last) ** 2).sum())); order.append(nxt); left.remove(nxt)
    chain = cs[order].reshape(-1, 1, 2)
    poly = cv2.approxPolyDP(chain, eps_px, False).reshape(-1, 2).astype(float).tolist()
    for end, inner in ((0, 1), (-1, -2)):  # extend each end to the farthest run pixel along the end segment
        d = np.subtract(poly[end], poly[inner]); d = d / (np.linalg.norm(d) + 1e-9)
        far = float(((pts - np.array(poly[end], np.float32)) @ d.astype(np.float32)).max())
        if far > 0:
            poly[end] = list(np.add(poly[end], d * far))
    return [tuple(p) for p in poly]


def prune(skeleton, steps):
    """Remove skeleton spurs shorter than `steps` px (thick strokes create them). Main ends shrink by `steps` px."""
    sk = skeleton.astype(np.uint8).copy()
    k = np.ones((3, 3), np.float32)
    for _ in range(int(steps)):
        nb = cv2.filter2D(sk, -1, k, borderType=cv2.BORDER_CONSTANT) - sk
        ends = (sk == 1) & (nb <= 1)
        if not ends.any():
            break
        sk[ends] = 0
    return sk.astype(bool)


def road_graph_paths(skeleton):
    """Walk every edge of a road graph once, splitting paths at shared junctions."""
    y, x = np.where(skeleton)
    pixels = set(zip(x.tolist(), y.tolist()))
    adjacent = {}
    for px, py in sorted(pixels):
        neighbors = []
        for dx, dy in ((0, 1), (1, 0), (0, -1), (-1, 0), (1, 1), (1, -1), (-1, 1), (-1, -1)):
            q = (px + dx, py + dy)
            if q in pixels and not (dx and dy and ((px + dx, py) in pixels or (px, py + dy) in pixels)):
                neighbors.append(q)
        adjacent[px, py] = neighbors
    walked = set()
    paths = []
    junctions = [p for p, neighbors in adjacent.items() if len(neighbors) != 2]
    for first in junctions + list(adjacent):   # the second pass also finds closed road loops
        for second in adjacent[first]:
            if (first, second) in walked:
                continue
            path = [first]
            a, b = first, second
            while (a, b) not in walked:
                walked.update(((a, b), (b, a)))
                path.append(b)
                if len(adjacent[b]) != 2:
                    break
                a, b = b, next(p for p in adjacent[b] if p != a)
            paths.append(path)
    return paths


def append_roads(entities, masks, sx, sy, source, warnings, report=None):
    for mask in masks:
        if warnings is not None:
            # Smooth isolated boundary pixels before thinning hand-drawn road strokes.
            filtered = cv2.medianBlur(mask, 3)
            if filtered.any():
                mask = filtered
        skeleton = thin(mask > 0)
        sample_width = np.count_nonzero(mask) / max(int(skeleton.sum()), 1)
        skeleton = prune(skeleton, max(3, sample_width))
        try:
            _, points = ordered_line(skeleton)
            paths = [points]
            network = False
        except RouteError as exc:
            if warnings is None:
                raise DrawingError(f"Road stroke is branched or ambiguous: {exc}") from exc
            paths = road_graph_paths(skeleton)
            network = True
        for points in paths:
            length = sum(math.dist(a, b) for a, b in zip(points, points[1:]))
            if length < max(3, sample_width * .55):
                continue
            approx = cv2.approxPolyDP(np.float32(points).reshape(-1, 1, 2), 2.0, False).reshape(-1, 2)
            if not 2 <= len(approx) <= 200:
                continue
            path = [[round(float(x) * sx, 3), round(float(y) * sy, 3)] for x, y in approx]
            xs, ys = zip(*path)
            span = [max(max(axis) - min(axis), .5) for axis in (xs, ys)]
            width_px = sample_width if network else np.count_nonzero(mask) / max(length, 1)
            width = min(20.0, max(.5, round(width_px * (sx + sy) / 2, 3)))
            ident = f"road_{sum(e['type'] == 'road' for e in entities) + 1}"
            if len(entities) >= 100:
                if warnings is not None:
                    warnings.append("Road paths exceeded the scene's entity limit")
                return
            bounds = (mask.shape[1] * sx, mask.shape[0] * sy)
            center = [round(min(max((min(axis) + max(axis)) / 2, extent / 2), bound - extent / 2), 3)
                      for axis, extent, bound in zip((xs, ys), span, bounds)]
            entities.append(dict(id=ident, type="road", center_m=center + [0.0],
                                 size_m=[round(v, 3) for v in span] + [.04], path_m=path, width_m=width,
                                 material_type="mud", drawing_color="brown", description="",
                                 provenance=dict(geometry=source)))
            if report is not None:
                report[ident] = dict(length_px=round(length, 1), width_px=round(width_px, 2),
                                     path_points=len(path))


CURVE_TOL_M = 1.0   # straight-box approximation error above this -> curved river path_m (schema 3, R-12)


def river_from_spans(spans, h, sx, sy, world_size_m, src, straight_geometry):
    """Per-row blue spans [(y, x0, x1) px] -> (river entity, report).

    Straight approximation (schema 2 entity, unchanged) when its max error is <= CURVE_TOL_M; otherwise a
    schema 3 river: centerline path_m from the per-row centers (median over 15 rows, every 10th row, simplified
    at 0.3 m) with one constant width_m (median row width). `src` prefixes the curved provenance text."""
    W, H = world_size_m
    ys = np.array([y for y, _, _ in spans], float)
    centers = np.array([(a + b) / 2 for _, a, b in spans]); widths = np.array([b - a for _, a, b in spans], float)
    rc, rw = float(np.median(centers)), float(np.median(widths))
    # Rows narrower than 0.9 x the median are partly covered (a tilted deck or a stroke painted over the water):
    # their center is shifted, so they are left out of the straightness test and the centerline.
    keep = widths >= 0.9 * rw
    err_all = float(np.abs(centers - rc).max() + np.abs(widths - rw).max() / 2) * sx
    err_m = round(float(np.abs(centers[keep] - rc).max() + np.abs(widths[keep] - rw).max() / 2) * sx, 2)
    report = dict(rows_measured=len(spans), image_rows=h, center_px=round(rc, 1), width_px=round(rw, 1),
                  center_wiggle_px=[round(float(centers.min() - rc), 1), round(float(centers.max() - rc), 1)],
                  width_range_px=[int(widths.min()), int(widths.max())], width_range_m=[round(float(widths.min()) * sx, 3), round(float(widths.max()) * sx, 3)],
                  rows_partly_covered=int((~keep).sum()), straight_approximation_max_error_all_rows_m=round(err_all, 2),
                  straight_approximation_max_error_m=err_m)
    if err_m <= CURVE_TOL_M:
        return dict(id="river_1", type="river", center_m=[round(rc * sx, 3), H / 2, 0.0], size_m=[round(rw * sx, 3), H, 0.2],
                    material_type="water", drawing_color="blue", description="",
                    provenance=dict(geometry=straight_geometry)), report
    ys, centers = ys[keep], centers[keep]
    smooth = np.array([np.median(centers[max(0, i - 7):i + 8]) for i in range(len(centers))])
    idx = sorted(set(range(0, len(ys), 10)) | {len(ys) - 1})
    eps_px = 0.3 / ((sx + sy) / 2)
    pts = np.stack([smooth[idx], ys[idx]], 1).astype(np.float32).reshape(-1, 1, 2)
    poly = cv2.approxPolyDP(pts, eps_px, False).reshape(-1, 2).astype(float)
    wd = round(rw * sx, 3)
    lo, hi = wd / 2 + 0.05, W - wd / 2 - 0.05
    path = []
    for k, (x, y) in enumerate(poly):
        ym = 0.0 if k == 0 else H if k == len(poly) - 1 else round(float(y) * sy, 3)
        if path and ym <= path[-1][1]:
            continue  # keep y strictly increasing
        path.append([round(min(max(float(x) * sx, lo), hi), 3), ym])
    if path[-1][1] < H:
        path[-1][1] = H
    xs = [p[0] for p in path]
    x0, x1 = min(xs) - wd / 2, max(xs) + wd / 2
    line_x = np.interp(ys * sy, [p[1] for p in path], xs)
    report.update(curved=True, path_points=len(path), polyline_max_error_m=round(float(np.abs(centers * sx - line_x).max()), 3))
    return dict(id="river_1", type="river", center_m=[round((x0 + x1) / 2, 3), H / 2, 0.0], size_m=[round(x1 - x0, 3), H, 0.2],
                path_m=path, width_m=wd, material_type="water", drawing_color="blue", description="",
                provenance=dict(geometry=src + "per-row centerline polyline, constant width (median)")), report


def river_local_span_m(river, y_m):
    """(left, right) river edge in meters at height y_m; same linear rule as world_store.river_x_at (R-12)."""
    path = river.get("path_m")
    if path and len(path) >= 2:
        cx, hw = float(np.interp(y_m, [p[1] for p in path], [p[0] for p in path])), river["width_m"] / 2
    else:
        cx, hw = river["center_m"][0], river["size_m"][0] / 2
    return cx - hw, cx + hw


def crossing_blue_components(hsv):
    """Separate blue edge components from inland lakes."""
    h = hsv.shape[0]
    edge, inland = [], []
    for mask in components(close(band(hsv, "river"), 9), 2000):
        _, top, _, bottom = bbox(mask)
        (edge if top <= .03 * h or bottom >= .97 * h else inland).append(mask)
    return edge, inland


def river_spans(masks, h):
    if not masks:
        return []
    combined = np.maximum.reduce(masks)
    spans = [(y, xs[0], xs[-1] + 1) for y, row in enumerate(combined)
             for xs in [np.flatnonzero(row)] if len(xs) > 10]
    if not spans or spans[0][0] > .05 * h or spans[-1][0] < .95 * h or len(spans) < .35 * h:
        return []
    return spans


def bridge_rectangle(mask, sx, sy):
    """Measure the deck in meters before fitting the rotated rectangle."""
    contour = max(cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)[0], key=cv2.contourArea)
    points = contour.astype(np.float32) * np.float32([sx, sy])
    (x, y), (a, b), yaw = cv2.minAreaRect(points)
    if a < b:
        a, b, yaw = b, a, yaw + 90
    return (x, y), (a, b), (yaw + 90) % 180 - 90


def ink_bridge_masks(hsv, river, world_size_m):
    """Recover a purple deck's printed edges across route ink, without fitting to the route."""
    if river is None:
        return []
    h, w = hsv.shape[:2]
    sx, sy = world_size_m[0] / w, world_size_m[1] / h
    purple = band(hsv, "purple")
    purple[cv2.dilate(red_mask(hsv), np.ones((5, 5), np.uint8)) > 0] = 0
    dark = (hsv[..., 2] < 105).astype(np.uint8) * 255
    decks = []
    for candidate in components(close(purple, 25), 800):
        candidate |= cv2.dilate(candidate, np.ones((5, 5), np.uint8)) & dark
        (x, y), (length, width), _ = bridge_rectangle(candidate, sx, sy)
        left, right = river_local_span_m(river, y)
        if width > 0 and length >= 1.6 * width and left <= x <= right:
            decks.append(candidate)
    return decks


def measured_bridge(mask, index, sx, sy, source, color):
    (x, y), (length, width), yaw = bridge_rectangle(mask, sx, sy)
    return dict(id=f"bridge_{index}", type="bridge", center_m=[round(x, 3), round(y, 3), 0.0],
                size_m=[round(length, 3), round(width, 3), BRIDGE_THICKNESS_M],
                material_type="wood", drawing_color=color, description="",
                **({"yaw_deg": round(yaw, 2)} if abs(yaw) > .5 else {}),
                provenance=dict(geometry=source))


ELLIPSE_IOU_TOL = 0.9   # a region this close to its bbox ellipse is built as that ellipse/disc already (no outline, schema 2)


def outline_from_mask(mask, sx, sy, max_points=64):
    """Largest external contour -> closed polygon in meters (<= max_points, eps from 0.5 m upward), clamped to the world."""
    cnts, _ = cv2.findContours((mask > 0).astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
    if not cnts:
        return None
    cnt = max(cnts, key=cv2.contourArea)
    eps_m, scale = 0.5, (sx + sy) / 2
    while True:
        poly = cv2.approxPolyDP(cnt, eps_m / scale, True).reshape(-1, 2)
        if len(poly) <= max_points:
            break
        eps_m *= 1.25
    if len(poly) < 3:
        return None
    W, H = mask.shape[1] * sx, mask.shape[0] * sy
    return [[round(min(max(float(x) * sx, 0.0), W), 3), round(min(max(float(y) * sy, 0.0), H), 3)] for x, y in poly]


def ellipse_iou(mask):
    """IoU of the mask with the ellipse inscribed in its bbox (the shape Unreal builds without outline_m)."""
    x0, y0, x1, y1 = bbox(mask)
    ell = np.zeros(mask.shape, np.uint8)
    cv2.ellipse(ell, (((x0 + x1) / 2, (y0 + y1) / 2), (x1 - x0, y1 - y0), 0), 255, -1)
    a, b = mask > 0, ell > 0
    return float((a & b).sum()) / max(int((a | b).sum()), 1)


def region_outline(mask, sx, sy):
    """outline_m for a forest/lake mask, or None when the bbox ellipse already fits (IoU >= 0.9) or the mask is
    fragmented (largest contour < 90% of the mask area; the bbox stays the honest footprint). R-13."""
    m = (mask > 0).astype(np.uint8)
    if ellipse_iou(m) >= ELLIPSE_IOU_TOL:
        return None
    n, lab, st, _ = cv2.connectedComponentsWithStats(m, 8)
    if n < 2 or st[1:, cv2.CC_STAT_AREA].max() < 0.9 * m.sum():
        return None
    return outline_from_mask(m, sx, sy)


def scene_schema(ents):
    """Lowest schema that holds the entities: 3 only when a v3 field (river path_m, outline_m) is used."""
    return 3 if any(e.get("outline_m") or (e["type"] == "river" and e.get("path_m")) for e in ents) else 2


def route_mask(hsv):
    """Keep the main red stroke and any other substantial route-length fragments."""
    reds = components(close(red_mask(hsv), 5), 300)
    if not reds:
        return np.zeros(hsv.shape[:2], np.uint8)
    main = reds[0]
    minimum_area = .25 * np.count_nonzero(main)
    fragments = [main]
    for stroke in reds[1:]:
        x0, y0, x1, y1 = bbox(stroke)
        if np.count_nonzero(stroke) >= minimum_area and max((x1 - x0) / main.shape[1], (y1 - y0) / main.shape[0]) >= .18:
            fragments.append(stroke)
    return np.maximum.reduce(fragments)


ROUTE_EDGE_MARGIN_M = 1.5


def route_from_mask(mask, world_size_m):
    """Order the red stroke independently of the other shapes on the drawing."""
    if not mask.any():
        return []
    if cv2.connectedComponents(mask, connectivity=8)[0] > 2:
        raise RouteError("The red route has separate strokes. Connect the red line between the start and the goal.")
    h, w = mask.shape
    sx, sy = world_size_m[0] / w, world_size_m[1] / h
    _, points = ordered_line(thin(mask > 0))
    if points[0][0] > points[-1][0]:
        points = points[::-1]
    simplified = cv2.approxPolyDP(np.float32(points).reshape(-1, 1, 2), 1.5, False).reshape(-1, 2)
    # Sketches often start the red line on the paper border. The Unreal tester cannot be reset within 1 m of the
    # edge (SketchRLComponent "Invalid reset position"), so keep every route point ROUTE_EDGE_MARGIN_M inside.
    W, H = world_size_m
    lo, hi = ROUTE_EDGE_MARGIN_M, np.array([W, H]) - ROUTE_EDGE_MARGIN_M
    return [[round(float(np.clip(x * sx, lo, hi[0])), 3), round(float(np.clip(y * sy, lo, hi[1])), 3)] for x, y in simplified]


def extract(rectified_bgr, world_size_m, *, route_m=None, warnings=None):
    """Return (entities, route_m, report). Coordinates in meters, X right, Y down, per-axis scale."""
    h, w = rectified_bgr.shape[:2]
    sx, sy = world_size_m[0] / w, world_size_m[1] / h
    m = lambda x, y: [round(x * sx, 3), round(y * sy, 3)]
    hsv = cv2.cvtColor(rectified_bgr, cv2.COLOR_BGR2HSV)
    report = dict(image_size_px=[w, h], m_per_px=[sx, sy], objects={}, unsupported=[])
    ents = [dict(id="terrain_1", type="terrain", center_m=[world_size_m[0] / 2, world_size_m[1] / 2, 0.0],
                 size_m=[world_size_m[0], world_size_m[1], 1.0], material_type="grass", drawing_color="paper",
                 description="Ground covering the declared world.", provenance=dict(geometry="declared world size"))]

    edge_masks, lakes = crossing_blue_components(hsv)
    spans = river_spans(edge_masks, h)
    river_e = None
    if spans:
        river_e, report["objects"]["river_1"] = river_from_spans(spans, h, sx, sy, world_size_m, "cv: ",
                                                               "cv: median of per-row blue extents")
        ents.append(river_e)
    elif edge_masks:
        report["water_needs_confirmation"] = True
        report["unsupported"].append("Blue connected to the frame could not be resolved as a full river")

    def on_river(c):
        """Deck x-range overlaps the river's local span at the deck center row (curved rivers: R-12)."""
        if river_e is None:
            return False
        x0, y0, x1, y1 = bbox(c)
        left, right = (v / sx for v in river_local_span_m(river_e, (y0 + y1) / 2 * sy))
        return min(x1, right) - max(x0, left) > 0.5 * min(right - left, x1 - x0)

    # Bridge: tan component crossing the river columns. The red route is painted over it, so red counts as deck.
    # Opening removes the sparse light highlights of the crayon road next to the deck.
    # Close crayon speckle first (drawing 2: only ~61% of deck pixels in band), then open.
    tan = cv2.morphologyEx(close(band(hsv, "tan"), 5), cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (9, 9)))
    # The red route is painted across the deck. Fill it with a vertical-only closing so the deck never grows
    # along its length (a dilated red mask added ~1.2 m of route beyond each end; caught by test_known_geometry).
    tan = cv2.morphologyEx(tan, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_RECT, (3, 31)))
    deck_candidates = components(close(tan, 9), 800)
    # A bridge is a deck that sits on the river. It does NOT have to reach both banks: a too-short bridge is exactly
    # the case the playtest must catch (found by the drawing-B revision run, where the old rule dropped the bridge).
    # The deck is painted over the water, so test the x-range overlap with the river band (not pixel overlap).
    bridges = [c for c in deck_candidates if on_river(c)]
    roofs = [c for c in deck_candidates if not on_river(c)]
    for i, c in enumerate(bridges, 1):
        cnt = max(cv2.findContours(c, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)[0], key=cv2.contourArea)
        (cx, cy), (a, b), ang = cv2.minAreaRect(cnt)
        length, width = (a, b) if a >= b else (b, a)
        if a < b:
            ang += 90
        yaw = ((ang + 90) % 180) - 90
        ents.append(dict(id=f"bridge_{i}", type="bridge", center_m=m(cx, cy) + [0.0],
                         size_m=[round(length * sx, 3), round(width * sy, 3), BRIDGE_THICKNESS_M], material_type="wood",
                         drawing_color="tan", description="", **({"yaw_deg": round(yaw, 2)} if abs(yaw) > 0.5 else {}),
                         provenance=dict(geometry="cv: min-area rectangle of tan deck crossing the river")))
        report["objects"][f"bridge_{i}"] = dict(bbox_px=bbox(c), center_px=[round(cx, 1), round(cy, 1)], length_px=round(length, 1),
                                                width_px=round(width, 1), angle_deg=round(yaw, 2))
    for i, deck in enumerate(ink_bridge_masks(hsv, river_e, world_size_m), len(bridges) + 1):
        ents.append(measured_bridge(deck, i, sx, sy, "cv: measured purple deck", "purple"))
        report["objects"][f"bridge_{i}"] = dict(bbox_px=bbox(deck))

    # R-32 moon: a round yellow blob (convex hull >= MOON_ROUNDNESS x its enclosing circle) is a moon, not a house.
    # A square scores pi/2 ~ 0.64, a disc ~1.0. The moon turns the world to night.
    yellow = components(close(band(hsv, "house"), 7), 800)
    houses = []
    for c in yellow:
        cnt = max(cv2.findContours(c, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)[0], key=cv2.contourArea)
        (_, _), rad = cv2.minEnclosingCircle(cnt)
        roundness = cv2.contourArea(cv2.convexHull(cnt)) / max(math.pi * rad * rad, 1e-6)
        if roundness >= MOON_ROUNDNESS and "theme" not in report:
            report["theme"] = dict(time_of_day="night", theme_provenance=dict(
                rule=f"cv: yellow component with convex hull >= {MOON_ROUNDNESS} x its enclosing circle area is a moon",
                bbox_px=bbox(c), roundness=round(roundness, 3)))
        else:
            houses.append(c)

    # Houses: yellow walls, merged with an adjacent tan roof (the icon is drawn in elevation).
    for i, c in enumerate(houses, 1):
        x0, y0, x1, y1 = bbox(c)
        for r in roofs:
            rx0, ry0, rx1, ry1 = bbox(r)
            if rx1 > x0 - 10 and rx0 < x1 + 10 and ry1 >= y0 - 15 and ry0 < y0:
                x0, y0, x1 = min(x0, rx0), min(y0, ry0), max(x1, rx1)
        ents.append(dict(id=f"house_{i}", type="house", center_m=m((x0 + x1) / 2, (y0 + y1) / 2) + [0.0],
                         size_m=[round((x1 - x0) * sx, 3), round((y1 - y0) * sy, 3), HOUSE_HEIGHT_M], material_type="brick",
                         drawing_color="yellow", description="",
                         provenance=dict(geometry="cv: bbox of yellow walls + roof; footprint from an elevation icon", height="app default 3 m")))
        report["objects"][f"house_{i}"] = dict(bbox_px=[x0, y0, x1, y1])

    # Forest: green blob (canopy + drawn trees merged).
    green = components(close(band(hsv, "forest"), 15), 3000)
    for i, c in enumerate(green, 1):
        x0, y0, x1, y1 = bbox(c)
        crowns = components(cv2.inRange(hsv, np.array((45, 95, 120)), np.array((65, 255, 245))), 300)
        inside = [k for k in crowns if (lambda b: x0 <= b[0] and b[2] <= x1 and y0 <= b[1] and b[3] <= y1)(bbox(k))
                  and k.sum() < 0.25 * c.sum()]  # a flat green blob is not a drawn tree crown
        fe = dict(id=f"forest_{i}", type="forest", center_m=m((x0 + x1) / 2, (y0 + y1) / 2) + [0.0],
                  size_m=[round((x1 - x0) * sx, 3), round((y1 - y0) * sy, 3), 6.0], material_type="grass",
                  drawing_color="green", description="",
                  provenance=dict(geometry="cv: bbox of green region; trees placed by seeded density in Unreal"))
        outline = region_outline(c, sx, sy)
        if outline:
            fe["outline_m"] = outline; fe["provenance"]["outline"] = "cv: contour polygon"
        ents.append(fe)
        report["objects"][f"forest_{i}"] = dict(bbox_px=[x0, y0, x1, y1], area_px=int(c.sum() // 255), drawn_tree_crowns=len(inside),
                                                ellipse_iou=round(ellipse_iou(c), 3), outline_points=len(outline or []))

    # Lakes: blue regions that do not reach a map edge; outline only when the bbox disc does not fit.
    for i, c in enumerate(sorted(lakes, key=lambda q: bbox(q)[0]), 1):
        x0, y0, x1, y1 = bbox(c)
        le = dict(id=f"lake_{i}", type="lake", center_m=m((x0 + x1) / 2, (y0 + y1) / 2) + [0.0],
                  size_m=[round((x1 - x0) * sx, 3), round((y1 - y0) * sy, 3), 0.2], material_type="water", drawing_color="blue",
                  description="", provenance=dict(geometry="cv: bbox of a blue region that does not reach a map edge"))
        outline = region_outline(c, sx, sy)
        if outline:
            le["outline_m"] = outline; le["provenance"]["outline"] = "cv: contour polygon"
        ents.append(le)
        report["objects"][f"lake_{i}"] = dict(bbox_px=[x0, y0, x1, y1], area_px=int(c.sum() // 255), ellipse_iou=round(ellipse_iou(c), 3),
                                              outline_points=len(outline or []))

    # Road: largest brown stroke outside houses/forests -> skeleton centerline + mean width.
    brown = band(hsv, "brown")
    for e in ents:
        if e["type"] in ("house", "forest", "bridge"):
            b = report["objects"][e["id"]]["bbox_px"]
            brown[max(0, b[1] - 3):b[3] + 3, max(0, b[0] - 3):b[2] + 3] = 0
    roads = components(close(brown, 7), 1500)
    append_roads(ents, roads[:1] if warnings is None else roads, sx, sy,
                 "cv: skeleton centerline of brown stroke, width = area / length", warnings, report["objects"])
    if warnings is None and len(roads) > 1:
        report["unsupported"].append(f"{len(roads) - 1} extra brown region(s) ignored")

    if route_m is None:
        route_m = route_from_mask(route_mask(hsv), world_size_m)
    if route_m:
        report["route"] = dict(points=len(route_m), length_m=round(sum(math.dist(a, b) for a, b in zip(route_m, route_m[1:])), 2))
    return ents, route_m, report


def merge_semantics(entities, model_objects):
    """Attach Gemma's description / material suggestion by type order. Raw model record stays separate."""
    by_type = {}
    for o in model_objects:
        by_type.setdefault(o["type"], []).append(o)
    for e in entities:
        cand = by_type.get(e["type"], [])
        idx = int(e["id"].rsplit("_", 1)[1]) - 1
        if idx < len(cand):
            o = cand[idx]
            e["description"] = o.get("description", "")
            e["provenance"]["description"] = "gemma4:12b (raw record in experiment artifacts)"
            e["provenance"]["model_material_suggestion"] = o.get("material_key")
            e["provenance"]["model_color_hex"] = o.get("color_hex")
    return entities


def flag_cv(ents, report):
    """needs_confirmation / confirmation_reason on CV entities (R-19a): tiny regions, green areas without drawn trees."""
    w, h = report["image_size_px"]
    for e in ents:
        o = report["objects"].get(e["id"], {})
        flag(e, [] if e["type"] == "terrain" else confirmation_reasons(e, o.get("area_px"), w * h, drawn_trees=o.get("drawn_tree_crowns")))
    return ents


def flag_hybrid(ents, masks, shape, world_size_m, sources=None):
    """needs_confirmation / confirmation_reason on hybrid entities (R-19a). `sources` = {type: [source per mask]} from
    hybrid.py's final_sources.json (proposed type, Gemma's type); masks are tied to an entity by centroid in its bbox."""
    h, w = shape[:2]; sx, sy = world_size_m[0] / w, world_size_m[1] / h
    for e in ents:
        if e["type"] == "terrain":
            flag(e, []); continue
        x0, y0 = (e["center_m"][0] - e["size_m"][0] / 2) / sx - 2, (e["center_m"][1] - e["size_m"][1] / 2) / sy - 2
        x1, y1 = (e["center_m"][0] + e["size_m"][0] / 2) / sx + 2, (e["center_m"][1] + e["size_m"][1] / 2) / sy + 2
        hit = lambda mk: (lambda c: x0 <= c[0] <= x1 and y0 <= c[1] <= y1)(np.argwhere(mk > 0).mean(0)[::-1]) if mk.any() else False
        types = [e["type"]] + (["tree"] if e["type"] == "forest" else [])
        inside = [(t, i, mk) for t in types for i, mk in enumerate(masks.get(t, [])) if hit(mk)]
        area = sum(int((mk > 0).sum()) for t, _, mk in inside if t == e["type"]) or None
        srcs = [(sources or {}).get(t, [None] * (i + 1))[i] for t, i, _ in inside]
        src = next((s for s in srcs if s and s.get("gemma_type") and s.get("proposed") and s["gemma_type"] != str(s["proposed"]).rstrip("?")), None)
        flag(e, confirmation_reasons(e, area, h * w, src, drawn_trees=len(e.get("tree_points_m", [])) if e["type"] == "forest" else None))
    return ents


def flag_bridge_ends(ents):
    """R-20: flag a bridge whose west or east end lies less than BANK_MARGIN_M over land (world_store.bridge_checks).
    The bridge is never lengthened here; the proposal waits for the user's choice."""
    by_id = {e["id"]: e for e in ents}
    for c in bridge_checks(ents):
        if not c["deck_across_river"]:  # deck runs along the river: no length proposal, the user has to confirm it
            e = by_id[c["bridge"]]
            add_reason(e, f"bridge_not_across_river: deck yaw {e.get('yaw_deg') or 0.0} deg runs along {c['river']}; "
                          f"no length proposal")
            continue
        if not c["end_short_of_bank"]:
            continue
        e = by_id[c["bridge"]]
        w, east, p = c["west_end_over_land_m"], c["east_end_over_land_m"], c["proposed_length_m"]
        add_reason(e, f"bridge_end_short_of_bank: west end {w} m, east end {east} m over land "
                      f"(margin {BANK_MARGIN_M} m); extend to reach both banks: {p} m")
        e.setdefault("provenance", {})["bridge_end_check"] = dict(
            west_end_over_land_m=w, east_end_over_land_m=east,
            min_length_to_reach_both_banks_m=c["min_length_to_reach_both_banks_m"],
            bank_margin_m=c["bank_margin_m"], proposed_length_m=p, river=c["river"])
    return ents


def build_scene(rectified_bgr, world_size_m, scale_source, model_objects=(), original_prompt="", source=None,
                *, route_m=None, warnings=None):
    ents, route, report = extract(rectified_bgr, world_size_m, route_m=route_m, warnings=warnings)
    merge_semantics(ents, list(model_objects))
    flag_cv(ents, report)
    flag_bridge_ends(ents)
    scene = dict(schema_version=scene_schema(ents), scene_revision=1, base_revision=0, units="meters", world_size_m=list(world_size_m),
                 image_mapping=dict(image_size_px=report["image_size_px"], origin="top_left", image_x_to_world="X",
                                    image_y_to_world="Y", height_axis="Z", preserve_aspect_ratio=False),
                 scale_source=scale_source, original_prompt=original_prompt, source_image=source or {},
                 description="Generated from a drawing: CV geometry, model semantics.", entities=ents, route_m=route)
    if "theme" in report:  # R-32: a drawn moon
        scene.update(report["theme"])
    if report.get("water_needs_confirmation"):
        scene["water_needs_confirmation"] = True
    err = validate_scene(scene)
    if err:
        raise DrawingError(f"Generated scene violates the contract: {err}")
    return scene, report

def entities_from_masks(masks, world_size_m, shape, sources=None, *, warnings=None, rectified_bgr=None, scene_notes=None,
                        legend_bbox=None):
    """Hybrid path: verified masks per type -> entities in meters.
    Same geometry rules as extract(); tree masks become forest tree_points_m (trees where they were drawn).
    Every entity gets needs_confirmation / confirmation_reason (flag_hybrid, R-19a)."""
    h, w = shape[:2]; sx, sy = world_size_m[0] / w, world_size_m[1] / h
    m = lambda x, y: [round(float(x) * sx, 3), round(float(y) * sy, 3)]
    ents = [dict(id="terrain_1", type="terrain", center_m=[world_size_m[0] / 2, world_size_m[1] / 2, 0.0],
                 size_m=[world_size_m[0], world_size_m[1], 1.0], material_type="grass", drawing_color="paper",
                 description="Ground covering the declared world.", provenance=dict(geometry="declared world size"))]
    src = "hybrid: SAM 3.1 / CV candidate, verified by Gemma"
    model_rivers = masks.get("river", [])
    edge_candidates = [mk for mk in model_rivers if bbox(mk)[1] <= .05 * h or bbox(mk)[3] >= .95 * h]
    model_spans = river_spans(edge_candidates, h)
    river_source, spans = src, model_spans
    hsv = cv2.cvtColor(rectified_bgr, cv2.COLOR_BGR2HSV) if rectified_bgr is not None else None
    if hsv is not None:
        color_edges, _ = crossing_blue_components(hsv)
        fallback = river_spans(color_edges, h)
        if not model_spans and fallback:
            river_source, spans = "cv: blue edge components", fallback
            if warnings is not None:
                warnings.append("The blue river fill supplied the geometry after model-mask validation")
        elif not model_spans and (color_edges or model_rivers):
            if scene_notes is not None:
                scene_notes["water_needs_confirmation"] = True
            if warnings is not None:
                warnings.append("Water candidates did not form a full river; confirm the dry scene")
    elif model_rivers and not model_spans:
        raise DrawingError("Verified river does not cross the map top to bottom")
    source_by_type = sources or {}
    tent_ink = []
    if hsv is not None and warnings is not None:
        masks = dict(masks)
        reserved = [candidate for typ in ("house", "stall", "tent", "campfire") for candidate in masks.get(typ, [])]
        tent_ink = [tent for tent in orange_tent_masks(hsv, legend_bbox)
                    if all(cv2.countNonZero(tent & candidate) < .4 * cv2.countNonZero(tent) for candidate in reserved)]
        if tent_ink:
            source_by_type = dict(source_by_type)
            verified = masks.get("tent", [])
            masks["tent"] = verified + tent_ink
            source_by_type["tent"] = source_by_type.get("tent", [None] * len(verified)) + [None] * len(tent_ink)
            hills = masks.get("hill", [])
            remaining = [(i, hill) for i, hill in enumerate(hills) if all(
                cv2.countNonZero(hill & tent) < .60 * min(cv2.countNonZero(hill), cv2.countNonZero(tent)) for tent in tent_ink)]
            masks["hill"] = [hill for _, hill in remaining]
            hill_sources = source_by_type.get("hill", [None] * len(hills))
            source_by_type["hill"] = [hill_sources[i] for i, _ in remaining]
            warnings.append(f"Found {len(tent_ink)} orange tent symbol(s) with dark entrances; confirm their type")
    river = None
    if spans:
        river = river_from_spans(spans, h, sx, sy, world_size_m, river_source + "; ",
                                 river_source + "; median per-row extents")[0]
        ents.append(river)
    detected = []
    blue_ink = band(hsv, "river") if hsv is not None and river else None
    for i, mk in enumerate(masks.get("bridge", []), 1):
        deck = measured_bridge(mk, i, sx, sy, src + "; min-area rectangle", "tan")
        along_channel = abs(math.cos(math.radians(deck.get("yaw_deg", 0)))) < .35
        if blue_ink is not None and along_channel and np.count_nonzero(mk & blue_ink) > .85 * np.count_nonzero(mk):
            if warnings is not None:
                warnings.append("Ignored a bridge candidate that follows the blue river ink")
            continue
        detected.append((mk, deck))
    if river is not None and hsv is not None:
        ink_decks = []
        for ink in ink_bridge_masks(hsv, river, world_size_m):
            deck = measured_bridge(ink, 1, sx, sy, "cv: measured purple deck", "purple")
            area = np.count_nonzero(ink)
            detected = [(mask, model) for mask, model in detected
                        if np.count_nonzero(ink & mask) < .12 * area
                        and math.dist(model["center_m"], deck["center_m"]) > max(4, deck["size_m"][0])]
            ink_decks.append((ink, deck))
        if ink_decks:
            def has_wet_axis(deck):
                x, y = deck["center_m"][:2]
                if abs(x - river_x_at(river, y)) <= river_half_width(river):
                    return True
                yaw = math.radians(deck.get("yaw_deg", 0))
                dx, dy = (deck["size_m"][0] / 2 * direction for direction in (math.cos(yaw), math.sin(yaw)))
                parts = wet_route_segments(river, [[x - dx, y - dy], [x + dx, y + dy]])
                return sum(stop - start for group in parts for start, stop, _, _ in group) > .15 * deck["size_m"][0]

            detected = [(mask, deck) for mask, deck in detected if has_wet_axis(deck)]
        detected.extend(ink_decks)
        detected.sort(key=lambda pair: (pair[1]["center_m"][1], pair[1]["center_m"][0]))
    detected_decks = [deck for _, deck in detected]
    for i, deck in enumerate(detected_decks, 1):
        deck["id"] = f"bridge_{i}"
    ents.extend(detected_decks)
    for i, mk in enumerate(sorted(masks.get("house", []), key=lambda q: bbox(q)[1]), 1):
        x0, y0, x1, y1 = bbox(mk)
        ents.append(dict(id=f"house_{i}", type="house", center_m=m((x0 + x1) / 2, (y0 + y1) / 2) + [0.0],
                         size_m=[round((x1 - x0) * sx, 3), round((y1 - y0) * sy, 3), HOUSE_HEIGHT_M], material_type="brick", drawing_color="yellow",
                         description="", provenance=dict(geometry=src + "; mask bbox incl. roof", height="app default 3 m")))
    trees = masks.get("tree", []); forest = masks.get("forest", [])
    if trees or forest:
        allm = np.maximum.reduce(trees + forest); x0, y0, x1, y1 = bbox(allm)
        big = [t for t in trees if t.sum() / 255 < 0.25 * allm.sum() / 255]  # single trees, not the whole forest
        pts = [m(*np.argwhere(t > 0).mean(0)[::-1]) for t in big]
        e = dict(id="forest_1", type="forest", center_m=m((x0 + x1) / 2, (y0 + y1) / 2) + [0.0],
                 size_m=[round((x1 - x0) * sx, 3), round((y1 - y0) * sy, 3), 6.0], material_type="grass", drawing_color="green",
                 description="", provenance=dict(geometry=src + "; union of forest + tree masks"))
        if pts:
            e["tree_points_m"] = pts; e["provenance"]["trees"] = f"{len(pts)} drawn trees placed at their mask centers"
        outline = region_outline(allm, sx, sy)
        if outline:
            e["outline_m"] = outline; e["provenance"]["outline"] = src + "; contour polygon of the union mask"
        ents.append(e)
    simple = {
        "rock": ("stone", 1.6), "lake": ("water", 0.2), "tower": ("stone", 7.0), "hill": ("grass", None),
        "meadow": ("grass", 0.08), "field": ("mud", 0.08), "sand": ("mud", 0.08),
        "windmill": ("wood", 6.0), "watermill": ("wood", 4.0), "well": ("stone", 1.7),
        "campfire": ("wood", 0.65), "tent": ("wood", 2.2), "lamp": ("wood", 2.5), "stall": ("wood", 2.6),
    }
    for typ, (mat, height) in simple.items():
        candidates = masks.get(typ, [])
        if typ in ("windmill", "watermill", "well", "campfire", "tent", "lamp", "stall"):
            contained = []
            for mk in sorted(candidates, key=np.count_nonzero, reverse=True):
                if not any(np.count_nonzero(parent & mk) >= .85 * np.count_nonzero(mk) for parent in contained):
                    contained.append(mk)
            candidates = contained
        for i, mk in enumerate(sorted(candidates, key=lambda q: bbox(q)[0]), 1):
            x0, y0, x1, y1 = bbox(mk); sxm, sym = round((x1 - x0) * sx, 3), round((y1 - y0) * sy, 3)
            hgt = height if height is not None else round(min(3.0, 0.3 * min(sxm, sym)), 2)
            se = dict(id=f"{typ}_{i}", type=typ, center_m=m((x0 + x1) / 2, (y0 + y1) / 2) + [0.0], size_m=[sxm, sym, hgt],
                      material_type=mat, drawing_color="", description="",
                      provenance=dict(geometry=src + "; mask bbox", **({"height": "app default"} if typ != "hill" else {"height": "0.3 x footprint (app rule)"})))
            if typ == "tent" and any(mk is candidate for candidate in tent_ink):
                se["drawing_color"] = "orange"
                se["provenance"]["geometry"] = "cv: orange triangle with dark entrance"
            outline = region_outline(mk, sx, sy) if typ in ("lake", "meadow", "field", "sand") else None
            if outline:
                se["outline_m"] = outline; se["provenance"]["outline"] = src + "; contour polygon"
            if typ == "stall" and hsv is not None and x1 > x0 and y1 > y0:
                row = slice(y0, y0 + max(2, round(.46 * (y1 - y0))))
                color = hsv[row, x0:x1]
                visible = mk[row, x0:x1] > 0
                shade, saturation, _ = cv2.split(color)
                green = np.count_nonzero(visible & (shade >= 29) & (shade <= 98) & (saturation >= 24))
                red = np.count_nonzero(visible & ((shade <= 9) | (shade >= 169)) & (saturation >= 33))
                if max(green, red) >= .045 * max(1, np.count_nonzero(visible)) and max(green, red) >= 1.22 * min(green, red):
                    se["variant"] = "green_awning" if green > red else "red_awning"
                    se["provenance"]["awning_color"] = se["variant"]
            ents.append(se)
    fid = 0
    for mk in masks.get("fence", [])[:4]:
        # Dashed lines: join dashes into runs; per run, order the dash centres along the line and simplify to a polyline
        # (a straight run gives 2 points, an L-shaped fence 3).
        joined = cv2.dilate(mk, np.ones((25, 25), np.uint8))
        n, lab, st, _ = cv2.connectedComponentsWithStats(joined, 8)
        for j in range(1, n):
            run = ((lab == j) & (mk > 0)).astype(np.uint8)
            if run.sum() < 30:
                continue
            path_px = dash_polyline(run)
            path = [m(x, y) for x, y in path_px]; xs_m, ys_m = [q[0] for q in path], [q[1] for q in path]
            same = lambda e: e["type"] == "fence" and min(np.hypot(*np.subtract(e["path_m"][0], path[0])) + np.hypot(*np.subtract(e["path_m"][-1], path[-1])),
                                                          np.hypot(*np.subtract(e["path_m"][0], path[-1])) + np.hypot(*np.subtract(e["path_m"][-1], path[0]))) < 3.0
            if any(same(e) for e in ents):
                continue  # the same dashed line found by two candidates
            fid += 1
            ents.append(dict(id=f"fence_{fid}", type="fence", center_m=[round((min(xs_m) + max(xs_m)) / 2, 3), round((min(ys_m) + max(ys_m)) / 2, 3), 0.0],
                             size_m=[round(max(max(xs_m) - min(xs_m), .3), 3), round(max(max(ys_m) - min(ys_m), .3), 3), 1.0], path_m=path,
                             material_type="wood", drawing_color="gray", description="", provenance=dict(geometry=src + "; dashes joined, line fit")))
    # Collinear fence pieces split by a road or a gap (< 4 m) are one fence.
    fences = [e for e in ents if e["type"] == "fence"]
    merged = True
    while merged:
        merged = False
        for a in fences:
            for b in fences:
                if a is b: continue
                # orient both so that a ends and b starts at the closest pair of end points; compare the end segments
                ends = [(i, j, np.hypot(*np.subtract(a["path_m"][i], b["path_m"][j]))) for i in (0, -1) for j in (0, -1)]
                i, j, gap = min(ends, key=lambda q: q[2])
                pa = a["path_m"][::-1] if i == 0 else list(a["path_m"]); pb = b["path_m"][::-1] if j == -1 else list(b["path_m"])
                da = np.subtract(pa[-1], pa[-2]); db = np.subtract(pb[1], pb[0])
                cosang = abs(np.dot(da, db)) / (np.linalg.norm(da) * np.linalg.norm(db) + 1e-9)
                if cosang > .98 and gap < 4.0:
                    pts = pa[:-1] + pb[1:]  # the two facing end points lie on the same straight line; drop them
                    a["path_m"] = pts; xs, ys = [q[0] for q in pts], [q[1] for q in pts]
                    a["center_m"] = [round((min(xs) + max(xs)) / 2, 3), round((min(ys) + max(ys)) / 2, 3), 0.0]
                    a["size_m"] = [round(max(max(xs) - min(xs), .3), 3), round(max(max(ys) - min(ys), .3), 3), 1.0]
                    a["provenance"]["geometry"] += "; collinear pieces merged"
                    fences.remove(b); ents.remove(b); merged = True; break
            if merged: break
    for k, e in enumerate([e for e in ents if e["type"] == "fence"], 1):
        e["id"] = f"fence_{k}"
    roads = masks.get("road", [])
    road_src = src
    if warnings is not None and roads:
        ink_roads = road_ink_masks(hsv, masks) if hsv is not None else []
        if ink_roads:
            roads = ink_roads
            road_src = "cv: brown ink corroborated by the model road masks"
        else:
            roads = components(np.maximum.reduce(roads), 200)
    append_roads(ents, roads[:1] if warnings is None else roads, sx, sy, road_src + "; skeleton centerline", warnings)
    ents = flag_hybrid(ents, masks, shape, world_size_m, source_by_type)
    if tent_ink:
        for e in ents:
            if e["type"] == "tent" and e["drawing_color"] == "orange":
                add_reason(e, "orange tent symbol recovered from the drawing; confirm its type and position")
    return flag_bridge_ends(ents)
