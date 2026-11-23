# Drawing v3: curved river, outlines, identity across revisions (R-12, R-13, R-14)

**Inputs are code-drawn synthetic images** (`make_drawings.py`), not hand drawings or phone photos.
Their true geometry is known (`artifacts/truth.json`), so every extraction number below is a code
measurement against that truth. World results come from Unreal (render PNGs, playtest `result.json`).
Turkish report with embedded images: `RESULTS.html`.

## Inputs

- `drawing_v3_a.png` (1000 x 750 px, world 60 m x 40 m, also written on the image): S-curve river with
  a constant horizontal width of 6 m, a 14 m tan bridge, two similar yellow houses with tan roofs, a concave
  L-shaped green forest, a kidney-shaped blue lake, a brown road and a red route over the bridge.
- `drawing_v3_b.png`: the same drawing, except that near the bridge the river curve shifts 1 m left and the
  river widens from 6 m to 9 m, and the right house moves 1.5 m down.

## Method

```
python experiments/drawing_v3/make_drawings.py
python experiments/drawing_v3/run.py cv         # build_scene on a and b, world [60, 40]
python experiments/drawing_v3/run.py hybrid     # SAM 3.1 + gemma4:12b on a, then ollama stop gemma4:12b
python experiments/drawing_v3/run.py world      # fixture Content/Scenes/drawing_v3_a.json -> world 'drawing_v3' r1 -> render -> playtest
python experiments/drawing_v3/run.py revision   # revision.diff(r1, scene b) -> preview -> apply r2 -> render -> playtest
python experiments/drawing_v3/run.py render r2  # re-render (used once, see "Render bug found")
python experiments/drawing_v3/run.py report     # RESULTS.html
```

- Centerline error: distance from 161 true centerline samples (every 0.25 m in y) to the extracted polyline.
- Region IoU: the footprint Unreal builds (the `outline_m` polygon, or the bbox ellipse when there is none),
  rasterized at image resolution and compared with the true mask.
- Identity: each match from `revision.diff` is checked against the truth object behind the old and the new entity.
- Playtests: `Playtests` with controller `both` (ppo = frozen learned PPO policy; reactive = hand-written
  reference, not RL), Unreal NullRHI, reset seed 0, PPO deterministic, 1 run per revision.

## Measured results (1 run each, 19 Nov 2026)

| Run | River model | Centerline mean / max error | Width (true) | Forest IoU | Lake IoU | House center error | Bridge length error | Time |
|---|---|---|---|---|---|---|---|---|
| CV a | path_m, 10 points | 0.125 / 0.358 m | 6.00 m (6) | 0.912 (13-pt outline) | 0.887 (11-pt outline) | 0.057, 0.061 m | 0.02 m | 0.501 s |
| CV b | path_m, 10 points | 0.123 / 0.339 m | 9.00 m (9) | 0.912 | 0.887 | 0.057, 0.056 m | 0.02 m | 0.472 s |
| Hybrid a | path_m, 10 points | 0.13 / 0.33 m | 5.94 m (6) | **0.044** (34-pt outline) | 0.596 (24-pt outline) | 0.054, 0.061 m | 0.02 m | 57.0 s |

Without an outline (bbox ellipse only) the CV forest would score IoU 0.474 and the CV lake 0.685.

Hybrid run: SAM load + image 16.08 s, Gemma verify 25.76 s. On this flat-colour input the SAM text prompts
found only the two houses; the river, forest and lake masks came from SAM box prompts on Gemma's "missing"
boxes. The forest box mask covered the paper around the green blob instead of the blob (see
`artifacts/overlay_hybrid_a.png`), which is why its IoU is 0.044. Raw SAM/Gemma files are untouched in
`artifacts/hybrid_a/`; the derived scene is `artifacts/scene_hybrid_a.checked.json`. After the run
`ollama ps` listed no model.

Revision a -> b (`artifacts/revision/`, `measure.json` key `identity_a_to_b`): 7/7 matches correct, 0 ambiguous,
0 adds, 0 deletes. Ops: update `river_1` (center_m, path_m, size_m, width_m) and update `house_1` (center_m).
The patch was applied as r2.

| Revision | 2D bridge check (land past the banks) | ppo | reactive (not RL) | Playtest wall time |
|---|---|---|---|---|
| r1 | river 6.0 m; 3.643 m west, 4.337 m east | success 15/15, 11.067 sim s | success 15/15, 10.933 sim s | 18.0 s |
| r2 | river 9.0 m; 1.14 m west, 3.84 m east | success 15/15, 11.067 sim s | success 15/15, 10.933 sim s | 15.1 s |

Both controllers had the floor sequence `terrain_1 -> bridge_1 -> terrain_1` with `bridge_1` crossed
(entry, deck, exit) in both revisions. Unreal renders: `artifacts/render_r1/` (39.9 s) and `artifacts/render_r2/` (25.8 s).

## Render bug found

The first r2 render (`artifacts/render_r2_attempt1_stale/`) was an empty sky. A fresh `-game` process starts
at revision 0, and `ASketchWorldBuilder::ApplyJson` rejects a scene with revision 2 / base 1 as stale.
`apps/studio/pipeline.render` had the same problem for every Studio revision. Both now write the render
copy as revision 1 / base 0 with the same entities.

## House height from a written note (stretch, `notes_run.py`)

`artifacts/drawing_v3_note.png` is drawing a with the code-drawn text `H 6 m` under house_1. One
`notes.read_notes` call to gemma4:12b (temperature 0, seed 42, 11.3 s) read both notes exactly
(`H 6 m`, `WORLD: 60 m x 40 m`); `parse_height` gave 6.0 m and ignored the world-size note. The model's box
for `H 6 m` was centered 3.35 m below the drawn text, 8.45 m from house_1, so the nearest-house rule
(≤ 8 m) made **no suggestion** (expected: house_1, 6 m). Raw output: `artifacts/notes/notes.gemma.json`;
derived: `artifacts/notes/notes.checked.json`. Not re-run or re-tuned after looking at this result.
The scene is never changed by this step; a suggestion needs user confirmation. `ollama ps` was empty afterwards.

## Limits

- Clean synthetic colours only; no hand drawing or photo was measured here.
- The river centerline must be monotonic in y, and the width is one constant (`width_m` = median row width).
  Unreal builds the banks as horizontal slices, so they are stepped.
- Outlines have at most 64 points. A region whose bbox ellipse already fits (IoU >= 0.9) gets no outline.
- The hybrid path is weak on this input (forest IoU 0.044, lake 0.596). The CV path is better here.
- The curved river's visual water boxes extend a little past the bottom map edge in the render (no collision).
- One run per measurement; no generalization claim.
