"""Contact sheet (8 evenly spaced recorded frames, 4 x 2) for each run folder under artifacts/.

    python experiments/rl_video_character/contact_sheet.py <run_folder_name> ...
Frames before the reset (the default map) are skipped using record.json 'frames' (= frames after reset).
"""
import json
import sys
from pathlib import Path

import cv2
import numpy as np

A = Path(__file__).resolve().parent / "artifacts"
for name in sys.argv[1:]:
    run = A / name
    rec = json.loads((run / "record.json").read_text(encoding="utf-8"))
    frames = sorted((run / "frames").glob("frame_*.png"))
    used = frames[len(frames) - rec["frames"]:] if rec.get("frames") else frames
    picks = [used[round(i * (len(used) - 1) / 7)] for i in range(8)]
    tiles = []
    for p in picks:
        im = cv2.resize(cv2.imread(str(p)), (480, 270))
        cv2.putText(im, p.stem, (8, 22), cv2.FONT_HERSHEY_SIMPLEX, .6, (255, 255, 255), 3, cv2.LINE_AA)
        cv2.putText(im, p.stem, (8, 22), cv2.FONT_HERSHEY_SIMPLEX, .6, (20, 20, 20), 1, cv2.LINE_AA)
        tiles.append(im)
    sheet = np.vstack([np.hstack(tiles[:4]), np.hstack(tiles[4:])])
    cv2.imwrite(str(run / "contact_sheet.png"), sheet)
    print(name, rec["result"], rec["simulation_s"], len(used), "frames ->", run / "contact_sheet.png")
