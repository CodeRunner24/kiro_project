"""Offline HTML report for the MCP bridge loop (images embedded)."""
import base64
import html
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
A = HERE / "artifacts"
summary = json.loads((A / "summary.json").read_text(encoding="utf-8"))
transcript = json.loads((A / "transcript.json").read_text(encoding="utf-8"))
img = lambda n: "data:image/png;base64," + base64.b64encode((A / n).read_bytes()).decode()
steps = {"1_baseline": "1. Baseline: river 12 m, bridge 18 m",
         "2_wide_river": "2. Patch: river widened to 22 m (bridge unchanged)",
         "3_longer_bridge": "3. Patch: bridge lengthened to 28 m (22 m precheck minimum + 6 m)"}
rows = ""
for label, results in summary["playtests"].items():
    for r in results:
        crossed = ", ".join(f"{c['bridge']}: {'yes' if c['crossed'] else 'no'}" for c in r["bridge_crossings"])
        rows += (f"<tr><td>{html.escape(steps[label])}</td><td>{r['controller']}</td><td class='{r['result']}'>{r['result']}</td>"
                 f"<td>{r['simulation_s']:.2f}</td><td>{' → '.join(r['floor_sequence'])}</td><td>{crossed}</td>"
                 f"<td>{', '.join(f'{v:.1f}' for v in r['final_position_m'])}</td></tr>")
calls = "".join(f"<tr><td>{i + 1}</td><td><code>{html.escape(c['tool'])}</code></td><td><pre>{html.escape(json.dumps(c['arguments'], ensure_ascii=False))}</pre></td>"
                f"<td>{c.get('seconds', '')}</td></tr>" for i, c in enumerate(transcript))
figs = "".join(f"<figure><img src='{img(k + '.png')}'><figcaption>{html.escape(v)}</figcaption></figure>" for k, v in steps.items())
page = f"""<!doctype html><html lang="en"><meta charset="utf-8"><title>MCP bridge loop — real Unreal</title>
<style>body{{font:16px system-ui;max-width:1200px;margin:30px auto;padding:0 20px;color:#1d2b33}}table{{border-collapse:collapse;width:100%;margin:12px 0}}
td,th{{border:1px solid #c5d0d6;padding:7px;vertical-align:top}}th{{background:#eef3f5}}.success{{color:#1d7a3a;font-weight:600}}.fall{{color:#b3261e;font-weight:600}}
figure{{display:inline-block;width:32%;margin:0 0.5% 10px}}img{{width:100%;border:1px solid #ccd}}pre{{margin:0;white-space:pre-wrap;font-size:12px}}.note{{background:#fff7e0;padding:10px 14px;border-left:4px solid #e0a800}}</style>
<h1>Kiro MCP tools → real Unreal playtest loop</h1>
<p>World <code>{summary['world']}</code>, {summary['revisions']} revisions, total wall time {summary['wall_s']} s.
The same route was walked after each patch by two controllers in Unreal CharacterMovement (NullRHI): the frozen sensor <b>PPO</b> policy and a hand-written <b>reactive</b> reference controller (not RL).</p>
<p class="note">Client: {html.escape(summary['client'])}. It calls the exact MCP tools the Kiro agent uses. A manual edit (house_1 material → stone) was recorded first; after both patches the house material is <b>{summary['house_material_after']}</b>.
Results are one run per controller per scene (deterministic policy, fixed start); they are not success rates.</p>
<h2>Engine results</h2><table><tr><th>Scene</th><th>Controller</th><th>Result</th><th>Sim s</th><th>Floor sequence</th><th>Bridge entry→deck→exit</th><th>Final position (m)</th></tr>{rows}</table>
{figs}
<h2>MCP calls (full responses in artifacts/transcript.json)</h2><table><tr><th>#</th><th>Tool</th><th>Arguments</th><th>s</th></tr>{calls}</table>
<h2>Limits</h2><ul><li>Scenes are the hand-authored 100 × 75 m MVP family (straight river, box bridge). Not generated from a drawing in this run.</li>
<li>The first playtest includes engine start-up; each playtest starts a fresh Unreal process.</li>
<li>bridge_checks are 2D prechecks; the crossing column comes from engine floor contacts.</li></ul></html>"""
(HERE / "RESULTS.html").write_text(page, encoding="utf-8")
print("wrote", HERE / "RESULTS.html")
