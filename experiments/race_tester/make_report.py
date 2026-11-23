"""Build an offline report from the recorded Unreal race artifacts."""

from base64 import b64encode
from html import escape
import json
from pathlib import Path


def main():
    folder = Path(__file__).resolve().parent
    artifacts = folder / "artifacts"
    race = json.loads((artifacts / "race.json").read_text(encoding="utf-8"))
    figures = []
    for filename, caption in (("start_frame.png", "Start of the recorded race"),
                              ("result_frame.png", "Scripted player and replay ghost near the goal")):
        encoded = b64encode((artifacts / filename).read_bytes()).decode("ascii")
        figures.append(f'<figure><img src="data:image/png;base64,{encoded}" alt="{caption}">'
                       f'<figcaption>{caption}</figcaption></figure>')
    report = f"""<!doctype html>
<html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Race the tester · R-33</title>
<style>body{{font:1rem/1.5 system-ui;margin:2rem auto;padding:0 1rem;max-width:70rem;color:#202923;background:#f7f8f1}} main{{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,24rem),1fr));gap:1rem}} figure{{margin:0}} img{{width:100%;height:auto}} code{{overflow-wrap:anywhere}}</style>
<h1>Race the tester</h1>
<p>Recorded Unreal smoke run on {escape(race['world'])}, revision {race['revision']}. The scripted walk probe drove the player slot. The ghost replayed the recorded PPO run from job <code>{escape(race['job'])}</code>, seed {race['seed']}.</p>
<p><code>{escape(race['race_line'])}</code></p>
<main>{''.join(figures)}</main></html>"""
    output = folder / "RESULTS.html"
    output.write_text(report, encoding="utf-8")
    print(f"{output.name}: {len(figures)} embedded Unreal frames; {race['race_line']}")


if __name__ == "__main__":
    main()
