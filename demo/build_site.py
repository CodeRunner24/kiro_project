"""Build the single Sketch World site (Cloudflare Pages) from recorded artifacts.

    python -u demo/build_site.py [--film PATH] [--youtube VIDEO_ID] [--out runtime/site-dist]
    python -u demo/build_site.py --serve 4190      # build, then serve the folder locally

Inputs (all produced by recorded runs, never invented here):
  demo/lab_site/                      page, styles and script
  apps/studio/assets/{lab,fonts}      monster-lab art and OFL fonts
  runtime/frankenstein-demo/pages/    world cards, Unreal captures, market playtest proof (demo/frankenstein.py bundle)
  runtime/frankenstein-demo/presets/  sketches and Studio overlays
  runtime/world-showcase/<world>/     landmark shots (experiments/world_showcase/showcase.py)
  runtime/award-evidence/frankenstein-film/tours/  camera tours (experiments/frankenstein_film/record_world_tour.py)
  runtime/award-evidence/static-demo/ the 16-step recorded Studio walkthrough (R-27)
  .kiro/                              specs, steering, hooks, agent and MCP config shown on the page
Every file in the output stays under the 25 MiB Cloudflare Pages limit.
"""
import argparse
import functools
import http.server
import json
import shutil
import subprocess
import sys
from pathlib import Path

import cv2

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "demo/lab_site"
ASSETS = ROOT / "apps/studio/assets"
PAGES = ROOT / "runtime/frankenstein-demo/pages"
PRESETS = ROOT / "runtime/frankenstein-demo/presets"
SHOWCASE = ROOT / "runtime/world-showcase"
TOURS = ROOT / "runtime/award-evidence/frankenstein-film/tours"
STATIC_DEMO = ROOT / "runtime/award-evidence/static-demo"
DEFAULT_FILM = ROOT / "runtime/award-evidence/frankenstein-film/v2/Sketch-World-Its-Alive-v2.mp4"
REPO = "https://github.com/CodeRunner24/kiro_project"
LIMIT = 25 * 1024 ** 2
FFMPEG = shutil.which("ffmpeg")

PARTS = [
    dict(id="hand", svg="hand", name="Hand", tech="Your drawing",
         what="A top-down map on paper or a tablet: river, bridge, houses, stalls, tents, a red route and a size note such as \"80 m x 60 m\". The red ink is the level's gameplay path.",
         files=["runtime/frankenstein-demo/presets/"], quip="It starts with ink. Red means: walk here."),
    dict(id="eyes", svg="eyes", name="Eyes", tech="OpenCV",
         what="Fast computer vision measures colours, shapes and the red route in meters. It is exact about geometry but does not know what a thatched roof is.",
         files=["apps/sketch_to_world/extract.py"], quip="My eyes measure. They do not understand. That's the brain's job."),
    dict(id="brain", svg="brain", name="Brain", tech="SAM 3.1 + Gemma 4 (local)",
         what="Segment Anything 3.1 cuts each drawn object into a mask, and a local Gemma 4 12B checks the masks against the legend and reads the size note. Gemma never writes a coordinate: geometry always comes from the masks.",
         files=["apps/sketch_to_world/hybrid.py", "apps/studio/pipeline.py"], quip="Fast eyes missed the houses on the parkour map. The brain found all three."),
    dict(id="spine", svg=None, name="Spine", tech="Versioned scene contract",
         what="One JSON scene in meters, validated identically in Python and C++. Every redraw is a new revision; objects keep stable IDs, and your manual edits survive the next drawing.",
         files=["apps/world_mcp/world_store.py", ".kiro/steering/scene-contract.md"], quip="Change the drawing, keep your edits. The spine remembers."),
    dict(id="heart", svg="heart", name="Heart", tech="Unreal Engine 5.8 (C++)",
         what="A C++ world builder turns the scene into actors with collision, CC0 models, day and night lighting, and authored camera paths for the film.",
         files=["unreal/SketchWorld/Source/SketchWorld/SketchWorldBuilder.cpp"], quip="Ba-dum. That's Unreal pumping polygons."),
    dict(id="legs", svg="legs", name="Legs", tech="PPO tester (Stable Baselines3)",
         what="A frozen learned policy walks the red route through CharacterMovement physics, next to a hand-written reference controller. Each test runs fixed seeded starts so before and after are comparable.",
         files=["experiments/rl_sensor/", "apps/world_mcp/playtest_worker.py"], quip="My legs fall in rivers so your players don't."),
    dict(id="arms", svg="arms", name="Arms", tech="Kiro + MCP tools",
         what="The sketch-world MCP server gives Kiro 16 tools: inspect a world, run a playtest, preview a patch, apply it after your approval, and retest. Kiro's Level Doctor agent uses them; Unreal Editor's own MCP server sits next to it.",
         files=["apps/world_mcp/server.py", ".kiro/agents/level-doctor.md", ".kiro/settings/mcp.json"], quip="Kiro moves my arms. It always asks before it changes your level."),
]
GUIDE = {
    "top": "Psst. Press play. I promise the bridge holds… eventually.",
    "creature": "Wake me up: click all seven parts.",
    "worlds": "Pick a sketch. Then press Camera tour — I'm the one walking.",
    "fix": "This is where I fall in. Step 2 is not my fault. Probably.",
    "lab": "The lab is recorded, so nothing here can catch fire.",
    "kiro": "Every file here is the real thing from .kiro/. Click one.",
    "get": "Take me home. I'm house-trained. Mostly.",
}
POKES = ["Ow. That's my bolt.", "I was drawn on paper, you know.", "Ask Kiro, not me — I only walk.",
         "Fun fact: Gemma never picks a coordinate. Masks do.", "One more poke and I'll summon lightning."]


def read(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def jpg(src, dst, width=None, quality=86):
    img = cv2.imread(str(src))
    if img is None:
        raise RuntimeError(f"Cannot read {src}")
    if width and img.shape[1] > width:
        img = cv2.resize(img, (width, round(img.shape[0] * width / img.shape[1])), interpolation=cv2.INTER_AREA)
    dst.parent.mkdir(parents=True, exist_ok=True)
    cv2.imwrite(str(dst), img, [cv2.IMWRITE_JPEG_QUALITY, quality])


def encode(src, dst, *, width=1280, kbps=3200, seconds=None, audio=True, start=0.0):
    dst.parent.mkdir(parents=True, exist_ok=True)
    cmd = [FFMPEG, "-hide_banner", "-loglevel", "error", "-y", "-ss", f"{start:.2f}", "-i", str(src)]
    if seconds:
        cmd += ["-t", f"{seconds:.2f}"]
    cmd += ["-vf", f"scale={width}:-2", "-c:v", "libx264", "-preset", "slow", "-b:v", f"{kbps}k", "-maxrate", f"{int(kbps * 1.2)}k",
            "-bufsize", f"{kbps * 2}k", "-pix_fmt", "yuv420p", "-movflags", "+faststart"]
    cmd += ["-c:a", "aac", "-b:a", "128k"] if audio else ["-an"]
    subprocess.run(cmd + [str(dst)], check=True)
    if dst.stat().st_size >= LIMIT:
        raise RuntimeError(f"{dst} is over the Cloudflare Pages file limit")


def copy_tree(src, dst):
    shutil.copytree(src, dst, dirs_exist_ok=True)


def worlds(out):
    cards = read(PAGES / "worlds.json")
    rows = []
    quips = {"market": "Village Market: the well is a checkpoint. Remember that.",
             "camp": "Night camp. The river and bridge are on the right — I checked.",
             "river": "A winding river and one bridge. Guess where I fall.",
             "rocky": "Rocks, a hill, a fence. Plenty to trip over.",
             "parkour": "Three houses, two stalls, a well. The hybrid brain found them all."}
    for card in cards["worlds"]:
        key = card["id"]
        folder = out / "worlds" / key
        folder.mkdir(parents=True, exist_ok=True)
        preset = PRESETS / key
        jpg(preset / "drawing.png", folder / "drawing.jpg", 1400, 90)
        jpg(preset / "overlay.png", folder / "overlay.jpg", 1400, 88)
        jpg(preset / "drawing.png", folder / "thumb.jpg", 360, 84)
        shots = read(SHOWCASE / key / "shots.json")["shots"]
        overview = next(s for s in shots if s["id"] == "overview")
        jpg(SHOWCASE / key / overview["unreal"], folder / "unreal.jpg", 1600, 88)
        landmarks = []
        for s in shots:
            if s["id"] == "overview":
                continue
            jpg(SHOWCASE / key / s["drawing"], folder / f"{s['id']}-drawn.jpg", 640, 86)
            jpg(SHOWCASE / key / s["unreal"], folder / f"{s['id']}-unreal.jpg", 1600, 86)
            landmarks.append(dict(label=s["label"].split(" (")[0], id=s["id"],
                                  drawing=f"worlds/{key}/{s['id']}-drawn.jpg", unreal=f"worlds/{key}/{s['id']}-unreal.jpg"))
        tour = None
        record = TOURS / f"tour-{key}.json"
        if record.is_file():
            clip = Path(read(record)["clip"])
            encode(clip, out / "media" / f"tour-{key}.mp4", width=1280, kbps=2800, audio=False)
            tour = f"media/tour-{key}.mp4"
        rows.append(dict(id=key, title=card["title"], note=card["note"], source=card["source"], quip=quips.get(key, ""),
                         drawing=f"worlds/{key}/drawing.jpg", overlay=f"worlds/{key}/overlay.jpg", unreal=f"worlds/{key}/unreal.jpg",
                         thumb=f"worlds/{key}/thumb.jpg", tour=tour, landmarks=landmarks))
    proof = cards["proof"]
    copy_tree(PAGES / "proof", out / "proof")
    return rows, proof


def kiro():
    base = ROOT / ".kiro"

    def item(path, note=""):
        rel = path.relative_to(ROOT).as_posix()
        return dict(name=path.parent.name if path.name in ("requirements.md",) else path.stem, path=rel, note=note)

    specs = [item(p, "requirements · design · tasks") for p in sorted(base.glob("specs/*/requirements.md"))]
    steering = [item(p) for p in sorted(base.glob("steering/*.md"))]
    hooks = [item(p) for p in sorted(base.glob("hooks/*.json"))]
    agents = [item(p, "custom agent") for p in sorted(base.glob("agents/*.md"))]
    mcp = [item(base / "settings/mcp.json", "sketch-world + Unreal Editor MCP")]
    groups = [
        dict(title="Specs", text="One folder per feature, each requirement with an ID that commits and tests cite.", items=specs),
        dict(title="Steering", text="The scene contract, evidence rules and engine notes Kiro reads on every task.", items=steering),
        dict(title="Hooks", text="Scene check and Python tests on save, a C++ build reminder, an evidence review when an agent stops.", items=hooks),
        dict(title="Agent + MCP", text="Level Doctor drives Unreal through the sketch-world MCP server and asks before every change.", items=agents + mcp),
    ]
    files = {}
    for g in groups:
        for i in g["items"]:
            text = (ROOT / i["path"]).read_text(encoding="utf-8")
            files[i["path"]] = text if len(text) < 9000 else text[:9000] + "\n…"
    return dict(groups=groups, files=files, featured=".kiro/agents/level-doctor.md")


def lab_tour(out):
    target = out / "tour"
    copy_tree(STATIC_DEMO, target)
    data = read(target / "data.json")
    original = data["run_it_url"]
    data["run_it_url"] = REPO
    (target / "data.json").write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")
    index = (target / "index.html").read_text(encoding="utf-8")
    index = index.replace(f'href="{original}" target="_blank" rel="noopener"', f'href="{REPO}" target="_blank" rel="noopener"')
    index = index.replace('<a class="runit" id="run-it"', '<a class="runit" id="run-it" target="_blank" rel="noopener"')
    (target / "index.html").write_text(index, encoding="utf-8")


def build(out, film, youtube):
    if out.exists():
        shutil.rmtree(out)
    out.mkdir(parents=True)
    for name in ("index.html", "site.css", "site.js", "404.html"):
        if (SRC / name).is_file():
            shutil.copy2(SRC / name, out / name)
    copy_tree(ASSETS / "lab", out / "lab")
    copy_tree(ASSETS / "fonts", out / "fonts")
    print("worlds, landmarks and tours…", flush=True)
    world_rows, proof = worlds(out)
    print("film…", flush=True)
    duration = float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(film)]))
    # Fit the local copy under the per-file limit; YouTube carries the full-quality version.
    budget = int(LIMIT * .88 * 8 / duration / 1000) - 128
    width = 1920 if budget >= 5000 else 1280
    encode(film, out / "media/film.mp4", width=width, kbps=min(budget, 7000))
    encode(film, out / "media/teaser.mp4", width=1280, kbps=2600, seconds=14, audio=False)
    subprocess.run([FFMPEG, "-hide_banner", "-loglevel", "error", "-y", "-ss", "1.2", "-i", str(film), "-frames:v", "1",
                    "-vf", "scale=1280:-2", str(out / "media/film-poster.jpg")], check=True)
    shutil.copy2(out / "media/film-poster.jpg", out / "media/og.jpg")
    print("lab tour…", flush=True)
    lab_tour(out)
    delivery = [c for step in proof for c in step["cases"] if c["name"] == "Delivery Route"]
    facts = [
        dict(value=" → ".join(c["scores"][0]["score"] for c in delivery), label="Delivery route, draw → redraw → Kiro fix (PPO)"),
        dict(value=str(sum(len(w["landmarks"]) for w in world_rows)), label=f"drawn landmarks checked in {len(world_rows)} Unreal worlds"),
        dict(value="15/15", label="held-out gap crossings, BC + PPO tester"),
    ]
    site = dict(
        film=dict(src="media/film.mp4", teaser="media/teaser.mp4", poster="media/film-poster.jpg", youtube_id=youtube,
                  duration_s=round(duration, 1)),
        facts=facts, parts=PARTS, worlds=world_rows, proof=proof, kiro=kiro(), guide=GUIDE, pokes=POKES,
        get=[
            dict(title="Source on GitHub", text="Studio, MCP server, Unreal C++ project, tests and the .kiro folder.", href=REPO),
            dict(title="Windows test build", text="A packaged Unreal player that replays the demo worlds.", href=f"{REPO}/releases"),
            dict(title="Run it locally", text="Windows, Python 3.11, Unreal Engine 5.8.", href=f"{REPO}#quick-start",
                 code="git clone " + REPO + "\ncd kiro_project\npowershell apps/studio/start.ps1"),
        ],
    )
    (out / "site.json").write_text(json.dumps(site, indent=1, ensure_ascii=False), encoding="utf-8")
    big = [p for p in out.rglob("*") if p.is_file() and p.stat().st_size >= LIMIT]
    if big:
        raise RuntimeError(f"Over the Pages limit: {big}")
    files = [p for p in out.rglob("*") if p.is_file()]
    print(f"Site ready · {len(files)} files · {sum(p.stat().st_size for p in files) / 1024 ** 2:.1f} MiB · {out}", flush=True)


def serve(out, port):
    handler = functools.partial(http.server.SimpleHTTPRequestHandler, directory=str(out))
    with http.server.ThreadingHTTPServer(("127.0.0.1", port), handler) as server:
        print(f"Serving http://127.0.0.1:{port}/", flush=True)
        server.serve_forever()


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--film", type=Path, default=DEFAULT_FILM)
    parser.add_argument("--youtube", default=None, help="YouTube video ID; the page embeds it instead of the local file")
    parser.add_argument("--out", type=Path, default=ROOT / "runtime/site-dist")
    parser.add_argument("--serve", type=int, default=0)
    parser.add_argument("--no-build", action="store_true")
    args = parser.parse_args()
    if not FFMPEG:
        sys.exit("FFmpeg is required")
    if not args.no_build:
        build(args.out, args.film, args.youtube)
    if args.serve:
        serve(args.out, args.serve)


if __name__ == "__main__":
    main()
