"""Hybrid geometry: SAM 3.1 drafts masks -> Gemma verifies/rejects and lists what is missing -> SAM refines from Gemma's box.

Runs in the SAM env (Python 3.12, torch cu128):
    D:\\sketchworld_models\\sam3-env\\Scripts\\python.exe -u apps/sketch_to_world/hybrid.py <image> <out_dir>
Gemma never writes final coordinates: it only keeps/rejects numbered masks and points at missing objects.
Every SAM result, Gemma request and response is written to out_dir unchanged.
"""
import base64
import json
import os
import sys
import time
from pathlib import Path

os.environ.setdefault("HF_HOME", r"D:\sketchworld_models\hf-home")
import cv2
import numpy as np
import requests
import torch
from PIL import Image

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import extract as cvx  # noqa: E402  (CV fallback candidates for objects SAM cannot name)

GEMMA = "gemma4:12b"
SAM_PROMPTS = {
    "house": "house", "tree": "trees", "river": "blue river", "road": "dirt path", "bridge": "wooden bridge",
    "rock": "gray rock", "lake": "round blue lake", "tower": "purple tower", "fence": "dashed fence line",
    "hill": "hill contour rings", "field": "farm plot with crop rows", "windmill": "windmill with sails",
    "watermill": "building with a water wheel", "well": "stone water well", "campfire": "campfire with flames",
    "tent": "camping tent", "lamp": "lantern on a post", "stall": "market stall with a striped awning",
}
TYPES = frozenset(SAM_PROMPTS) | {"forest", "meadow", "sand", "moon"}
CKPT = Path(r"D:\sketchworld_models\sam31_checkpoint.json")


def verification_schema(candidate_count):
    bbox = {"type": "array", "minItems": 4, "maxItems": 4,
            "items": {"type": "integer", "minimum": 0, "maximum": 1000}}
    types = sorted(TYPES)
    item = lambda props: {"type": "object", "properties": props, "required": list(props), "additionalProperties": False}
    return item({
        "legend_bbox": {"anyOf": [bbox, {"type": "null"}]},
        "candidates": {"type": "array", "maxItems": candidate_count, "items": item({
            "id": {"type": "integer", "minimum": 1, "maximum": max(1, candidate_count)},
            "type": {"type": "string", "enum": [*types, "reject"]}})},
        "missing": {"type": "array", "maxItems": 16, "items": item({"type": {"type": "string", "enum": types}, "bbox": bbox})},
        "dimension_text": {"type": "string", "maxLength": 100},
    })


def gemma(prompt, img_bgr, out, tag, schema, extra=()):
    imgs = [img_bgr, *extra]
    body = dict(model=GEMMA, think=False, stream=True, format=schema, keep_alive="5m",
                options=dict(temperature=0, seed=42, num_ctx=12288, num_predict=3600),
                messages=[dict(role="user", content=prompt, images=[base64.b64encode(cv2.imencode(".png", i)[1]).decode() for i in imgs])])
    t = time.perf_counter(); content = ""
    with requests.post("http://127.0.0.1:11434/api/chat", json=body, stream=True, timeout=(10, 600)) as r:
        r.raise_for_status()
        for line in r.iter_lines():
            if line:
                content += json.loads(line).get("message", {}).get("content", "")
    wall = round(time.perf_counter() - t, 2)
    cv2.imwrite(str(out / f"{tag}.input.png"), img_bgr)
    for j, e in enumerate(extra):
        cv2.imwrite(str(out / f"{tag}.input{j + 2}.png"), e)
    (out / f"{tag}.gemma.json").write_text(json.dumps(dict(prompt=prompt, content=content, wall_s=wall), indent=2, ensure_ascii=False), encoding="utf-8")
    return json.loads(content), wall


def grid(img):
    g = img.copy(); h, w = g.shape[:2]
    for i in range(0, 1001, 100):
        x, y = int(i / 1000 * (w - 1)), int(i / 1000 * (h - 1))
        cv2.line(g, (x, 0), (x, h), (160, 160, 160), 1); cv2.line(g, (0, y), (w, y), (160, 160, 160), 1)
        cv2.putText(g, str(i), (x + 2, 14), cv2.FONT_HERSHEY_SIMPLEX, .42, (60, 60, 200), 1)
        cv2.putText(g, str(i), (2, y - 3 if i else 28), cv2.FONT_HERSHEY_SIMPLEX, .42, (60, 60, 200), 1)
    return g


def draw_marks(img, cands):
    m = grid(img)
    for i, c in enumerate(cands, 1):
        cnts, _ = cv2.findContours(c["mask"], cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        cv2.drawContours(m, cnts, -1, (255, 0, 160), 2)
        d = cv2.distanceTransform(c["mask"], cv2.DIST_L2, 5); y, x = np.unravel_index(d.argmax(), d.shape)
        cv2.circle(m, (x, y), 13, (255, 255, 255), -1); cv2.circle(m, (x, y), 13, (255, 0, 160), 2)
        cv2.putText(m, str(i), (x - (9 if i > 9 else 5), y + 5), cv2.FONT_HERSHEY_SIMPLEX, .5, (0, 0, 0), 2)
    return m


def contact_sheet(img, cands, tile=200, cols=6):
    """Each candidate cropped with context and its mask outlined, big enough for the model to read."""
    rows = max(1, (len(cands) + cols - 1) // cols); sheet = np.full((rows * (tile + 24), cols * tile, 3), 255, np.uint8); h, w = img.shape[:2]
    for i, c in enumerate(cands):
        ys, xs = np.nonzero(c["mask"]); x0, x1, y0, y1 = xs.min(), xs.max(), ys.min(), ys.max(); pad = int(max(x1 - x0, y1 - y0) * .35) + 12
        X0, Y0, X1, Y1 = max(0, x0 - pad), max(0, y0 - pad), min(w, x1 + pad), min(h, y1 + pad)
        crop = img[Y0:Y1, X0:X1].copy(); cnts, _ = cv2.findContours(c["mask"][Y0:Y1, X0:X1], cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        cv2.drawContours(crop, cnts, -1, (255, 0, 160), 2)
        s = tile / max(crop.shape[:2]); crop = cv2.resize(crop, (max(1, int(crop.shape[1] * s)), max(1, int(crop.shape[0] * s))))
        r, q = divmod(i, cols); oy, ox = r * (tile + 24), q * tile
        sheet[oy + 24:oy + 24 + crop.shape[0], ox:ox + crop.shape[1]] = crop
        cv2.putText(sheet, f"#{i + 1}", (ox + 4, oy + 18), cv2.FONT_HERSHEY_SIMPLEX, .6, (0, 0, 0), 2)
        cv2.rectangle(sheet, (ox, oy), (ox + tile - 1, oy + tile + 23), (200, 200, 200), 1)
    return sheet


def to_u8(mask):
    return (mask > 0).astype(np.uint8) * 255


def run(image_path, out, route_mask_path=None):
    def stage(name):
        (out / "progress.txt").write_text(name, encoding="utf-8")
        print(f"Hybrid stage: {name}", flush=True)
    out.mkdir(parents=True, exist_ok=True)
    stage("sam-load")
    for old in [*out.glob("final_*.png"), *out.glob("final_sources.json")]:
        old.unlink()  # never mix masks from an earlier run
    img = cv2.imread(str(image_path)); h, w = img.shape[:2]; log = dict(steps=[])
    from sam3.model_builder import build_sam3_image_model
    from sam3.model.sam3_image_processor import Sam3Processor
    t = time.perf_counter()
    model = build_sam3_image_model(checkpoint_path=json.loads(CKPT.read_text())["path"], load_from_HF=False)
    proc = Sam3Processor(model, confidence_threshold=0.5)
    pil = Image.fromarray(cv2.cvtColor(img, cv2.COLOR_BGR2RGB))
    with torch.inference_mode(), torch.autocast("cuda", dtype=torch.bfloat16):
        state = proc.set_image(pil)
    log["sam_load_and_image_s"] = round(time.perf_counter() - t, 2)

    # 1) SAM draft by text
    stage("sam-masks")
    cands = []
    for typ, prompt in SAM_PROMPTS.items():
        with torch.inference_mode(), torch.autocast("cuda", dtype=torch.bfloat16):
            r = proc.set_text_prompt(prompt=prompt, state=state)
        for m, s in zip(r["masks"].float().cpu().numpy().reshape(-1, h, w), r["scores"].float().cpu().numpy()):
            pixels = to_u8(m > .5)
            if pixels.any():
                cands.append(dict(mask=pixels, source=f"sam_text:{prompt}", proposed=typ, score=round(float(s), 3)))
        proc.reset_all_prompts(state)
    # CV candidates for objects SAM usually misses (bridge deck, brown road) — labelled as CV, Gemma decides.
    hsv = cv2.cvtColor(img, cv2.COLOR_BGR2HSV)
    tan = cv2.morphologyEx(cvx.close(cvx.band(hsv, "tan"), 5), cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (9, 9)))
    tan = cv2.morphologyEx(tan, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_RECT, (3, 31)))
    for c in cvx.components(cvx.close(tan, 9), 800):
        if not any((c & x["mask"]).sum() > .5 * c.sum() for x in cands):
            cands.append(dict(mask=c, source="cv:tan", proposed="bridge?", score=None))
    for c in cvx.components(cvx.close(cvx.band(hsv, "brown"), 7), 1500)[:2]:
        if not any((c & x["mask"]).sum() > .5 * c.sum() for x in cands):
            cands.append(dict(mask=c, source="cv:brown", proposed="road?", score=None))
    log["steps"].append(dict(step="draft", candidates=[{k: v for k, v in c.items() if k != "mask"} for c in cands]))

    # 2) Gemma verifies every candidate and lists missing objects with a grid box
    proposals = "; ".join(f"#{i + 1}: {c['proposed']} ({c['source']})" for i, c in enumerate(cands))
    prompt = ("Image 1: an overhead outdoor sketch with a labelled 0..1000 grid (x right, y down); numbered pink outlines are candidate "
              "masks. Image 2: a contact sheet with each candidate #N cropped and enlarged. A segmentation model proposed these types: "
              + proposals + ". For EVERY candidate confirm the proposed type or correct it to one of: " + ", ".join(sorted(TYPES)) + ", or reject "
              "(wrong, text, red route, duplicate, or anything inside the LEGEND box). Small dark-green circles with a trunk are trees, "
              "not towers. Use the legend, if present, to learn the symbols. Then list objects visible in the drawing that NO candidate "
              "covers, with an approximate grid box. A house includes its roof. When the legend shows a symbol (shape AND colour) for a type, "
              "every drawn object with that shape and colour is that type (e.g. a purple pointed building is a tower if the legend says so). "
              "A striped awning over a counter is a stall. A stone ring with a small roof or bucket is a well. "
              "List each candidate id once. List up to 16 distinct missing objects, each with a different footprint; never repeat a box. "
              "Use an empty dimension string when no dimension is written. List separate tents, fires and field plots. "
              "Return JSON only: {\"legend_bbox\": [xmin, ymin, xmax, ymax] or null, \"candidates\": [{\"id\": 1, "
              "\"type\": \"...\"}], \"missing\": [{\"type\": \"...\", \"bbox\": [xmin, ymin, xmax, ymax]}], \"dimension_text\": \"...\"}")
    extra = [contact_sheet(img, cands)]
    if route_mask_path is not None:
        route_mask = cv2.imread(str(route_mask_path), cv2.IMREAD_GRAYSCALE)
        if route_mask is None or route_mask.shape != (h, w):
            raise ValueError("The route mask must match the rectified sketch dimensions")
        extra.append(route_mask)
        prompt += (" Image 3 is a pixel-aligned binary mask of the red gameplay route. White pixels mark the route itself. "
                   "Reject candidates that are only this stroke, even when it crosses a real bridge or river. "
                   "Identify the bridge deck and the blue water independently of this stroke.")
    stage("gemma-verify")
    verdict, gw = gemma(prompt, draw_marks(img, cands), out, "verify", verification_schema(len(cands)), extra=extra)
    stage("geometry")
    log["gemma_verify_s"] = gw
    # Deterministic rule: nothing inside the legend box is part of the world.
    lb = verdict.get("legend_bbox"); legend = None
    if isinstance(lb, list) and len(lb) == 4 and all(isinstance(v, (int, float)) for v in lb):
        legend = [lb[0] / 1000 * w, lb[1] / 1000 * h, lb[2] / 1000 * w, lb[3] / 1000 * h]
    def in_legend(mask):
        if not legend: return False
        ys, xs = np.nonzero(mask); cx, cy = xs.mean(), ys.mean()
        return legend[0] <= cx <= legend[2] and legend[1] <= cy <= legend[3]
    log["legend_bbox_px"] = legend
    kept = {}
    used_ids = set()
    for v in verdict.get("candidates", []):
        i, typ = v.get("id"), v.get("type")
        if (isinstance(i, int) and 1 <= i <= len(cands) and i not in used_ids and isinstance(typ, str) and typ in TYPES
                and not in_legend(cands[i - 1]["mask"])):
            kept.setdefault(typ, []).append(cands[i - 1]["mask"])
            used_ids.add(i)
    # 3) Missing objects -> SAM box prompt -> mask
    refined = []
    used_boxes = set()
    for mi in verdict.get("missing", []):
        b, typ = mi.get("bbox"), mi.get("type")
        if not (isinstance(typ, str) and typ in TYPES and isinstance(b, list) and len(b) == 4
                and all(isinstance(v, (int, float)) and 0 <= v <= 1000 for v in b)
                and b[2] > b[0] and b[3] > b[1]):
            continue
        if legend and legend[0] <= (b[0] + b[2]) / 2000 * w <= legend[2] and legend[1] <= (b[1] + b[3]) / 2000 * h <= legend[3]:
            continue
        box = (typ, *b)
        if box in used_boxes:
            continue
        used_boxes.add(box)
        x0, y0, x1, y1 = [v / 1000 for v in b]
        with torch.inference_mode(), torch.autocast("cuda", dtype=torch.bfloat16):
            r = proc.add_geometric_prompt([(x0 + x1) / 2, (y0 + y1) / 2, x1 - x0, y1 - y0], True, state)
        ms = r["masks"].float().cpu().numpy().reshape(-1, h, w); sc = r["scores"].float().cpu().numpy()
        proc.reset_all_prompts(state)
        if len(sc):
            m = to_u8(ms[int(sc.argmax())] > .5)
            red = cvx.red_mask(cv2.cvtColor(img, cv2.COLOR_BGR2HSV))
            near_red = float((cv2.dilate(red, np.ones((41, 41), np.uint8)) & m).sum()) / max(float(m.sum()), 1.0)  # mask area hugging the red line
            if not m.any() or in_legend(m):
                refined.append(dict(type=typ, gemma_bbox=b, rejected="empty mask or legend"))
                continue
            if typ in ("road", "fence") and (near_red > .4 or m.sum() / 255 > .25 * h * w):
                refined.append(dict(type=mi.get("type"), gemma_bbox=b, rejected="looks like the red route or is too large")); continue
            kept.setdefault(typ, []).append(m)
            refined.append(dict(type=mi.get("type"), gemma_bbox=b, sam_score=round(float(sc.max()), 3), area_px=int(m.sum() // 255)))
        else:
            refined.append(dict(type=mi.get("type"), gemma_bbox=b, sam_score=None, area_px=0))
    # A "road" or "fence" that mostly hugs the red line is the route, not a road.
    red_all = cv2.dilate(cvx.red_mask(cv2.cvtColor(img, cv2.COLOR_BGR2HSV)), np.ones((41, 41), np.uint8))
    for typ in ("road", "fence"):
        if typ in kept:
            kept[typ] = [mk for mk in kept[typ] if float((red_all & mk).sum()) / max(float(mk.sum()), 1.0) <= .25]
            if not kept[typ]: kept.pop(typ)
    # Duplicates: same type, IoU > 0.5 -> one mask.
    for typ, ms in list(kept.items()):
        uniq = []
        for mk in ms:
            j = next((k for k, u in enumerate(uniq) if (u & mk).sum() > .5 * ((u | mk).sum())), None)
            if j is None: uniq.append(mk)
            else: uniq[j] = np.maximum(uniq[j], mk)
        kept[typ] = uniq
    # Fence masks are gray dashes: drop coloured pixels (e.g. a roof edge SAM included), then grow along the dashed line
    # with dash-sized gray pieces next to it (Gemma's box may end before the line does). Pixels only, no model coordinates.
    if kept.get("fence"):
        gray = ((hsv[..., 1] < 45) & (hsv[..., 2] > 60) & (hsv[..., 2] < 200)).astype(np.uint8) * 255
        n, lab, st, _ = cv2.connectedComponentsWithStats(gray, 8)
        cen = lambda j: (st[j, 0] + st[j, 2] / 2, st[j, 1] + st[j, 3] / 2)
        dash = np.isin(lab, [j for j in range(1, n) if 15 <= st[j, 4] <= 900 and max(st[j, 2], st[j, 3]) >= 2 * min(st[j, 2], st[j, 3])
                             and not (legend and legend[0] <= cen(j)[0] <= legend[2] and legend[1] <= cen(j)[1] <= legend[3])])
        grown_log = []
        for k, fm in enumerate(kept["fence"]):
            fm = cv2.morphologyEx(fm & gray, cv2.MORPH_OPEN, np.ones((2, 2), np.uint8)); before = int(fm.sum() // 255)
            for _ in range(40):
                near = cv2.dilate(fm, np.ones((31, 31), np.uint8)) > 0
                add = np.isin(lab, np.unique(lab[near & dash & (fm == 0)]))
                add &= ~cv2.dilate(np.maximum.reduce([m for t, ms in kept.items() if t != "fence" for m in ms] or [np.zeros_like(fm)]),
                                   np.ones((5, 5), np.uint8)).astype(bool)
                if not add.any():
                    break
                fm = np.maximum(fm, add.astype(np.uint8) * 255)
            kept["fence"][k] = fm; grown_log.append(dict(px_before=before, px_after=int(fm.sum() // 255)))
        kept["fence"] = [fm for fm in kept["fence"] if fm.sum() > 0]
        if not kept["fence"]: kept.pop("fence")
        log["fence_gray_and_grow"] = grown_log
    # A house mask never includes a fence drawn around it.
    if kept.get("house") and kept.get("fence"):
        fence_zone = cv2.dilate(np.maximum.reduce(kept["fence"]), np.ones((9, 9), np.uint8))
        kept["house"] = [cv2.morphologyEx(hm & ~fence_zone, cv2.MORPH_OPEN, np.ones((5, 5), np.uint8)) for hm in kept["house"]]
        kept["house"] = [hm for hm in kept["house"] if hm.sum() > 0]
    # A "tower" mask that touches a house mask is that house's roof (deterministic merge).
    if kept.get("house") and kept.get("tower"):
        houses = [cv2.dilate(hm, np.ones((9, 9), np.uint8)) for hm in kept["house"]]; towers = []
        for tm in kept["tower"]:
            hit = next((j for j, hm in enumerate(houses) if (hm & tm).sum() > .1 * tm.sum()), None)
            if hit is None: towers.append(tm)
            else: kept["house"][hit] = np.maximum(kept["house"][hit], tm)
        kept["tower"] = towers
        if not towers: kept.pop("tower")
    log["steps"].append(dict(step="verify", kept={k: len(v) for k, v in kept.items()}, missing=verdict.get("missing", []), refined=refined,
                             dimension_text=verdict.get("dimension_text")))
    verdict_type = {v.get("id"): v.get("type") for v in verdict.get("candidates", []) if isinstance(v, dict)}
    sources = {}
    for typ, ms in kept.items():
        for j, m in enumerate(ms, 1):
            cv2.imwrite(str(out / f"final_{typ}_{j}.png"), m)
            # Where this final mask came from (R-19a confirmation rules): the best-overlapping draft candidate, else a Gemma 'missing' box.
            ious = [float(((c["mask"] > 0) & (m > 0)).sum()) / max(float(((c["mask"] > 0) | (m > 0)).sum()), 1.0) for c in cands]
            k = int(np.argmax(ious)) if ious else -1
            sources[f"final_{typ}_{j}.png"] = (dict(source=cands[k]["source"], proposed=cands[k]["proposed"], sam_score=cands[k]["score"],
                                                    gemma_type=verdict_type.get(k + 1), iou_with_candidate=round(ious[k], 3))
                                               if k >= 0 and ious[k] > .5 else dict(source="SAM box prompt from a Gemma 'missing' box", proposed=None, gemma_type=typ))
    (out / "final_sources.json").write_text(json.dumps(sources, indent=2, ensure_ascii=False), encoding="utf-8")
    (out / "hybrid_log.json").write_text(json.dumps(log, indent=2, ensure_ascii=False), encoding="utf-8")
    requests.post("http://127.0.0.1:11434/api/generate", json=dict(model=GEMMA, keep_alive=0), timeout=60)
    del model, proc, state; torch.cuda.empty_cache()
    print(json.dumps(log["steps"][-1], ensure_ascii=False))
    return kept


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("image", type=Path)
    parser.add_argument("out", type=Path)
    parser.add_argument("--route-mask", type=Path)
    args = parser.parse_args()
    run(args.image, args.out, args.route_mask)
