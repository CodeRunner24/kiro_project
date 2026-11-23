"""SAM 3.1 masks on drawing 2 for comparison with CV (run in the SAM env).

    D:\\sketchworld_models\\sam3-env\\Scripts\\python.exe -u experiments/report_drawing_2/sam_masks.py
"""
import json
import os
import time
from pathlib import Path

os.environ.setdefault("HF_HOME", r"D:\sketchworld_models\hf-home")
import numpy as np
import torch
from PIL import Image

HERE = Path(__file__).resolve().parent
A = HERE / "artifacts"
PROMPTS = ["house", "trees", "blue river", "dirt path", "wooden bridge", "bridge"]
COLORS = {"house": (230, 0, 230), "trees": (255, 60, 0), "blue river": (0, 0, 0), "dirt path": (0, 200, 255),
          "wooden bridge": (255, 0, 200), "bridge": (255, 0, 120)}
from PIL import ImageFilter
ckpt = json.loads(Path(r"D:\sketchworld_models\sam31_checkpoint.json").read_text())
from sam3.model_builder import build_sam3_image_model  # noqa: E402
from sam3.model.sam3_image_processor import Sam3Processor  # noqa: E402

t = time.perf_counter()
model = build_sam3_image_model(checkpoint_path=ckpt["path"], load_from_HF=False)
proc = Sam3Processor(model, confidence_threshold=0.5)
load_s = time.perf_counter() - t
img = Image.open(A / "drawing.png").convert("RGB")
base = np.array(img).astype(np.float32)
over = base.copy()
rows = {}
for p in PROMPTS:
    t = time.perf_counter()
    with torch.inference_mode(), torch.autocast("cuda", dtype=torch.bfloat16):
        st = proc.set_image(img)
        r = proc.set_text_prompt(prompt=p, state=st)
    masks = r["masks"].float().cpu().numpy().reshape(-1, img.height, img.width) > 0.5
    scores = [round(float(s), 3) for s in r["scores"].float().cpu()]
    boxes = [[round(float(v), 1) for v in b] for b in r["boxes"].float().cpu()]
    for m in masks:
        over[m] = over[m] * 0.6 + np.array(COLORS[p]) * 0.4
        edge = np.array(Image.fromarray((m * 255).astype(np.uint8)).filter(ImageFilter.FIND_EDGES).filter(ImageFilter.MaxFilter(5))) > 0
        over[edge] = COLORS[p]
    rows[p] = dict(count=len(scores), scores=scores, boxes_xyxy_px=boxes, seconds=round(time.perf_counter() - t, 2))
    print(p, rows[p], flush=True)
Image.fromarray(over.clip(0, 255).astype(np.uint8)).save(A / "sam_overlay.png")
(A / "sam.raw.json").write_text(json.dumps(dict(checkpoint=ckpt["file"], sha256=ckpt["sha256"], threshold=0.5,
                                                 model_load_s=round(load_s, 2), results=rows), indent=2), encoding="utf-8")
del model, proc
torch.cuda.empty_cache()
