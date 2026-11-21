"""RESULTS.html (offline, images embedded) from artifacts/r2_ghosts and artifacts/r3_ghosts record.json."""
import base64
import html
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
rows, sheets = [], []
for label in ("r2", "r3"):
    d = HERE / "artifacts" / f"{label}_ghosts"
    r = json.loads((d / "record.json").read_text(encoding="utf-8"))
    rows.append(f"<tr><td>drawing 2-B r{r['revision']}</td><td><code>{r['job']}</code></td><td>{r['recorded']}</td><td>{html.escape(r['controller_kind'])}</td>"
                f"<td><b>{r['label']}</b> ({r['falls']} falls)</td><td>{r['engine_success_lines']} success, {r['engine_fall_lines']} fall</td>"
                f"<td>{'yes' if r['log_matches_summary'] else 'NO'}</td><td>{r['frames']} frames, {r['video_duration_s']} s video, {r['wall_s']} s wall</td>"
                f"<td><code>{r['video']}</code></td></tr>")
    img = base64.b64encode((d / "contact_sheet.png").read_bytes()).decode()
    sheets.append(f"<h3>r{r['revision']}: {r['label']}</h3><p>Engine log lines: <code>{html.escape(', '.join(r['engine_ghost_lines']))}</code></p>"
                  f"<img src='data:image/png;base64,{img}' alt='contact sheet r{r['revision']}'>")
page = f"""<!doctype html><html lang="en"><meta charset="utf-8"><title>R-31 ghost runners</title>
<style>body{{font-family:system-ui,sans-serif;max-width:1640px;margin:24px auto;padding:0 16px;color:#222}}table{{border-collapse:collapse}}
td,th{{border:1px solid #bbb;padding:6px 8px;font-size:14px;vertical-align:top}}img{{max-width:100%}}.note{{background:#fff7e0;padding:10px;border-left:4px solid #e0a800}}</style>
<h1>R-31 ghost runners: 10 recorded runs at once</h1>
<p class="note">These videos are <b>replays of recorded playtest runs, not new runs</b>. Unreal (rendered, -game) loads the recorded scene
(sha256 checked against the job) and moves 10 translucent Kenney testers along the recorded traces of the learned PPO tester
(<code>ppo_jump</code>, BC+PPO). No physics or controller runs during the replay. Drawing 2-B is code-drawn, not a hand drawing or photo.
Rates are 'k/N runs, seed 0' for this world and route only; a fall is not proof that the route is impossible.</p>
<table><tr><th>World</th><th>Job</th><th>Recorded</th><th>Controller</th><th>Recorded result</th><th>Engine ghost log</th><th>Log = summary</th><th>Replay</th><th>Video</th></tr>
{''.join(rows)}</table>
<p>Limits: the 10 runs differ only by a start jitter inside 0.5 m and a deterministic policy, so the ghosts move as one tight group until the
deck end, where 4 of 10 r2 runs fall; the whole-route camera shows them small (about 1.5 m tall at 30-40 m). Video: 15 frames per simulated second,
real time.</p>
<h2>Contact sheets (8 frames each)</h2>{''.join(sheets)}
<p>Produced by <code>experiments/ghost_runners/ghosts.py</code> and <code>make_report.py</code>.</p></html>"""
(HERE / "RESULTS.html").write_text(page, encoding="utf-8")
print("wrote", HERE / "RESULTS.html")
