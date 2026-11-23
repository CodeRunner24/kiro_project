# Requirements: SAM 3.1 object masks for drawings

Feature for R-01 (drawing interpretation) and R-09 (appearance/source). Follows the combined scene + route probe (`experiments/combined_scene_route/`), where Gemma named all object types but its axis-aligned boxes were imprecise (the road box was wrong).

User decision (13 Nov 2026): use **SAM 3.1** locally, not SAM 2. Do not switch to another model silently.

## Verified facts (18 Nov 2026)
- Checkpoint: Hugging Face `facebook/sam3.1`, file `sam3.1_multiplex.pt`. Repo is **gated (manual approval)**; download needs an approved HF account and `hf auth login`.
- Code: `facebookresearch/sam3` (no Transformers integration in the official repo). License: SAM License (custom Meta license, see repo `LICENSE`).
- Official prerequisites: Python ≥3.12, PyTorch ≥2.7, CUDA ≥12.6 GPU. Local: RTX 5070 Ti 16 GB, driver 621.14.
- The 3.1 release targets video multi-object tracking (Object Multiplex). Its notes do not claim better still-image accuracy than SAM 3. Image use loads the `detector.*` weights from the 3.1 checkpoint via `build_sam3_image_model(checkpoint_path=...)`.

## User stories and acceptance criteria

### 1. Local install on D:
As the developer, I want SAM 3.1 installed under `D:\sketchworld_models\` so C: is not filled.
1. WHEN setup runs THEN code, venv, caches and the checkpoint SHALL be under `D:\sketchworld_models\`.
2. WHEN setup finishes THEN the log SHALL record torch/CUDA versions, GPU name, checkpoint SHA-256, size and setup time.
3. IF the HF repo access is not approved or the token is invalid THEN the setup SHALL stop and report it, and SHALL NOT fall back to SAM 2, SAM 3 or a third-party mirror.

### 2. Text-prompted masks on the existing combined input
As the developer, I want masks for `house`, `bridge`, `forest`, `river`, `road` on `experiments/combined_scene_route/artifacts/input.png`.
1. WHEN the probe runs THEN it SHALL save, per prompt: raw masks, scores, boxes, prompt text, model/checkpoint id, settings and timing, without hand edits.
2. WHEN masks exist THEN derived geometry SHALL be written separately: rotated rectangle (center, size, angle) for house/bridge, polygon for forest, contour/centerline for river/road.
3. WHEN derived geometry is converted to meters THEN it SHALL use the same 4 corners and 50 × 30 m scale recorded in the combined experiment.
4. The red route SHALL stay in the same coordinate frame and the same single JSON as the objects.

### 3. Fair comparison
1. WHEN reporting THEN SAM masks SHALL be compared against the same approximate reference boxes and the Gemma boxes on the same image (IoU and center error), with the reference's approximate nature stated.
2. GPU memory peak, model load time and per-prompt inference time SHALL be measured; the model SHALL be released from VRAM at the end.
3. A second input with a tilted bridge and a curved road SHALL be added before claims about angles/curves. Neither input SHALL be called a real phone photo or a human drawing.

### 4. Report
1. An offline HTML report with embedded images SHALL show input, masks overlay, derived shapes, meter plane, tables and raw/derived JSON.
2. `todos/sketch_world_todo.md` SHALL be updated with results and limits.
