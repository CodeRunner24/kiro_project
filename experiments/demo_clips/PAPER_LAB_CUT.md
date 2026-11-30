# Sketch World · The Paper Lab Cut

[Video](artifacts/lab-cut/sketch-world-paper-lab-1440p60.mp4) · [Player and chapters](artifacts/lab-cut/index.html) · [Contact sheet](artifacts/lab-cut/contact-sheet.png)

The edit follows one map through the paper and phone illustrations, the actual Studio upload, hybrid interpretation, an Unreal overview and a tester walking the route. The phone-style source is a synthetic test fixture, labeled in the opening. The photo hash in [studio-session.json](artifacts/lab-cut/studio-session.json) matches the file uploaded in Chromium. The overhead and the chase camera take use the world created by that Studio session.

The edit uses the Studio's monster SVG, tiled lab and typefaces. The two bridge takes at the end are a separate, labeled example of how the lab measures a revision.

To record a new input, start Studio on port 3025 with SAM 3.1 and Ollama available. Run the browser capture with the correct dimensions for that map.

```powershell
python -u experiments/demo_clips/record_photo_studio.py
python -u experiments/demo_clips/record_photo_studio.py --photo path/to/photo.jpg --size-m 80 60
```

Capture the resulting `studio_...` world using `experiments/rl_video/record.py` at 2560 × 1440 and 60 fps into `artifacts/lab-cut/captures/photo-world`. Capture `unreal-overview.png` with Unreal's orthographic camera for the same fixture. The edit verifies the world ID and image hash before rendering.

```powershell
python -u experiments/demo_clips/make_lab_cut.py
```
