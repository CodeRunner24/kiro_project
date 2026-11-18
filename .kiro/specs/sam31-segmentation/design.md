# Design: SAM 3.1 object masks

## Layout
```
D:\sketchworld_models\
  sam3\            official repo clone (facebookresearch/sam3)
  sam3-env\        Python 3.12 venv (uv), torch 2.10.0 + cu128, sam3 editable
  hf-home\         HF_HOME: gated checkpoint cache (facebook/sam3.1)
  uv-cache\ pip-cache\ uv-python\
  setup.log
experiments/sam31_masks/
  probe.py         runs in sam3-env (separate interpreter from the project's 3.11)
  analyze.py       derived geometry + comparison; runs in project Python, no GPU
  README.md  RESULTS.html  artifacts/
```
The project's Python 3.11 env is untouched; SAM runs as a separate process, and only JSON/PNG artifacts cross the boundary. This keeps torch/CUDA out of Route Lab and the RL stack.

## Flow
1. `probe.py` loads `build_sam3_image_model(checkpoint_path=<hf cache>/sam3.1_multiplex.pt, load_from_HF=False)` and `Sam3Processor`.
2. For each prompt in `["house", "bridge", "forest", "river", "road"]`: `set_image` once, `set_text_prompt`, keep all instances with score, mask (PNG), box.
3. Write `artifacts/<prompt>.raw.json` + mask PNGs, `model_info.json` (checkpoint SHA-256, versions), `timing.json` (load, per prompt, peak `torch.cuda.max_memory_allocated`).
4. `analyze.py` reads raw masks → OpenCV: `minAreaRect` (house/bridge), `approxPolyDP` polygon (forest), contour + skeleton centerline (river/road). Converts to meters with the corners from `experiments/combined_scene_route/artifacts/preparation.json` / `combined.json`.
5. Writes `combined_sam.json`: objects (derived, with `source: "sam3.1 mask"`), `route` (CV route copied with its source), scale and corners.

## Error handling
- 401/403 from HF → stop with "request access at huggingface.co/facebook/sam3.1 and run hf auth login". No mirror fallback.
- Empty mask for a prompt → record as missing; do not substitute Gemma's box.
- CUDA OOM → record and stop; do not silently move to CPU (timings would not be comparable). CPU run only on explicit request.

## Testing
- Unit tests for `analyze.py` on synthetic masks with known rectangle angle / polygon (no GPU), discovered by `scripts/kiro_checks.py`.
- Verification script checks artifact hashes, that raw files are unchanged after analysis, and that previous experiments are unchanged.
