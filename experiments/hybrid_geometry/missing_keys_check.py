"""Empirical check: are the missing convs.3 weights used? Randomize them and compare masks for the same prompts."""
import json, os
from pathlib import Path
os.environ.setdefault("HF_HOME", r"D:\sketchworld_models\hf-home")
import numpy as np, torch
from PIL import Image
from sam3.model_builder import build_sam3_image_model
from sam3.model.sam3_image_processor import Sam3Processor

HERE = Path(__file__).resolve().parent
img = Image.open(HERE.parents[1] / "experiments/report_drawing_2/artifacts/drawing.png").convert("RGB")
model = build_sam3_image_model(checkpoint_path=json.loads(Path(r"D:\sketchworld_models\sam31_checkpoint.json").read_text())["path"], load_from_HF=False)
proc = Sam3Processor(model, confidence_threshold=0.5)


def masks():
    out = {}
    with torch.inference_mode(), torch.autocast("cuda", dtype=torch.bfloat16):
        st = proc.set_image(img)
        for p in ("house", "trees", "blue river"):
            r = proc.set_text_prompt(prompt=p, state=st)
            out[p] = (r["masks"].float().cpu().numpy() > .5, r["scores"].float().cpu().numpy())
            proc.reset_all_prompts(st)
    return out


a = masks()
conv3 = model.backbone.vision_backbone.convs[3]
torch.manual_seed(123)
with torch.no_grad():
    for prm in conv3.parameters():
        prm.add_(torch.randn_like(prm) * 10)  # large change to the never-loaded level
b = masks()
res = {p: dict(same_count=len(a[p][1]) == len(b[p][1]),
               max_score_diff=float(np.abs(np.sort(a[p][1]) - np.sort(b[p][1])).max()) if len(a[p][1]) == len(b[p][1]) and len(a[p][1]) else 0.0,
               mask_pixels_differ=int(sum((x != y).sum() for x, y in zip(a[p][0], b[p][0]))) if len(a[p][1]) == len(b[p][1]) else None)
       for p in a}
(HERE / "artifacts/missing_keys_check.json").write_text(json.dumps(dict(
    explanation="Image model builds a 4-level neck (scale_factors 4,2,1,0.5) and drops the last level with scalp=1; "
                "the SAM 3.1 multiplex checkpoint has only 3 levels, so convs.3 (0.5x) is never loaded and never used.",
    perturbation="convs.3 parameters += 10 * N(0,1)", results=res), indent=2), encoding="utf-8")
print(json.dumps(res, indent=1))
