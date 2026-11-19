"""SAM 3.1 finds the drawn instances of each legend symbol (R-19a). Runs in the SAM env:

    D:\\sketchworld_models\\sam3-env\\Scripts\\python.exe -u apps/sketch_to_world/legend_sam.py <image> <legend.checked.json> <out_dir>

For every mapped legend entry of a type the base hybrid step does not cover (legend.NEW_TYPES), two SAM prompts run:
the fixed text prompt for the type, and the refined legend symbol box as a visual exemplar. Masks with their centroid
inside the legend box, masks above 25 % of the image and duplicates (IoU > 0.5) are dropped. No model writes coordinates:
each kept mask is saved as final_<type>_<n>.png and every SAM result is listed in legend_sam_log.json.
"""
import json
import os
import sys
import time
from pathlib import Path

os.environ.setdefault("HF_HOME", r"D:\sketchworld_models\hf-home")
import cv2
import numpy as np
import torch
from PIL import Image

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from legend import NEW_TYPES  # noqa: E402

CKPT = Path(r"D:\sketchworld_models\sam31_checkpoint.json")
SAM_TEXT = dict(windmill="windmill", watermill="water wheel", well="stone well", campfire="campfire", tent="tent", lamp="street lamp",
                stall="market stall", meadow="flower meadow", field="wheat field", sand="sand area")


def run(image_path, legend_json, out):
    out.mkdir(parents=True, exist_ok=True)
    for old in out.glob("final_*.png"):
        old.unlink()
    img = cv2.imread(str(image_path)); h, w = img.shape[:2]
    leg = json.loads(Path(legend_json).read_text(encoding="utf-8"))
    lb = leg.get("legend_bbox_px")
    in_legend = lambda c: bool(lb) and lb[0] <= c[0] <= lb[2] and lb[1] <= c[1] <= lb[3]
    from sam3.model_builder import build_sam3_image_model
    from sam3.model.sam3_image_processor import Sam3Processor
    t0 = t = time.perf_counter()
    model = build_sam3_image_model(checkpoint_path=json.loads(CKPT.read_text())["path"], load_from_HF=False)
    proc = Sam3Processor(model, confidence_threshold=0.5)
    with torch.inference_mode(), torch.autocast("cuda", dtype=torch.bfloat16):
        state = proc.set_image(Image.fromarray(cv2.cvtColor(img, cv2.COLOR_BGR2RGB)))
    log = dict(sam_load_and_image_s=round(time.perf_counter() - t, 2), confidence_threshold=0.5, entries=[])
    for e in leg["entries"]:
        typ = e.get("map", {}).get("type")
        if e.get("map", {}).get("status") != "mapped" or typ not in NEW_TYPES:
            continue
        found, rec = [], dict(label=e["label"], type=typ, results=[])
        prompts = [("text", SAM_TEXT.get(typ, typ))]
        if e.get("symbol_box_px"):
            x0, y0, x1, y1 = e["symbol_box_px"]
            prompts.append(("exemplar", [(x0 + x1) / 2 / w, (y0 + y1) / 2 / h, (x1 - x0) / w, (y1 - y0) / h]))
        for kind, p in prompts:
            t = time.perf_counter()
            with torch.inference_mode(), torch.autocast("cuda", dtype=torch.bfloat16):
                r = proc.set_text_prompt(prompt=p, state=state) if kind == "text" else proc.add_geometric_prompt(p, True, state)
            ms = r["masks"].float().cpu().numpy().reshape(-1, h, w); sc = r["scores"].float().cpu().numpy()
            proc.reset_all_prompts(state)
            for m, s in zip(ms, sc):
                m = (m > .5).astype(np.uint8) * 255; area = int(m.sum() // 255)
                if not area:
                    continue
                c = np.argwhere(m > 0).mean(0)[::-1]
                why = "inside legend" if in_legend(c) else "too large" if area > .25 * h * w else None
                if why is None:
                    j = next((i for i, (f, _) in enumerate(found) if ((f > 0) & (m > 0)).sum() > .5 * ((f > 0) | (m > 0)).sum()), None)
                    if j is not None:
                        why = f"duplicate of kept #{j + 1}"
                        found[j] = (np.maximum(found[j][0], m), sorted(set(found[j][1]) | {kind}))
                    else:
                        found.append((m, [kind]))
                rec["results"].append(dict(prompt=kind, query=p, score=round(float(s), 3), area_px=area, centroid_px=[round(float(c[0]), 1), round(float(c[1]), 1)],
                                           dropped=why, s=round(time.perf_counter() - t, 2)))
        rec["kept"] = []
        for k, (m, kinds) in enumerate(found, 1):
            name = f"final_{typ}_{k}.png"; cv2.imwrite(str(out / name), m); rec["kept"].append(dict(file=name, found_by=kinds))
        log["entries"].append(rec)
    log["total_s"] = round(time.perf_counter() - t0, 2)
    (out / "legend_sam_log.json").write_text(json.dumps(log, indent=2, ensure_ascii=False), encoding="utf-8")
    del model, proc, state; torch.cuda.empty_cache()
    print(json.dumps({r["type"]: len(r["kept"]) for r in log["entries"]}))


if __name__ == "__main__":
    run(Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3]))
