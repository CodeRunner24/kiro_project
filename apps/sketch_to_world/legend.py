"""Legend vocabulary and confirmation rules (R-19a). Spec: .kiro/specs/drawing-intelligence-v3/ Requirement 19.

* Gemma 4 12B reads each legend label and points at its symbol (read_legend; raw request/response kept, never edited).
* Code maps the label to a catalog type with a fixed synonym table (map_label). A label without a confident mapping
  becomes a question for the user, never a silent guess.
* Every extracted entity gets needs_confirmation + confirmation_reason in the derived interpretation (flag()).
"""
import base64
import json
import re
import time
from pathlib import Path

import cv2
import numpy as np

GEMMA = "gemma4:12b"
OLLAMA = "http://127.0.0.1:11434"
CONTRACT_TYPES = {"terrain", "river", "house", "bridge", "forest", "road", "rock", "fence", "lake", "tower", "hill"}
NEW_TYPES = {"meadow", "field", "sand", "windmill", "watermill", "well", "campfire", "tent", "lamp", "stall"}   # R-19b contract types; extraction keeps them as proposals
REGION_TYPES = {"meadow", "field", "sand", "forest", "lake", "hill"}
TINY_MASK_FRACTION = 0.001      # a mask below 0.1 % of the image is too small to trust without the user

SYNONYMS = {
    # new vocabulary (R-19)
    "meadow": "meadow", "flowers": "meadow", "flower": "meadow", "flower meadow": "meadow", "wildflowers": "meadow", "çayır": "meadow", "çiçek": "meadow", "çiçekler": "meadow",
    "field": "field", "wheat": "field", "wheat field": "field", "crops": "field", "farm field": "field", "tarla": "field", "buğday": "field",
    "sand": "sand", "beach": "sand", "kum": "sand", "plaj": "sand",
    "windmill": "windmill", "wind mill": "windmill", "yel değirmeni": "windmill",
    "watermill": "watermill", "water mill": "watermill", "water wheel": "watermill", "su değirmeni": "watermill",
    "well": "well", "water well": "well", "kuyu": "well",
    "campfire": "campfire", "camp fire": "campfire", "bonfire": "campfire", "fire": "campfire", "fire pit": "campfire", "kamp ateşi": "campfire", "ateş": "campfire",
    "tent": "tent", "tents": "tent", "çadır": "tent",
    "lamp": "lamp", "lamps": "lamp", "lantern": "lamp", "street lamp": "lamp", "lamp post": "lamp", "lamppost": "lamp", "fener": "lamp", "lamba": "lamp", "sokak lambası": "lamp",
    "market": "stall", "stall": "stall", "market stall": "stall", "stand": "stall", "pazar": "stall", "tezgah": "stall", "tezgâh": "stall",
    # contract v3 types
    "river": "river", "stream": "river", "nehir": "river", "dere": "river",
    "bridge": "bridge", "köprü": "bridge",
    "house": "house", "home": "house", "cottage": "house", "ev": "house",
    "forest": "forest", "trees": "forest", "tree": "forest", "woods": "forest", "orman": "forest", "ağaç": "forest", "ağaçlar": "forest",
    "road": "road", "path": "road", "dirt road": "road", "yol": "road", "patika": "road",
    "rock": "rock", "rocks": "rock", "boulder": "rock", "kaya": "rock", "taş": "rock",
    "fence": "fence", "çit": "fence",
    "lake": "lake", "pond": "lake", "göl": "lake", "gölet": "lake",
    "tower": "tower", "kule": "tower",
    "hill": "hill", "tepe": "hill",
}
# Labels that name more than one catalog type: always a question (e.g. a green area may be lawn, meadow or forest floor).
AMBIGUOUS = {
    "grass": ["terrain (lawn)", "meadow", "forest"], "green": ["terrain (lawn)", "meadow", "forest"], "green area": ["terrain (lawn)", "meadow", "forest"],
    "çimen": ["terrain (lawn)", "meadow", "forest"], "yeşil alan": ["terrain (lawn)", "meadow", "forest"],
    "mill": ["windmill", "watermill"], "değirmen": ["windmill", "watermill"],
    "water": ["river", "lake"], "su": ["river", "lake"],
}


# R-32 Kiroween theme labels: not entity types but scene settings. A label with one of these words is a theme proposal.
_NIGHT = dict(time_of_day="night")
_HAUNTED = dict(variant="haunted", types=["forest", "terrain", "meadow"])
THEMES = {"night": _NIGHT, "moon": _NIGHT, "full moon": _NIGHT, "gece": _NIGHT, "dolunay": _NIGHT,
          "haunted": _HAUNTED, "spooky": _HAUNTED, "perili": _HAUNTED}


def normalize(text):
    t = (text or "").replace("İ", "i").lower()
    t = re.sub(r"[^\w\s]", " ", t)
    return re.sub(r"\s+", " ", t).strip()


def map_label(label):
    """Legend label -> dict(label, normalized, status mapped|ambiguous|unmapped, type, candidates, question)."""
    n = normalize(label)
    out = dict(label=label, normalized=n, status="unmapped", type=None, candidates=[], question=None)
    theme = THEMES.get(n) or next((THEMES[w] for w in n.split() if w in THEMES), None)
    if theme:  # R-32: 'haunted forest' -> haunted variant, 'night' -> time_of_day night
        out.update(status="theme", theme=dict(theme), match="exact" if n in THEMES else "word")
        return out
    if n in SYNONYMS:
        out.update(status="mapped", type=SYNONYMS[n], match="exact")
        return out
    if n in AMBIGUOUS:
        out.update(status="ambiguous", candidates=AMBIGUOUS[n])
    else:
        words = n.split()
        types = sorted({SYNONYMS[w] for w in words if w in SYNONYMS})
        amb = [w for w in words if w in AMBIGUOUS]
        if len(types) == 1 and not amb:
            out.update(status="mapped", type=types[0], match="word")
            return out
        if types or amb:
            out.update(status="ambiguous", candidates=sorted(set(types) | {c for w in amb for c in AMBIGUOUS[w]}))
    opts = out["candidates"] or sorted(CONTRACT_TYPES - {"terrain"} | NEW_TYPES)
    out["question"] = (f"The legend label '{label}' could be {', '.join(out['candidates'])}. Which one is it?" if out["status"] == "ambiguous"
                       else f"The legend label '{label}' is not in the vocabulary. What is it? Options: {', '.join(opts)}, or ignore.")
    out["options"] = opts + ["ignore"] if out["status"] == "unmapped" else opts
    return out


def confirmation_reasons(entity, mask_area_px=None, image_area_px=None, source=None, label=None, ambiguous_match=False,
                         drawn_trees=None, conflict=None):
    """The rules that ask the user before an extracted entity is trusted (R-19a). Returns a list of reasons ([] = trusted)."""
    r = []
    if source and source.get("gemma_type") and source.get("proposed") and source["gemma_type"] != str(source["proposed"]).rstrip("?"):
        r.append(f"Gemma corrected the proposed type ({source['proposed']} -> {source['gemma_type']})")
    if source and source.get("gemma_unsure"):
        r.append("Gemma was unsure")
    if mask_area_px is not None and image_area_px and mask_area_px < TINY_MASK_FRACTION * image_area_px:
        r.append(f"tiny mask ({int(mask_area_px)} px < {TINY_MASK_FRACTION:.1%} of the image)")
    if label and label.get("status") != "mapped":
        r.append(f"legend label '{label.get('label')}' is {label.get('status')}")
    if ambiguous_match:
        r.append("ambiguous identity match with the previous revision (R-14)")
    if entity.get("type") == "forest" and drawn_trees == 0:
        r.append("green area without drawn trees: forest, meadow or lawn?")
    if entity.get("type") in NEW_TYPES:
        r.append("new legend type (R-19b): check type and position before building")
    if conflict:
        r.append(conflict)
    return r


def flag(entity, reasons):
    entity["needs_confirmation"] = bool(reasons)
    entity["confirmation_reason"] = "; ".join(reasons)
    return entity


def add_reason(entity, reason):
    """Add one more reason to an already flagged entity (e.g. an ambiguous R-14 match found at revision time)."""
    old = [r for r in entity.get("confirmation_reason", "").split("; ") if r]
    return flag(entity, old + ([reason] if reason not in old else []))


# ---------- Gemma: read the legend ----------
LEGEND_PROMPT = ("Overhead outdoor sketch with a labelled 0..1000 grid (x right, y down). Find the LEGEND box. For EVERY legend row return "
                 "the label text exactly as written and a tight grid box around that row's symbol (the drawing next to the text, not the text). "
                 "Return JSON only: {\"legend_bbox\": [xmin, ymin, xmax, ymax] or null, \"entries\": [{\"label\": \"...\", "
                 "\"symbol_bbox\": [xmin, ymin, xmax, ymax]}]}")
LEGEND_OPTIONS = dict(temperature=0, seed=42, num_ctx=8192, num_predict=1200)


def read_legend(img_path, out_dir):
    """One Gemma call. Raw request/response -> <out_dir>/legend.gemma.json (never edited). Returns the parsed dict."""
    import requests
    from notes import grid
    out = Path(out_dir); out.mkdir(parents=True, exist_ok=True)
    g = grid(cv2.imread(str(img_path)))
    cv2.imwrite(str(out / "legend.input.png"), g)
    body = dict(model=GEMMA, think=False, stream=True, format="json", keep_alive="2m", options=LEGEND_OPTIONS,
                messages=[dict(role="user", content=LEGEND_PROMPT, images=[base64.b64encode(cv2.imencode(".png", g)[1]).decode()])])
    t = time.perf_counter(); content = ""
    with requests.post(f"{OLLAMA}/api/chat", json=body, stream=True, timeout=(10, 600)) as r:
        r.raise_for_status()
        for line in r.iter_lines():
            if line:
                content += json.loads(line).get("message", {}).get("content", "")
    wall = round(time.perf_counter() - t, 2)
    (out / "legend.gemma.json").write_text(json.dumps(dict(model=GEMMA, options=LEGEND_OPTIONS, think=False, prompt=LEGEND_PROMPT,
                                                           image="legend.input.png", content=content, wall_s=wall), indent=2, ensure_ascii=False),
                                           encoding="utf-8")
    return json.loads(content)


def _box_iou(a, b):
    ix = max(0.0, min(a[2], b[2]) - max(a[0], b[0])); iy = max(0.0, min(a[3], b[3]) - max(a[1], b[1]))
    u = (a[2] - a[0]) * (a[3] - a[1]) + (b[2] - b[0]) * (b[3] - b[1]) - ix * iy
    return ix * iy / u if u > 0 else 0.0


def legend_frame(img, gemma_px):
    """Snap Gemma's legend box to the drawn frame: the dark 4-corner contour with the best box IoU (>= 0.3). Else Gemma's box."""
    dark = cv2.morphologyEx((cv2.cvtColor(img, cv2.COLOR_BGR2GRAY) < 90).astype(np.uint8) * 255, cv2.MORPH_CLOSE, np.ones((3, 3), np.uint8))
    best, how = None, "gemma box (no drawn frame matched)"
    for c in cv2.findContours(dark, cv2.RETR_LIST, cv2.CHAIN_APPROX_SIMPLE)[0]:
        ap = cv2.approxPolyDP(c, .02 * cv2.arcLength(c, True), True)
        x, y, w, h = cv2.boundingRect(ap)
        if len(ap) == 4 and w * h > 2000 and w < .95 * img.shape[1]:
            o = _box_iou([x, y, x + w, y + h], gemma_px)
            if o >= .3 and (best is None or o > best[0]):
                best = (o, [x, y, x + w, y + h])
    return (best[1], f"drawn frame (box IoU {best[0]:.2f} with Gemma's box)") if best else (list(gemma_px), how)


def symbol_components(img, legend_px):
    """Coloured symbol blobs inside the legend (dark text ink and the frame excluded): list of px boxes."""
    x0, y0, x1, y1 = [int(round(v)) for v in legend_px]
    crop = img[y0:y1, x0:x1]
    hsv = cv2.cvtColor(crop, cv2.COLOR_BGR2HSV)
    paper = np.median(crop.reshape(-1, 3), 0)
    ink = (hsv[..., 2] < 110) & (hsv[..., 1] < 80)
    sym = ((np.abs(crop.astype(int) - paper).max(2) > 40) & ~ink).astype(np.uint8)
    sym[:6], sym[-6:], sym[:, :6], sym[:, -6:] = 0, 0, 0, 0
    sym = cv2.dilate(sym, np.ones((5, 5), np.uint8))
    n, lab, st, cen = cv2.connectedComponentsWithStats(sym, 8)
    sat = np.bincount(lab[hsv[..., 1] >= 80], minlength=n)   # anti-aliased gray text edges have no saturated pixels
    return [[int(x0 + st[j, 0]), int(y0 + st[j, 1]), int(x0 + st[j, 0] + st[j, 2]), int(y0 + st[j, 1] + st[j, 3])] for j in range(1, n)
            if st[j, 4] >= 30 and sat[j] >= 10]


def assign_symbols(img, legend_px, gemma_boxes_px):
    """Pair each Gemma legend entry with one drawn symbol. Gemma's boxes give the layout (which row/column), CV gives the
    pixels: both sets of centers are normalised to their own extent, then matched one-to-one (linear_sum_assignment).
    Returns a list of (box_px, how) per entry; None box when there are fewer symbols than entries."""
    from scipy.optimize import linear_sum_assignment
    comps = symbol_components(img, legend_px)
    if not comps or not gemma_boxes_px:
        return [(None, "no coloured symbol found")] * len(gemma_boxes_px)
    norm = lambda cs: (lambda a: (a - a.min(0)) / np.where(np.ptp(a, 0) > 0, np.ptp(a, 0), 1))(np.array(cs, float))
    gc = norm([((b[0] + b[2]) / 2, (b[1] + b[3]) / 2) for b in gemma_boxes_px])
    cc = norm([((b[0] + b[2]) / 2, (b[1] + b[3]) / 2) for b in comps])
    C = np.linalg.norm(gc[:, None] - cc[None], axis=2)
    out = [(None, f"unpaired ({len(comps)} symbols for {len(gemma_boxes_px)} entries)")] * len(gemma_boxes_px)
    for r, c in zip(*linear_sum_assignment(C)):
        out[r] = (comps[c], f"drawn symbol paired by legend layout ({len(comps)} symbols, {len(gemma_boxes_px)} entries)")
    return out


def refine_symbol_box(img, legend_px, gemma_box_px):
    """Snap Gemma's symbol box to the drawn symbol: the coloured component inside the legend nearest to the box center.
    Pixels only (dark text ink and the legend border are excluded). Returns (box_px, how)."""
    x0, y0, x1, y1 = [int(round(v)) for v in legend_px]
    crop = img[y0:y1, x0:x1]
    hsv = cv2.cvtColor(crop, cv2.COLOR_BGR2HSV)
    paper = np.median(crop.reshape(-1, 3), 0)
    ink = (hsv[..., 2] < 110) & (hsv[..., 1] < 80)
    sym = ((np.abs(crop.astype(int) - paper).max(2) > 40) & ~ink).astype(np.uint8)
    sym[:4], sym[-4:], sym[:, :4], sym[:, -4:] = 0, 0, 0, 0
    sym = cv2.dilate(sym, np.ones((5, 5), np.uint8))
    n, lab, st, cen = cv2.connectedComponentsWithStats(sym, 8)
    saturated = np.bincount(lab[hsv[..., 1] >= 80], minlength=n)
    comps = [j for j in range(1, n) if st[j, cv2.CC_STAT_AREA] >= 30 and saturated[j] >= 10]
    if not comps:
        return list(gemma_box_px), "gemma box (no coloured component found)"
    gc = ((gemma_box_px[0] + gemma_box_px[2]) / 2 - x0, (gemma_box_px[1] + gemma_box_px[3]) / 2 - y0)
    j = min(comps, key=lambda k: (cen[k][0] - gc[0]) ** 2 + (cen[k][1] - gc[1]) ** 2)
    bx, by, bw, bh = st[j, :4]
    return [int(x0 + bx), int(y0 + by), int(x0 + bx + bw), int(y0 + by + bh)], "nearest coloured component in the legend"
