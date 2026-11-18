"""SAM 3.1 text-prompted masks on the combined drawing (spec: .kiro/specs/sam31-segmentation/, task 4).

Runs in the separate SAM env (Python 3.12, torch cu128), not the project's 3.11:
    D:\\sketchworld_models\\sam3-env\\Scripts\\python.exe -u experiments/sam31_masks/probe.py
Raw outputs only (masks, boxes, scores, timings). Geometry is derived later by analyze.py.
"""
import hashlib
import json
import os
import sys
import time
from pathlib import Path

os.environ.setdefault("HF_HOME", r"D:\sketchworld_models\hf-home")
import numpy as np
import torch
from PIL import Image

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
OUT = HERE / "artifacts"
INPUT = ROOT / "experiments/combined_scene_route/artifacts/input.png"
CKPT_INFO = Path(r"D:\sketchworld_models\sam31_checkpoint.json")
PROMPTS = ["house", "bridge", "forest", "river", "road"]
THRESHOLD = 0.5  # Sam3Processor default


def sha(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for b in iter(lambda: f.read(1 << 24), b""):
            h.update(b)
    return h.hexdigest()


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    ckpt = json.loads(CKPT_INFO.read_text())
    from sam3.model_builder import build_sam3_image_model
    from sam3.model.sam3_image_processor import Sam3Processor
    torch.cuda.reset_peak_memory_stats()
    t = time.perf_counter()
    model = build_sam3_image_model(checkpoint_path=ckpt["path"], load_from_HF=False)
    processor = Sam3Processor(model, confidence_threshold=THRESHOLD)
    torch.cuda.synchronize(); load_s = time.perf_counter() - t
    image = Image.open(INPUT).convert("RGB")
    t = time.perf_counter()
    with torch.inference_mode(), torch.autocast("cuda", dtype=torch.bfloat16):
        state = processor.set_image(image)
    torch.cuda.synchronize(); image_s = time.perf_counter() - t
    results, timings = {}, dict(model_load_s=round(load_s, 3), set_image_s=round(image_s, 3), prompts={})
    for prompt in PROMPTS:
        t = time.perf_counter()
        with torch.inference_mode(), torch.autocast("cuda", dtype=torch.bfloat16):
            out = processor.set_text_prompt(prompt=prompt, state=state)
        torch.cuda.synchronize(); dt = time.perf_counter() - t
        masks = out["masks"].float().cpu().numpy().reshape(-1, image.height, image.width) > 0.5
        boxes = out["boxes"].float().cpu().numpy().tolist()
        scores = out["scores"].float().cpu().numpy().tolist()
        files = []
        for i, m in enumerate(masks):
            name = f"{prompt}_{i}.mask.png"
            Image.fromarray((m * 255).astype(np.uint8)).save(OUT / name)
            files.append(name)
        results[prompt] = dict(count=len(scores), scores=[round(s, 4) for s in scores],
                               boxes_xyxy_px=[[round(v, 1) for v in b] for b in boxes],
                               mask_area_px=[int(m.sum()) for m in masks], mask_files=files)
        timings["prompts"][prompt] = round(dt, 3)
        print(f"{prompt}: {len(scores)} instance(s) scores={results[prompt]['scores']} {dt:.2f}s", flush=True)
        processor.reset_all_prompts(state)
    timings["peak_cuda_allocated_mb"] = round(torch.cuda.max_memory_allocated() / 2**20, 1)
    info = dict(model="SAM 3.1 image detector weights", checkpoint=ckpt["file"], repo=ckpt["repo"], checkpoint_sha256=ckpt["sha256"],
                torch=torch.__version__, cuda=torch.version.cuda, gpu=torch.cuda.get_device_name(0), dtype="bfloat16 autocast",
                confidence_threshold=THRESHOLD, prompts=PROMPTS, input=str(INPUT.relative_to(ROOT)), input_sha256=sha(INPUT),
                image_size_px=[image.width, image.height])
    (OUT / "raw.json").write_text(json.dumps(dict(info=info, results=results), indent=2), encoding="utf-8")
    (OUT / "timing.json").write_text(json.dumps(timings, indent=2), encoding="utf-8")
    del model, processor, state
    torch.cuda.empty_cache()
    print(json.dumps(timings, indent=2))


if __name__ == "__main__":
    sys.exit(main())
