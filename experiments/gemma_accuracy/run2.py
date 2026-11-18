"""Iteration 2 (after run.py): B2 grid + structured geometry (road polyline, bridge endpoints, house/forest boxes),
C2 set-of-marks with cleaner candidates (outlines and red route removed before k-means).

    python -u experiments/gemma_accuracy/run2.py
"""
import json
import math

import cv2
import numpy as np
import requests

import run as r1

B2_PROMPT = """Analyze this overhead outdoor sketch. A labelled gray grid shows coordinates 0..1000 on both axes
(x left->right, y top->bottom; every line is a multiple of 100). Read positions from the grid.
Return ONE JSON object, no markdown:
{
 "dimension_text": "exact written size note",
 "river": {"bbox": [xmin, ymin, xmax, ymax]},
 "bridge": {"end_a": [x, y], "end_b": [x, y], "width": w},
 "houses": [{"bbox": [xmin, ymin, xmax, ymax]}],
 "forest": {"bbox": [xmin, ymin, xmax, ymax]},
 "road": {"centerline": [[x, y], ...], "width": w},
 "red_route": {"points": [[x, y], ...]}
}
bridge end_a/end_b are the centers of the two short ends of the deck. House boxes include the roof.
The road is the thick brown path (not the red line). Give 4-8 centerline points along the road."""


def b2_boxes(p, w, h):
    sx, sy = w / 1000, h / 1000
    S = lambda b: [b[0] * sx, b[1] * sy, b[2] * sx, b[3] * sy]
    out = {}
    if isinstance(p.get("river", {}).get("bbox"), list): out["river"] = [S(p["river"]["bbox"])]
    if isinstance(p.get("forest", {}).get("bbox"), list): out["forest"] = [S(p["forest"]["bbox"])]
    out["house"] = [S(hh["bbox"]) for hh in p.get("houses", []) if isinstance(hh.get("bbox"), list)]
    br = p.get("bridge", {})
    if br.get("end_a") and br.get("end_b"):
        a, b = np.array(br["end_a"]) * [sx, sy], np.array(br["end_b"]) * [sx, sy]
        d = b - a; L = float(np.linalg.norm(d)); wd = float(br.get("width", 40)) * sy
        box = cv2.boxPoints((tuple((a + b) / 2), (L, wd), math.degrees(math.atan2(d[1], d[0]))))
        out["bridge"] = [[*box.min(0), *box.max(0)]]
        out["_bridge_geom"] = dict(length_px=L, yaw_deg=math.degrees(math.atan2(d[1], d[0])), center_px=((a + b) / 2).tolist())
    rd = p.get("road", {})
    if isinstance(rd.get("centerline"), list) and len(rd["centerline"]) >= 2:
        c = np.array(rd["centerline"], float) * [sx, sy]; wd = float(rd.get("width", 24)) * sy / 2
        out["road"] = [[c[:, 0].min() - wd, c[:, 1].min() - wd, c[:, 0].max() + wd, c[:, 1].max() + wd]]
        out["_road_centerline"] = c.tolist()
    return out


def clean_candidates(img, k=8, min_area=900):
    hsv = cv2.cvtColor(img, cv2.COLOR_BGR2HSV)
    dark = hsv[..., 2] < 110                                      # pen outlines
    red = ((hsv[..., 0] < 7) | (hsv[..., 0] > 170)) & (hsv[..., 1] > 140)
    paper = (hsv[..., 1] < 35) & (hsv[..., 2] > 200)
    keep = ~(dark | red | paper)
    lab = cv2.cvtColor(cv2.GaussianBlur(img, (5, 5), 0), cv2.COLOR_BGR2LAB)
    pts = lab[keep].astype(np.float32)
    _, lbl, _ = cv2.kmeans(pts, k, None, (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 30, .5), 3, cv2.KMEANS_PP_CENTERS)
    full = np.full(img.shape[:2], -1, np.int32); full[keep] = lbl.ravel()
    regions = []
    for c in range(k):
        m = cv2.morphologyEx((full == c).astype(np.uint8) * 255, cv2.MORPH_CLOSE, np.ones((9, 9), np.uint8))
        m = cv2.morphologyEx(m, cv2.MORPH_OPEN, np.ones((5, 5), np.uint8))
        n, lab_c, st, _ = cv2.connectedComponentsWithStats(m, 8)
        regions += [(lab_c == i).astype(np.uint8) * 255 for i in range(1, n) if st[i, cv2.CC_STAT_AREA] >= min_area]
    regions.sort(key=lambda r: -int(r.sum()))
    return regions[:24]


def main():
    img = cv2.imread(str(r1.SRC / "drawing.png")); h, w = img.shape[:2]; truth = r1.truth_boxes()
    res = json.loads((r1.A / "results.json").read_text(encoding="utf-8"))
    pb, tb = r1.call(B2_PROMPT, r1.grid_image(img), "B2_grid_structured")
    bx = b2_boxes(pb, w, h); geom = {k: bx.pop(k) for k in list(bx) if k.startswith("_")}
    res["B2_grid_structured"] = dict(wall_s=tb, **r1.score(bx, truth), dimension_text=pb.get("dimension_text"), geometry=geom)
    regs = clean_candidates(img)
    for i, rg in enumerate(regs, 1):
        cv2.imwrite(str(r1.A / f"C2_region_{i:02d}.png"), rg)
    prompt_c = ("This is an overhead outdoor sketch. Numbered pink outlines mark candidate regions. For EVERY number, say what the "
                f"region is. Allowed types: {', '.join(r1.TYPES)}. Several regions can be parts of the same object. "
                'Return JSON only: {"regions": [{"id": 1, "type": "...", "reason": "few words"}], "dimension_text": "exact written size note or empty"}')
    pc, tc = r1.call(prompt_c, r1.marks_image(img, regs), "C2_set_of_marks_clean")
    by = {}
    for rr in pc.get("regions", []):
        i = rr.get("id")
        if isinstance(i, int) and 1 <= i <= len(regs): by.setdefault(rr.get("type"), []).append(regs[i - 1])
    boxes = {}
    for typ, masks in by.items():
        if typ in ("house", "roof"):
            mg = cv2.dilate(np.maximum.reduce(masks), np.ones((15, 15), np.uint8)); n, _, st, _ = cv2.connectedComponentsWithStats(mg, 8)
            boxes.setdefault("house", []).extend([[st[j, 0] + 7, st[j, 1] + 7, st[j, 0] + st[j, 2] - 7, st[j, 1] + st[j, 3] - 7] for j in range(1, n)])
        else:
            key = "forest" if typ in ("forest", "tree") else typ
            ys, xs = np.nonzero(np.maximum.reduce(masks)); boxes.setdefault(key, []).append([xs.min(), ys.min(), xs.max(), ys.max()])
    res["C2_set_of_marks_clean"] = dict(wall_s=tc, candidates=len(regs), **r1.score(boxes, truth), dimension_text=pc.get("dimension_text"),
                                        labels={str(r.get("id")): r.get("type") for r in pc.get("regions", [])})
    requests.post("http://127.0.0.1:11434/api/generate", json=dict(model=r1.MODEL, keep_alive=0), timeout=60)
    (r1.A / "results.json").write_text(json.dumps(res, indent=2, ensure_ascii=False, default=float), encoding="utf-8")
    for k, v in res.items():
        print(k, "mean IoU", v["mean_iou"], v["per_type"], v["wall_s"], "s")
    print("B2 geometry", geom.get("_bridge_geom"))


if __name__ == "__main__":
    main()
