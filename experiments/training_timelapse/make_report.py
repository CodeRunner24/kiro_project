"""RESULTS.html (offline, images embedded) from artifacts/summary.json; a 3 x 3 sheet with the middle frame of each rendered clip."""
import base64
import html
import json
from pathlib import Path

import cv2
import numpy as np

HERE = Path(__file__).resolve().parent
A = HERE / "artifacts"
s = json.loads((A / "summary.json").read_text(encoding="utf-8"))
frames = sorted((A / "rendered" / "frames").glob("frame_*.png"))
if frames:  # raw frames are git-ignored: the sheet is rebuilt only where the run happened
    tiles = []
    for c in s["render"]["clips"]:
        im = cv2.resize(cv2.imread(str(frames[(c["start_frame"] + c["end_frame"]) // 2]))[:, 160:1120], (400, 300))
        for col, w in (((255, 255, 255), 3), ((20, 20, 20), 1)):
            cv2.putText(im, c["label"][:52], (6, 20), cv2.FONT_HERSHEY_SIMPLEX, .42, col, w, cv2.LINE_AA)
        tiles.append(im)
    cv2.imwrite(str(A / "timelapse_sheet.png"), np.vstack([np.hstack(tiles[i:i + 3]) for i in range(0, 9, 3)]))
rows = "".join(
    f"<tr><td>{i + 1}</td><td>{html.escape(r['name'])}</td><td><code>{r['file']}</code><br><small>{r['sha256'][:16]}</small></td>"
    f"<td>{html.escape(r['trained'])}</td><td>{r['num_timesteps']:,}</td><td>{'move + jump' if r['jump_action'] else 'move only'}</td>"
    f"<td><b>{r['label']}</b></td><td>{r['falls']}</td><td>{r['timeouts']}</td><td>{r['jumps']}</td><td>{r['wall_s']} s</td>"
    f"<td>{c['result']} ({c['simulation_s']} s)</td></tr>"
    for i, (r, c) in enumerate(zip(s["checkpoints"], s["render"]["clips"])))
img = base64.b64encode((A / "timelapse_sheet.png").read_bytes()).decode()
page = f"""<!doctype html><html lang="en"><meta charset="utf-8"><title>R-31 training time-lapse</title>
<style>body{{font-family:system-ui,sans-serif;max-width:1300px;margin:24px auto;padding:0 16px;color:#222}}table{{border-collapse:collapse}}
td,th{{border:1px solid #bbb;padding:6px 8px;font-size:14px;vertical-align:top}}img{{max-width:100%}}.note{{background:#fff7e0;padding:10px;border-left:4px solid #e0a800}}</style>
<h1>R-31 training time-lapse on gap_bridge</h1>
<p class="note">World: <code>gap_bridge.json</code>, a code-written fixture (not a drawing): a 10 m river and two bridge decks with a 1.6 m gap.
Each saved checkpoint ran {s['runs_per_checkpoint']} times in Unreal (NullRHI, seed {s['seed']}, run 0 at the drawn start, runs 1-9 jittered inside 0.5 m),
then once more rendered for the video. Nothing was trained here. The walk-only checkpoints were trained on the rl_sensor worlds, not on gap_bridge.
The jump came from behaviour cloning of the hand-written <code>reactive_jump</code> reference (not RL), then PPO. Rates are for this world and route only.</p>
<table><tr><th>#</th><th>Checkpoint</th><th>File</th><th>How it was trained</th><th>PPO steps</th><th>Action</th><th>Crossed</th><th>Falls</th><th>Timeouts</th>
<th>Jumps (10 runs)</th><th>Wall (10 runs)</th><th>Rendered run 0</th></tr>{rows}</table>
<p><b>Finding.</b> On this world the walk-only checkpoints already cross 2-7 of 10 runs without ever jumping, and the count does not rise
steadily with training (6, 2, 2, 7, 7, 5 of 10). Unreal CharacterMovement can carry a walking tester over the 1.6 m gap from deck to deck in some starts.
PPO with a jump action and no demonstrations: 7/10, 0 jumps. Behaviour cloning and BC + PPO: 10/10 with one jump per run. So this video shows
real checkpoints and the measured counts; it is not a clean 'falls first, then learns to jump' curve, and it must not be narrated as one.</p>
<p>Timings: measure {s['measure_wall_s']} s wall for {len(s['checkpoints'])} x {s['runs_per_checkpoint']} runs (one Unreal process);
render {s['render']['wall_s']} s wall, {s['render']['frames']} frames, engine crashes before success: {len(s['render']['engine_crashes_before_success'])}.
Video <code>{s['video']}</code>: {s['video_duration_s']} s at {s['video_speed']}x speed.</p>
<h2>Middle frame of each rendered clip</h2><img src="data:image/png;base64,{img}" alt="time-lapse sheet">
<p>Produced by <code>experiments/training_timelapse/run.py</code> and <code>make_report.py</code>.</p></html>"""
(HERE / "RESULTS.html").write_text(page, encoding="utf-8")
print("wrote", HERE / "RESULTS.html")
