"""Edit the 2-minute Sketch World film: hook, paper, five moving-camera worlds, redraw, break and fix, Kiro, close.

    python -u experiments/frankenstein_film/cut_film_v2.py [--kiro-recording PATH]

Sources (all recorded, none staged):
  bridge fall / crossing  experiments/demo_clips/artifacts/cinematic/captures/bridge-{2,3}/  (frozen PPO, seed 0)
  world tours             runtime/award-evidence/frankenstein-film/tours/tour-<world>.json    (record_world_tour.py)
  drawn vs built          runtime/world-showcase/<world>/shots.json                          (world_showcase/showcase.py)
  Studio and redraw       runtime/award-evidence/frankenstein-film/edit/cut_*.mp4            (cut_film.py, first film)
  break and fix           runtime/frankenstein-demo/pages/{worlds.json,proof/}               (demo/frankenstein.py verify)
  Kiro                    .kiro/ files, and a Kiro IDE screen recording when one is given
Music: gothic_score.py (synthesized here). Fonts: Creepster, Fredoka, DejaVu Sans Mono (open licences).
Output: runtime/award-evidence/frankenstein-film/v2/Sketch-World-Its-Alive-v2.mp4 and film-v2.json
"""
import argparse
import hashlib
import json
import shutil
import subprocess
import sys
import textwrap
from pathlib import Path
from timeit import default_timer

import matplotlib
from PIL import Image, ImageEnhance, ImageFont, ImageOps
from tqdm import tqdm

import cut_film as C
from gothic_score import score

ROOT = C.ROOT
OUT = C.HERE / "v2"
OUT.mkdir(parents=True, exist_ok=True)
C.OUT = OUT  # plate() writes its overlays next to this edit
W, H = C.W, C.H
FONTS = ROOT / "apps/studio/assets/fonts"
MONO = Path(matplotlib.__file__).parent / "mpl-data/fonts/ttf/DejaVuSansMono.ttf"
TOURS = C.HERE / "tours"
SHOWCASE = ROOT / "runtime/world-showcase"
PAGES = ROOT / "runtime/frankenstein-demo/pages"
CAPTURES = ROOT / "experiments/demo_clips/artifacts/cinematic/captures"
FIRST = C.HERE / "edit"
SITE = "sketch-world-frankenstein.pages.dev"


def fredoka(size, weight=b"SemiBold"):
    face = ImageFont.truetype(str(FONTS / "Fredoka-wdth-wght.ttf"), size)
    face.set_variation_by_name(weight)
    return face


C.font = fredoka  # replace the Windows system font in the shared plate() helper
read = C.read
LIME, PAPER, COPPER = C.LIME, C.PAPER, C.COPPER
SHOWCASE_OVERRIDE = {}  # (world, entity id) -> newer Unreal frame of the same landmark
NIGHT_LIFT = "eq=brightness=0.05:gamma=1.45:saturation=1.1"  # night renders are brightened for video, as in the first film
WORLD_NAMES = {"market": "Village Market", "camp": "Night Camp", "river": "Winding River", "rocky": "Rocky Trail",
               "parkour": "Marked Course"}


# ---------- boards (stills) ----------
def frame_image(img, size, border=8):
    img = ImageOps.contain(img.convert("RGB"), size, Image.Resampling.LANCZOS)
    return ImageOps.expand(img, border=border, fill="#d9a441")


def split_board(name, world, shot):
    """Drawn crop on paper (left) and the Unreal shot of the same landmark (right)."""
    folder = SHOWCASE / world
    paper, d = C.board()
    drawn = Image.open(folder / shot["drawing"])
    built = Image.open(SHOWCASE_OVERRIDE.get((world, shot["id"]), folder / shot["unreal"]))
    if world == "camp":  # night render, brightened for the video like the night tour shots
        built = ImageEnhance.Brightness(built.convert("RGB")).enhance(1.9 if (world, shot["id"]) not in SHOWCASE_OVERRIDE else 1.45)
    left = ImageOps.expand(ImageOps.contain(drawn.convert("RGB"), (560, 560), Image.Resampling.LANCZOS), border=14, fill="#fbf6ea")
    left = left.rotate(-2.2, expand=True, resample=Image.Resampling.BICUBIC, fillcolor="#11251e")
    paper.paste(left, (120 + (600 - left.width) // 2, 250 + (600 - left.height) // 2))
    right = frame_image(built, (980, 735))
    paper.paste(right, (820, 190 + (760 - right.height) // 2))
    label = shot["label"].split(" (")[0]
    d.text((120, 110), "DRAWN", font=fredoka(30), fill=LIME)
    d.text((820, 110), "BUILT IN UNREAL", font=fredoka(30), fill=LIME)
    d.text((120, 920), label, font=C.monster(76), fill=PAPER)
    d.text((124, 1010), WORLD_NAMES[world], font=fredoka(28, b"Medium"), fill="#bed1bd")
    d.line((740, 520, 790, 520), fill=COPPER, width=6)
    d.polygon([(790, 506), (812, 520), (790, 534)], fill=COPPER)
    path = OUT / f"{name}.png"
    paper.save(path)
    return path


def proof_board(name, step):
    paper, d = C.board()
    trace = frame_image(Image.open(PAGES / step["image"]), (1060, 820))
    paper.paste(trace, (80, 160 + (840 - trace.height) // 2))
    x = 1200
    d.text((x, 150), f"VERSION {step['revision']}", font=fredoka(30), fill=LIME)
    d.text((x - 4, 190), step["title"], font=C.monster(84), fill=PAPER)
    y = 330
    for case in step["cases"]:
        good = case["passed"]
        d.rounded_rectangle((x, y, 1840, y + 150), radius=18, fill="#1c3a2d" if good else "#4a1c1a",
                            outline=LIME if good else "#f2a49b", width=3)
        d.text((x + 26, y + 18), case["name"], font=fredoka(36), fill=PAPER)
        d.text((x + 26, y + 74), "   ".join(f"{s['label']} {s['score']}" for s in case["scores"]),
               font=fredoka(46), fill=LIME if good else "#ffb4a8")
        y += 180
    words = step["note"].split()
    lines, line = [], ""
    for w in words:
        if len(line + " " + w) > 34:
            lines.append(line)
            line = w
        else:
            line = (line + " " + w).strip()
    lines.append(line)
    d.multiline_text((x, y + 20), "\n".join(lines), font=fredoka(30, b"Regular"), fill="#d7e3d3", spacing=10)
    path = OUT / f"{name}.png"
    paper.save(path)
    return path


def file_board(name, rel, title, subtitle, start=0, lines=22, highlight=()):
    """A real file from the repository, shown as an editor pane."""
    text = (ROOT / rel).read_text(encoding="utf-8").splitlines()
    paper, d = C.board()
    d.text((100, 92), "BUILT WITH KIRO", font=fredoka(30), fill=LIME)
    d.text((96, 132), title, font=C.monster(84), fill=PAPER)
    d.text((100, 236), subtitle, font=fredoka(32, b"Regular"), fill="#d7e3d3")
    d.rounded_rectangle((100, 310, 1820, 1010), radius=20, fill="#0c1814", outline=COPPER, width=4)
    d.rounded_rectangle((100, 310, 1820, 362), radius=20, fill="#1d3329")
    d.text((130, 318), rel, font=ImageFont.truetype(str(MONO), 26), fill=LIME)
    mono = ImageFont.truetype(str(MONO), 25)
    y = 382
    for i, line in enumerate(text[start:start + lines], start + 1):
        rows = textwrap.wrap(line, 104, subsequent_indent="    ") or [""]
        if y + 29.5 * len(rows) > 1000:
            break
        if i in highlight:
            d.rectangle((104, y - 3, 1816, y + 29.5 * len(rows) - 2), fill="#2b4a1f")
        d.text((122, y), f"{i:>3}", font=mono, fill="#5e7a69")
        for row in rows:
            d.text((190, y), row, font=mono, fill="#e9f3e3")
            y += 29.5
    path = OUT / f"{name}.png"
    paper.save(path)
    return path


# ---------- clips ----------
def tour_clip(world, shot_name, seconds, offset=0.1, overlay=None, cue=""):
    record = read(TOURS / f"tour-{world}.json")
    starts = dict(record["starts"])
    lift = NIGHT_LIFT if read(ROOT / "runtime/frankenstein-demo/presets" / world / "scene.json").get("time_of_day") == "night" else ""
    return C.Clip(f"{world}-{shot_name}", Path(record["clip"]), seconds, starts[shot_name] / 60 + offset, 1, "ue", overlay, crop=lift, cue=cue)


def landmark_shots(world):
    return [s["name"] for s in read(TOURS / f"tour-{world}.json")["shots"] if s["name"].startswith("landmark-")]


def showcase_shot(world, prefer):
    shots = read(SHOWCASE / world / "shots.json")["shots"]
    return next((s for s in shots if s["type"] == prefer), next(s for s in shots if s["id"] != "overview"))


def pre(name, file, cue=""):
    """A finished shot from the first film (overlay already burnt in)."""
    probe = json.loads(subprocess.check_output([C.FFPROBE, "-v", "error", "-select_streams", "v:0", "-show_entries",
                                                "stream=nb_frames", "-of", "json", str(file)]))
    frames = int(probe["streams"][0]["nb_frames"])
    return C.Clip(name, file, frames / 60, kind="pre", cue=cue)


def still(name, source, seconds, overlay=None, cue=""):
    return C.Clip(name, source, seconds, kind="still", graphics=overlay, cue=cue)


def world_segment(world, prefer, line):
    shots = landmark_shots(world)
    tag = C.plate(f"w-{world}", "FROM SKETCH TO UNREAL", WORLD_NAMES[world], line)
    clips = [tour_clip(world, "establish", 2.6, offset=.5, overlay=tag, cue="whoosh")]
    clips.append(tour_clip(world, shots[0], 2.3, offset=.2))
    clips.append(still(f"split-{world}", split_board(f"split-{world}", world, showcase_shot(world, prefer)), 2.2, cue="pass"))
    if len(shots) > 1:
        clips.append(tour_clip(world, shots[1], 2.1, offset=.3))
    return clips


def build_clips(kiro_recording):
    proof = read(PAGES / "worlds.json")["proof"]
    clips = [
        # Hook: a drawn level, a real Unreal tester, a fall, a fix.
        C.Clip("fall", CAPTURES / "bridge-2/bridge-2.mp4", 4.2, .45, 1, "ue",
               C.plate("fall", "UNREAL PLAYTEST · DRAWN BRIDGE", "It falls in.", "The bridge on the sketch is too short."), cue="thunder"),
        C.Clip("cross", CAPTURES / "bridge-3/bridge-3.mp4", 4.4, 2.2, 1, "ue",
               C.plate("cross", "SAME TESTER · REPAIRED BRIDGE", "It crosses.", "PPO 10 / 10 runs after the repair."), cue="pass"),
        tour_clip("market", "establish", 3.4, offset=0, overlay=C.plate("title", "Frankenstein · Kiroween 2026", "IT'S ALIVE!",
                  "Draw a level. Unreal builds it. A trained tester walks it.", "hook"), cue="alive"),
        still("paper", FIRST / "paper.png", 2.2, cue="paper"),
        pre("activate", FIRST / "cut_05.mp4", cue="switch"),
        pre("read-ink", FIRST / "cut_06.mp4"),
        tour_clip("market", "follow", 3.4, offset=.2, overlay=C.plate("walk", "", "A trained tester walks the red route", "", "corner")),
    ]
    clips += world_segment("market", "well", "Houses, stalls, a well, a windmill.")
    clips += world_segment("camp", "bridge", "Tents, a campfire, a river and its bridge.")
    clips += world_segment("river", "bridge", "A winding river, houses and a tower.")
    clips += world_segment("rocky", "house", "Rocks, a hill, a fenced house.")
    clips += world_segment("parkour", "stall", "Three houses, two stalls, a well.")
    # Redraw keeps your edits (first film, unchanged).
    for i, cue in ((7, "whoosh"), (8, "switch"), (9, "pass"), (10, "paper"), (11, ""), (12, "switch"), (13, "pass")):
        clips.append(pre(f"redraw-{i}", FIRST / f"cut_{i:02}.mp4", cue=cue))
    # Break and fix.
    clips.append(still("proof-1", proof_board("proof-1", proof[0]), 2.6, cue="switch"))
    clips.append(still("proof-2", proof_board("proof-2", proof[1]), 3.0, cue="thunder"))
    if kiro_recording:
        path, marks = kiro_recording
        labels = ["Ask Kiro's Level Doctor", "It previews the smallest fix", "You approve it", "Same seed, retested in Unreal"]
        if marks:
            for i, (at, label) in enumerate(zip(marks, labels)):
                clips.append(C.Clip(f"kiro-{i}", path, 2.8, at, 1, "browser",
                                    C.plate(f"kiro-{i}", "", f"Kiro · {label}", "", "corner"), cue="arc" if i == 0 else "switch"))
        else:
            length = float(subprocess.check_output([C.FFPROBE, "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(path)]))
            clips.append(C.Clip("kiro-session", path, 10.0, 0, max(1.0, length / 10.0), "browser",
                                C.plate("kiro", "", "Kiro Level Doctor · preview, approve, retest", "", "corner"), cue="arc"))
    else:
        clips.append(still("doctor", file_board("doctor", ".kiro/agents/level-doctor.md", "Level Doctor",
                                                "A Kiro custom agent: playtest, preview a patch, ask, apply, retest.",
                                                start=22, lines=13, highlight=(28, 30, 31)), 3.4, cue="arc"))
    clips.append(still("proof-3", proof_board("proof-3", proof[2]), 2.8, cue="pass"))
    for i, cue in ((16, "arc"), (17, ""), (18, "whoosh"), (19, "pass")):
        clips.append(pre(f"retest-{i}", FIRST / f"cut_{i:02}.mp4", cue=cue))
    # Built with Kiro: the real files.
    spec = next(iter(sorted((ROOT / ".kiro/specs/next-phase").glob("requirements.md"))))
    clips += [
        still("kiro-spec", file_board("kiro-spec", spec.relative_to(ROOT).as_posix(), "Specs",
                                      "Every feature has requirement IDs that commits and tests cite.", lines=22), 2.6, cue="switch"),
        still("kiro-steering", file_board("kiro-steering", ".kiro/steering/scene-contract.md", "Steering",
                                          "One scene contract, enforced in Python and C++.", lines=22), 2.6),
        still("kiro-hook", file_board("kiro-hook", ".kiro/hooks/scene-contract-check.json", "Hooks",
                                      "Save a scene, Kiro checks the contract and runs the tests.", lines=20), 2.6, cue="switch"),
        still("kiro-mcp", file_board("kiro-mcp", ".kiro/settings/mcp.json", "MCP",
                                     "Kiro drives the sketch-world tools and Unreal Editor's own MCP server.", lines=20), 2.4),
    ]
    # Close on the night camp.
    clips.append(tour_clip("camp", "establish", 4.6, offset=0, overlay=C.plate(
        "end", "FRANKENSTEIN CATEGORY", "SKETCH WORLD", f"Draw it. Break it. Fix it.  ·  {SITE}", "end"), cue="alive"))
    return clips


def render(clip, out):
    if clip.kind == "pre":
        shutil.copy2(clip.source, out)
        return
    C.transcode(clip, out)


def make(kiro_recording):
    clock = default_timer()
    clips = build_clips(kiro_recording)
    outputs, cues, sections, timeline = [], [], [], 0.0
    for i, clip in enumerate(tqdm(clips, desc="Film v2", unit="shot", file=sys.stdout), 1):
        out = OUT / f"v2_{i:02}.mp4"
        render(clip, out)
        outputs.append(out)
        seconds = round(clip.seconds * 60) / 60
        sections.append(dict(shot=clip.name, kind=clip.kind, start_s=round(timeline, 3), duration_s=round(seconds, 3),
                             source=str(clip.source), take_start_s=round(clip.start, 3)))
        if clip.cue:
            cues.append((timeline + (.1 if clip.cue == "thunder" else 0), clip.cue))
        timeline += seconds
    tape = OUT / "timeline.txt"
    tape.write_text("\n".join(f"file '{p.as_posix()}'" for p in outputs), encoding="utf-8")
    audio = OUT / "gothic-score.wav"
    score(audio, timeline, cues)
    film = OUT / "Sketch-World-Its-Alive-v2.mp4"
    subprocess.run([C.FFMPEG, "-hide_banner", "-loglevel", "error", "-y", "-f", "concat", "-safe", "0", "-i", str(tape), "-i", str(audio),
                    "-map", "0:v", "-map", "1:a", "-vf", "fps=60,setsar=1", "-c:v", "h264_nvenc", "-preset", "p6", "-rc", "vbr", "-cq", "17", "-b:v", "0",
                    "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-af", "loudnorm=I=-15:TP=-1.5:LRA=9",
                    "-ar", "48000", "-movflags", "+faststart", str(film)], check=True)
    digest = hashlib.sha256(film.read_bytes()).hexdigest()
    (OUT / "film-v2.json").write_text(json.dumps(dict(duration_s=round(timeline, 2), film=str(film), film_sha256=digest,
                                                      kiro_recording=str(kiro_recording) if kiro_recording else None,
                                                      cuts=sections, wall_s=round(default_timer() - clock, 1)), indent=2), encoding="utf-8")
    print(f"Film v2 {film} · {timeline:.1f} s · {len(clips)} shots · sha256 {digest[:16]}", flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--kiro-recording", type=Path, help="Kiro IDE screen recording of the Level Doctor session")
    parser.add_argument("--kiro-marks", default="", help="seconds in the recording: prompt,preview,approval,result")
    args = parser.parse_args()
    marks = [float(v) for v in args.kiro_marks.split(",") if v.strip()]
    make((args.kiro_recording, marks) if args.kiro_recording else None)
