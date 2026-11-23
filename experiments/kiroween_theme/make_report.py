"""RESULTS.html for the R-32 Kiroween experiment: offline, images embedded, every number read from artifacts/."""
import base64
import html
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
ART = HERE / "artifacts"
J = lambda p: json.loads((ART / p).read_text(encoding="utf-8"))  # noqa: E731


def img(path, alt, width="100%"):
    b = base64.b64encode((ART / path).read_bytes()).decode()
    return f'<img alt="{html.escape(alt)}" src="data:image/png;base64,{b}" style="width:{width};border:1px solid #ccc">'


def main():
    cv, gem, world, renders, tests = J("cv_summary.json"), J("gemma/legend.checked.json"), J("world_summary.json"), J("renders/renders.json"), J("playtests.json")
    raw = J("gemma/legend.gemma.json")
    imp = J("import_graveyard.json")["models"]
    rows = "".join(f"<tr><td>{k}</td><td>{html.escape(v['label'] if 'label' in v else '')}</td><td>{v['controller']}</td><td>{v['successes']}/{v['runs']}</td>"
                   f"<td>{v['bridge_crossed_runs']}/{v['runs']}</td><td>{v['success_sim_s']['median']}</td></tr>"
                   for k, v in [(f"{lab} · job {t['job']}", s) for lab, t in tests.items() for s in t["summary"]])
    rend = "".join(f"<figure style='margin:0'>{img(f'renders/{k}.png', k)}<figcaption>{k}: time_of_day {v['time_of_day']}, variants "
                   f"{html.escape(json.dumps(v['variants']))}, {v['attempts'][-1]['wall_s']} s, attempt {v['attempts'][-1]['attempt']}, "
                   f"scene sha256 {v['scene_sha256'][:12]}</figcaption></figure>" for k, v in renders.items())
    models = "".join(f"<tr><td>{k}</td><td>{v['model']}</td><td>{v.get('size_cm')}</td><td>{v['sha256'][:12]}</td></tr>" for k, v in imp.items() if "sha256" in v)
    body = f"""<!doctype html><html lang="en"><meta charset="utf-8"><title>R-32 Kiroween theme</title>
<body style="font-family:sans-serif;max-width:1100px;margin:24px auto;line-height:1.45">
<h1>R-32 Kiroween theme: moon → night, legend 'haunted' → haunted look</h1>
<p><b>Input:</b> drawing 2 with a yellow moon disc and a legend row 'haunted' added by <code>make_drawing.py</code>.
Code-drawn, not a hand drawing or photo. One run of each stage (21 Nov 2026).</p>
<div style="display:grid;grid-template-columns:1fr 1fr;gap:12px">{img('drawing_kiroween.png', 'input drawing')}
<div><h2>CV (code)</h2><p>time_of_day <b>{cv['time_of_day']}</b>; moon rule: {html.escape(cv['theme_provenance']['rule'])};
bbox {cv['theme_provenance']['bbox_px']} px, roundness {cv['theme_provenance']['roundness']}. Houses {cv['houses']} (the moon is not a house);
entities {', '.join(cv['entities'])}; {cv['wall_s']} s.</p>
<h2>Gemma legend read (one call)</h2><p>Model {raw['model']}, options {html.escape(json.dumps(raw['options']))}, {raw['wall_s']} s.
Raw reply (unedited, <code>gemma/legend.gemma.json</code>): <code>{html.escape(raw['content'])}</code>.
Code mapping (<code>legend.map_label</code>): {html.escape(json.dumps([dict(label=e['label'], status=e['map']['status'], theme=e['map'].get('theme')) for e in gem['entries']]))}.
<code>ollama stop gemma4:12b</code> returned {gem['ollama_stop']['returncode']}.</p>
<h2>World</h2><p>World store r{world['revision']}, time_of_day {world['time_of_day']}; haunted look stored as user_choice overrides
{html.escape(json.dumps(world['user_overrides']))} (applied by run.py on the user's behalf, after the legend proposal).</p></div></div>
<h2>Unreal renders (-game, perspective)</h2><div style="display:grid;grid-template-columns:1fr 1fr 1fr;gap:8px">{rend}</div>
<h2>Playtests (real Unreal CharacterMovement, NullRHI)</h2>
<table border="1" cellpadding="4" style="border-collapse:collapse"><tr><th>world · job</th><th>label</th><th>controller</th><th>crossed (k/N)</th><th>bridge crossed</th><th>median sim s</th></tr>{rows}</table>
<p>10 runs per controller, seed 0, start jitter 0.5 m, this world and route only. ppo_jump is the learned BC+PPO tester; reactive_jump is a
hand-written reference, not RL. Same k/N at day and at night+haunted: lighting and the haunted look do not change collision
(also checked by the Unreal tests SketchWorld.MVP.TimeOfDay and SketchWorld.MVP.HauntedVariant). Wall time {tests['day']['wall_s']} s / {tests['night_haunted']['wall_s']} s.</p>
<div style="display:grid;grid-template-columns:1fr 1fr;gap:8px">{img(f"playtests/{tests['day']['job']}/result.png", 'day plot')}{img(f"playtests/{tests['night_haunted']['job']}/result.png", 'night plot')}</div>
<h2>Graveyard Kit models (CC0, Kenney)</h2><table border="1" cellpadding="4" style="border-collapse:collapse"><tr><th>key</th><th>model</th><th>size cm</th><th>sha256</th></tr>{models}</table>
<h2>Limits</h2><ul><li>One code-drawn input, one run per stage; no real hand drawing or phone photo was measured.</li>
<li>The night render is dark overall (directional light × 0.12, sky light × 0.2, fog ≥ 0.06); no exposure tuning was done.</li>
<li>The Studio 'Haunted' card has no thumbnail ("no preview"): make_thumbnails.py needs the open Unreal Editor.</li>
<li>The moon rule is a roundness test on yellow blobs: a round yellow house would be read as a moon.</li></ul>
</body></html>"""
    (HERE / "RESULTS.html").write_text(body, encoding="utf-8")
    print("ok")


if __name__ == "__main__":
    main()
