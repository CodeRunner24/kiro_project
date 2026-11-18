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
SAM_PROMPTS = {"house": "house", "tree": "trees", "river": "blue river", "road": "dirt path", "bridge": "wooden bridge"}
CKPT = Path(r"D:\sketchworld_models\sam31_checkpoint.json")


def gemma(prompt, img_bgr, out, tag):
    body = dict(model=GEMMA, think=False, stream=True, format="json", keep_alive="5m",
                options=dict(temperature=0, seed=42, num_ctx=8192, num_predict=2600),
                messages=[dict(role="user", content=prompt, images=[base64.b64encode(cv2.imencode(".png", img_bgr)[1]).decode()])])
    t = time.perf_counter(); content = ""
    with requests.post("http://127.0.0.1:11434/api/chat", json=body, stream=True, timeout=(10, 600)) as r:
        r.raise_for_status()
        for line in r.iter_lines():
            if line:
                content += json.loads(line).get("message", {}).get("content", "")
    wall = round(time.perf_counter() - t, 2)
    cv2.imwrite(str(out / f"{tag}.input.png"), img_bgr)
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


def to_u8(mask):
    return (mask > 0).astype(np.uint8) * 255


def run(image_path, out):
    out.mkdir(parents=True, exist_ok=True)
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
    cands = []
    for typ, prompt in SAM_PROMPTS.items():
        with torch.inference_mode(), torch.autocast("cuda", dtype=torch.bfloat16):
            r = proc.set_text_prompt(prompt=prompt, state=state)
        for m, s in zip(r["masks"].float().cpu().numpy().reshape(-1, h, w), r["scores"].float().cpu().numpy()):
            cands.append(dict(mask=to_u8(m > .5), source=f"sam_text:{prompt}", proposed=typ, score=round(float(s), 3)))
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
    prompt = ("Overhead outdoor sketch with a labelled 0..1000 grid (x right, y down). Numbered pink outlines are candidate "
              "masks from a segmentation model. For EVERY number decide the object type it covers: river, bridge, house, tree, "
              "forest, road, or reject (wrong / text / red route / partial duplicate). Then list objects visible in the drawing "
              "that NO candidate covers, with an approximate grid box. A house includes its roof. The road is the thick brown path, "
              "not the thin red line. Return JSON only: {\"candidates\": [{\"id\": 1, \"type\": \"house|...|reject\"}], "
              "\"missing\": [{\"type\": \"...\", \"bbox\": [xmin, ymin, xmax, ymax]}], \"dimension_text\": \"...\"}")
    verdict, gw = gemma(prompt, draw_marks(img, cands), out, "verify")
    log["gemma_verify_s"] = gw
    kept = {}
    for v in verdict.get("candidates", []):
        i, typ = v.get("id"), v.get("type")
        if isinstance(i, int) and 1 <= i <= len(cands) and typ and typ != "reject":
            kept.setdefault(typ, []).append(cands[i - 1]["mask"])
    # 3) Missing objects -> SAM box prompt -> mask
    refined = []
    for mi in verdict.get("missing", []):
        b = mi.get("bbox")
        if not (isinstance(b, list) and len(b) == 4):
            continue
        x0, y0, x1, y1 = [v / 1000 for v in b]
        with torch.inference_mode(), torch.autocast("cuda", dtype=torch.bfloat16):
            r = proc.add_geometric_prompt([(x0 + x1) / 2, (y0 + y1) / 2, x1 - x0, y1 - y0], True, state)
        ms = r["masks"].float().cpu().numpy().reshape(-1, h, w); sc = r["scores"].float().cpu().numpy()
        proc.reset_all_prompts(state)
        if len(sc):
            m = to_u8(ms[int(sc.argmax())] > .5)
            kept.setdefault(mi.get("type"), []).append(m)
            refined.append(dict(type=mi.get("type"), gemma_bbox=b, sam_score=round(float(sc.max()), 3), area_px=int(m.sum() // 255)))
        else:
            refined.append(dict(type=mi.get("type"), gemma_bbox=b, sam_score=None, area_px=0))
    log["steps"].append(dict(step="verify", kept={k: len(v) for k, v in kept.items()}, missing=verdict.get("missing", []), refined=refined,
                             dimension_text=verdict.get("dimension_text")))
    for typ, ms in kept.items():
        for j, m in enumerate(ms, 1):
            cv2.imwrite(str(out / f"final_{typ}_{j}.png"), m)
    (out / "hybrid_log.json").write_text(json.dumps(log, indent=2, ensure_ascii=False), encoding="utf-8")
    requests.post("http://127.0.0.1:11434/api/generate", json=dict(model=GEMMA, keep_alive=0), timeout=60)
    del model, proc, state; torch.cuda.empty_cache()
    print(json.dumps(log["steps"][-1], ensure_ascii=False))
    return kept


if __name__ == "__main__":
    run(Path(sys.argv[1]), Path(sys.argv[2]))
