# Design: Drawing interpretation

## Pipeline
```mermaid
flowchart LR
  I[Image] --> F[Map frame detect / 4 corners<br/>perspective rectify]
  F --> M[Gemma4:12b via Ollama<br/>types, labels, scale note,<br/>color, material, relations, boxes]
  F --> G[Deterministic geometry<br/>palette / HSV / contours<br/>later: SAM 3.1 masks]
  M --> R[Raw model record<br/>never edited]
  M & G --> C[Checked record<br/>*.checked.json, provenance]
  C --> S[Scale resolution auto/paper/user]
  S --> J[Scene JSON → scene-to-unreal]
```

## Experiments implementing this (each self-contained under `experiments/`)
| Folder | What it does | Key result |
|---|---|---|
| `ollama_sketch/` | 3 code-drawn maps with known boxes; IoU/center error | mean IoU 0.586 / 0.435 / 0.643; wide river: road missing, bridge relation wrong |
| `sketch_revision/` | 2 palette drawings with `WORLD: 50 m x 30 m`; Gemma reads note, palette gives geometry; scale modes | note read correctly on both; river 6 → 14 m revision into Unreal |
| `imagegen_probe/` | 2 AI-generated pencil-style sketches; `bridge_check.py` | old RGB extractor failed on both; A true, B false via end-contact rule; 8 unit tests |
| `combined_scene_route/` | one AI image with objects + red route + scale | 5 types + scale read; model route vs CV mean 1.45 m; road box wrong; corners manual |
| `photo_path/` | red route from photos (see `route-lab` spec) | CV error 0.07–0.92 px; Gemma 16–35 px |

## Model call contract
- Ollama `/api/chat`, `gemma4:12b` (11.9B, Q4_K_M, vision), streaming, fixed temperature; image + prompt only.
- Requested JSON: `scale_note`, `objects[{type, label, box_0_1000, drawing_color, material_suggestion, description}]`, relations, optional `route`.
- Coordinates normalized 0..1000 per axis, mapped to meters per axis.

## Provenance fields
`scale_source`, `source_image` (hash), per-object `source` (`palette`, `cv`, `model`, `user`), `drawing_color`, `material_type`, `description`, `original_prompt` (user only). Model prompt and raw response stay in `artifacts/`.

## Decisions
- Fine-tuning or training a vision model is out of scope until repeated measured errors and labeled data justify it.
- AI-generated images are test inputs only; never reported as human drawings or phone photos.
- Next geometry step: SAM 3.1 masks (user decision), compared against Gemma boxes on the same image.

## Testing
- `experiments/sketch_revision/test_pipeline.py` (scale modes, conflicts, frame geometry).
- `experiments/imagegen_probe/test_bridge_check.py` (8 cases incl. one-sided contact, vertical bridge, missing data).
- `experiments/combined_scene_route/verify.py` (22 artifact checks).
