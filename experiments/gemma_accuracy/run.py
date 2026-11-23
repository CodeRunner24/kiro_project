"""How to make Gemma's answers spatially accurate? Three prompting methods on the code-drawn map with known truth.

A  baseline: same prompt as the combined experiment (raw boxes)
B  grid: same prompt, image with a labelled 0..1000 coordinate grid drawn on it
C  set-of-marks: palette-free candidate regions (k-means colour clusters) are numbered on the image;
   Gemma only names each number. Geometry comes from the region mask.

    python -u experiments/gemma_accuracy/run.py
Raw requests/responses saved unchanged in artifacts/. Model unloaded at the end.
"""
import base64
import json
import time
from pathlib import Path

import cv2
import numpy as np
import requests

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
A = HERE / "artifacts"
SRC = ROOT / "experiments/report_drawing_2/artifacts"
MODEL = "gemma4:12b"
BASE_PROMPT = (ROOT / "experiments/combined_scene_route/artifacts/prompt.txt").read_text(encoding="utf-8")
TYPES = ["river", "bridge", "house", "roof", "forest", "tree", "road", "red_route", "text", "paper", "other"]


def call(prompt, img, tag):
    body = dict(model=MODEL, think=False, stream=True, format="json", keep_alive="5m",
                options=dict(temperature=0, seed=42, num_ctx=8192, num_predict=2600),
                messages=[dict(role="user", content=prompt, images=[base64.b64encode(cv2.imencode(".png", img)[1]).decode()])])
    t = time.perf_counter(); content = ""; last = {}
    with requests.post("http://127.0.0.1:11434/api/chat", json=body, stream=True, timeout=(10, 600)) as r:
        r.raise_for_status()
        for line in r.iter_lines():
            if line:
                last = json.loads(line); content += last.get("message", {}).get("content", "")
    wall = round(time.perf_counter() - t, 2)
    (A / f"{tag}.prompt.txt").write_text(prompt, encoding="utf-8")
    cv2.imwrite(str(A / f"{tag}.input.png"), img)
    (A / f"{tag}.raw.json").write_text(json.dumps(dict(content=content, done_reason=last.get("done_reason"), wall_s=wall,
                                                        eval_count=last.get("eval_count")), indent=2, ensure_ascii=False), encoding="utf-8")
    return json.loads(content), wall


def truth_boxes():
    t = json.loads((SRC / "truth.json").read_text())
    b = t["bridge"]; box = cv2.boxPoints((tuple(b["center_px"]), (b["length_px"], b["width_px"]), b["yaw_deg"]))
    houses = []
    for k in ("house_1", "house_2"):
        x0, y0, x1, y1 = t[k]["walls_px"]; houses.append([x0 - 12, y0 - 55, x1 + 12, y1])  # include roof
    road = np.array(t["road"]["path_px"]); w = t["road"]["width_px"] / 2
    fc, fs = t["forest"]["center_px"], t["forest"]["size_px"]
    return dict(river=[[357, 0, 503, 750]], bridge=[[*box.min(0), *box.max(0)]], house=houses,
                forest=[[fc[0] - fs[0] / 2, fc[1] - fs[1] / 2, fc[0] + fs[0] / 2, fc[1] + fs[1] / 2]],
                road=[[road[:, 0].min() - w, road[:, 1].min() - w, road[:, 0].max() + w, road[:, 1].max() + w]])


def iou(a, b):
    ix = max(0, min(a[2], b[2]) - max(a[0], b[0])); iy = max(0, min(a[3], b[3]) - max(a[1], b[1]))
    u = (a[2] - a[0]) * (a[3] - a[1]) + (b[2] - b[0]) * (b[3] - b[1]) - ix * iy
    return ix * iy / u if u > 0 else 0.0


def score(pred_by_type, truth):
    """Best-match IoU per true object; missing objects score 0."""
    out = {}
    for typ, boxes in truth.items():
        preds = list(pred_by_type.get(typ, []))
        vals = []
        for tb in boxes:
            best = max(preds, key=lambda p: iou(p, tb), default=None)
            vals.append(round(iou(best, tb), 3) if best else 0.0)
            if best:
                preds.remove(best)
        out[typ] = vals
    flat = [v for vs in out.values() for v in vs]
    return dict(per_type=out, mean_iou=round(float(np.mean(flat)), 3))


def model_boxes(parsed, w, h):
    res = {}
    for o in parsed.get("objects", []):
        b = o.get("bbox")
        if isinstance(b, list) and len(b) == 4 and all(isinstance(v, (int, float)) for v in b):
            res.setdefault(o.get("type"), []).append([b[0] / 1000 * w, b[1] / 1000 * h, b[2] / 1000 * w, b[3] / 1000 * h])
    return res


def grid_image(img):
    g = img.copy(); h, w = g.shape[:2]
    for i in range(0, 1001, 100):
        x, y = int(i / 1000 * (w - 1)), int(i / 1000 * (h - 1))
        cv2.line(g, (x, 0), (x, h), (150, 150, 150), 1); cv2.line(g, (0, y), (w, y), (150, 150, 150), 1)
        cv2.putText(g, str(i), (x + 2, 14), cv2.FONT_HERSHEY_SIMPLEX, .45, (60, 60, 200), 1)
        cv2.putText(g, str(i), (2, y - 3 if i else 28), cv2.FONT_HERSHEY_SIMPLEX, .45, (60, 60, 200), 1)
    return g


def candidates(img, k=9, min_area=900):
    """Palette-free regions: k-means in Lab, connected components per cluster (no hand-tuned colour bands)."""
    lab = cv2.cvtColor(cv2.GaussianBlur(img, (5, 5), 0), cv2.COLOR_BGR2LAB).reshape(-1, 3).astype(np.float32)
    _, lab_k, centers = cv2.kmeans(lab, k, None, (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 30, .5), 3, cv2.KMEANS_PP_CENTERS)
    lab_k = lab_k.reshape(img.shape[:2]); regions = []
    for c in range(k):
        m = cv2.morphologyEx((lab_k == c).astype(np.uint8) * 255, cv2.MORPH_CLOSE, np.ones((7, 7), np.uint8))
        n, lab_c, st, _ = cv2.connectedComponentsWithStats(m, 8)
        for i in range(1, n):
            if st[i, cv2.CC_STAT_AREA] >= min_area and st[i, cv2.CC_STAT_AREA] < 0.5 * m.size:
                regions.append((lab_c == i).astype(np.uint8) * 255)
    regions.sort(key=lambda r: -int(r.sum()))
    return regions[:24]


def marks_image(img, regions):
    m = img.copy()
    for i, r in enumerate(regions, 1):
        cnts, _ = cv2.findContours(r, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        cv2.drawContours(m, cnts, -1, (255, 0, 160), 2)
        ys, xs = np.nonzero(r); d = cv2.distanceTransform(r, cv2.DIST_L2, 5); y, x = np.unravel_index(d.argmax(), d.shape)
        cv2.circle(m, (x, y), 13, (255, 255, 255), -1); cv2.circle(m, (x, y), 13, (255, 0, 160), 2)
        cv2.putText(m, str(i), (x - (9 if i > 9 else 5), y + 5), cv2.FONT_HERSHEY_SIMPLEX, .5, (0, 0, 0), 2)
    return m


def main():
    A.mkdir(parents=True, exist_ok=True)
    img = cv2.imread(str(SRC / "drawing.png")); h, w = img.shape[:2]; truth = truth_boxes()
    results = {}
    # A: baseline (re-run with identical settings for a fair timing/answer)
    pa, ta = call(BASE_PROMPT, img, "A_baseline")
    results["A_baseline"] = dict(wall_s=ta, **score(model_boxes(pa, w, h), truth), dimension_text=pa.get("dimension_text"))
    # B: coordinate grid drawn on the image
    pb, tb = call(BASE_PROMPT + "\nThe image has a labelled grid: every gray line is a multiple of 100 in the same 0..1000 "
                  "coordinates you must return (x left->right, y top->bottom). Use the grid lines to read exact box edges.", grid_image(img), "B_grid")
    results["B_grid"] = dict(wall_s=tb, **score(model_boxes(pb, w, h), truth), dimension_text=pb.get("dimension_text"))
    # C: set-of-marks labelling
    regs = candidates(img)
    for i, r in enumerate(regs, 1):
        cv2.imwrite(str(A / f"C_region_{i:02d}.png"), r)
    prompt_c = ("This is an overhead outdoor sketch. Numbered pink outlines mark candidate regions. For EVERY number, say what the "
                f"region is. Allowed types: {', '.join(TYPES)}. Several regions can be parts of the same object. "
                'Return JSON only: {"regions": [{"id": 1, "type": "...", "reason": "few words"}], '
                '"dimension_text": "exact written size note or empty"}')
    pc, tc = call(prompt_c, marks_image(img, regs), "C_set_of_marks")
    by_type = {}
    for rr in pc.get("regions", []):
        i = rr.get("id")
        if isinstance(i, int) and 1 <= i <= len(regs):
            by_type.setdefault(rr.get("type"), []).append(regs[i - 1])
    boxes = {}
    for typ, masks in by_type.items():
        if typ in ("house", "roof"):   # roof + walls are one house: merge touching parts
            merged = np.maximum.reduce(masks); merged = cv2.dilate(merged, np.ones((15, 15), np.uint8))
            n, lab, st, _ = cv2.connectedComponentsWithStats(merged, 8)
            boxes.setdefault("house", []).extend([[st[j, 0], st[j, 1], st[j, 0] + st[j, 2], st[j, 1] + st[j, 3]] for j in range(1, n)])
        elif typ in ("forest", "tree"):
            ys, xs = np.nonzero(np.maximum.reduce(masks)); boxes.setdefault("forest", []).append([xs.min(), ys.min(), xs.max(), ys.max()])
        else:
            for mk in ([np.maximum.reduce(masks)] if typ in ("river", "road", "bridge") else masks):
                ys, xs = np.nonzero(mk); boxes.setdefault(typ, []).append([xs.min(), ys.min(), xs.max(), ys.max()])
    results["C_set_of_marks"] = dict(wall_s=tc, candidates=len(regs), **score(boxes, truth), dimension_text=pc.get("dimension_text"),
                                     labels={str(r.get("id")): r.get("type") for r in pc.get("regions", [])})
    requests.post("http://127.0.0.1:11434/api/generate", json=dict(model=MODEL, keep_alive=0), timeout=60)
    (A / "results.json").write_text(json.dumps(results, indent=2, ensure_ascii=False, default=float), encoding="utf-8")
    for k, v in results.items():
        print(k, "mean IoU", v["mean_iou"], v["per_type"], v["wall_s"], "s", v.get("dimension_text"))


if __name__ == "__main__":
    main()
