# Photo red-route extraction

Measured on 13 November 2026. This experiment generates known red strokes, decodes uploaded JPEG/PNG/WebP images, detects or accepts explicit map corners, rectifies perspective to 1000 × 750, segments red, thins it and traverses the resulting graph in order. The coordinate mapping is explicitly 100 × 75 m; dimensions are not guessed from the route bounding box or read by OCR.

Five synthetic fixtures cover a straight diagonal, bridge route, non-monotone/backtracking route, smooth curve, and perspective/shadow/noise case. Two separate red strokes and a branched route are rejected; unit tests also reject a closed loop. No real human sketch or phone-camera capture was supplied or tested. The camera-like example is a programmatic distortion of a generated drawing.

The final measured mean bidirectional nearest-centreline errors are 0.545, 0.272, 0.071, 0.631 and 0.916 pixels respectively. P95 errors are below 1.36 px; extraction takes 0.14–0.28 s in this run. These are fixture-specific geometric measurements after calibration, not a general real-photo accuracy claim. Endpoint direction is not inferred: the leftmost endpoint is chosen and the user can reverse it.

Gemma `gemma4:12b` was separately given the rectified bridge and backtracking images, a coordinate contract and no expected points. Mean centreline errors were 16.241 and 35.314 px (1.624 / 3.531 m at the selected scale). Calls took 26.698 s including a 25.187 s cold load, then 1.031 s warm. Raw output, prompt, timing and overlays are preserved. The model was unloaded afterwards. The working upload feature uses CV, not this model's approximate coordinates.

`integration.py` uploaded the distorted JPEG through real Chromium, extracted points, approved the preview, and passed them unchanged to the existing Unreal worker. PPO and the reactive controller both crossed the bridge. The requested first point `[222,310]` became engine metres `[22.2,31.0]`; route length was independently verified as 52.69 m. It also exercised manual corners on a frame-less raster, reversed provenance, rejection of ambiguous input, reload restoration and mobile layout. No JavaScript errors occurred. The integration test took 24.83 s initially and 18.66 s on the final rerun. The legacy drawing UI was separately rerun in 31.75 s.

During verification, a photo-metadata loop was found to overwrite the displayed route length; a regression assertion now compares photo and pointer lengths. A Windows file-sharing collision also interrupted one legacy UI test. Atomic status writes now use unique temporary files and bounded sharing-violation retries; a unit test simulates the collision and the full legacy UI rerun passed. Earlier failed-run logs remain in their run directories. Neither issue changed policy weights or extracted coordinates.

```powershell
python experiments/photo_path/probe.py
# Optional independent model probe; requires local Ollama and gemma4:12b:
python experiments/photo_path/model_probe.py
# With apps/route_lab/server.py running:
python experiments/photo_path/integration.py
python -m unittest discover -s apps/route_lab -p test_photo.py -v
```

`RESULTS.html` is self-contained and embeds inputs, overlays, model comparison and real browser screenshots. `artifacts/summary.json` holds CV metrics; `gemma_comparison.json` holds the separate model measurements; `integration.json` records the real photo→engine run and its ID. `before_app/` is a local pre-edit backup of the UI source files, excluded from Git. `preservation_before.json` contains prior experiment/core source hashes. Every user upload/extraction has its own immutable directory in `apps/route_lab/uploads/`; every engine run remains in `apps/route_lab/runs/`.

References: [OpenCV morphology](https://docs.opencv.org/4.x/d9/d61/tutorial_py_morphological_ops.html), [OpenCV perspective transforms](https://docs.opencv.org/4.x/da/d54/group__imgproc__transform.html). The skeleton ordering rejects long branches instead of inventing a traversal. Quantization spurs of at most eight pixels may be pruned; this and the fixed colour thresholds need validation on real drawings before broader claims.
