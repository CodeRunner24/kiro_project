"""Diagnostic: is 'only house found' caused by prompt order/state reuse or by the model?

Each prompt gets a fresh set_image state; threshold lowered to 0.05 to see near-miss scores.
Writes artifacts/diagnose.json only (raw.json from probe.py is not touched).
"""
import json
import os
import time
from pathlib import Path

os.environ.setdefault("HF_HOME", r"D:\sketchworld_models\hf-home")
import torch
from PIL import Image

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
INPUT = ROOT / "experiments/combined_scene_route/artifacts/input.png"
PROMPTS = ["bridge", "river", "forest", "road", "house", "trees", "water", "wooden bridge", "dirt path", "blue river", "green forest"]
ckpt = json.loads(Path(r"D:\sketchworld_models\sam31_checkpoint.json").read_text())
from sam3.model_builder import build_sam3_image_model
from sam3.model.sam3_image_processor import Sam3Processor
model = build_sam3_image_model(checkpoint_path=ckpt["path"], load_from_HF=False)
image = Image.open(INPUT).convert("RGB")
out = {}
for dtype in ["bfloat16", "float32"]:
    proc = Sam3Processor(model, confidence_threshold=0.05)
    rows = {}
    for p in PROMPTS:
        t = time.perf_counter()
        ctx = torch.autocast("cuda", dtype=torch.bfloat16) if dtype == "bfloat16" else torch.autocast("cuda", enabled=False)
        with torch.inference_mode(), ctx:
            st = proc.set_image(image)
            r = proc.set_text_prompt(prompt=p, state=st)
        s = sorted((round(float(v), 4) for v in r["scores"].float().cpu()), reverse=True)
        rows[p] = dict(scores_ge_0_05=s[:8], count_ge_0_5=sum(v >= 0.5 for v in s), seconds=round(time.perf_counter() - t, 2))
        print(dtype, p, rows[p], flush=True)
    out[dtype] = rows
(HERE / "artifacts" / "diagnose.json").write_text(json.dumps(dict(input=str(INPUT.relative_to(ROOT)), results=out), indent=2), encoding="utf-8")
