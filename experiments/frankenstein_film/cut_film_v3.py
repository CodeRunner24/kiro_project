"""Edit the narrated Sketch World film (v3): cinematic Unreal takes, English voice-over, gothic score, Kiro on screen.

    python -u experiments/frankenstein_film/cut_film_v3.py [--kiro-recording PATH --kiro-marks prompt,preview,approval,result]

Inputs
  tours/tour-<name>.json   cinematic takes from record_world_tour.py (worlds, bridge-r2 fall, bridge-r3 crossing)
  unreal-<rev>.json        house sequence takes from record_unreal.py (house-original, house-edit, redraw)
  browser/session.json     recorded Studio session (first film)
  v2/vo/vo.json            voice-over lines from narration.py (Kokoro, local)
Each section starts on its narration line; the score ducks under the voice.
Output: runtime/award-evidence/frankenstein-film/v3/Sketch-World-Its-Alive.mp4 and film-v3.json
"""
import argparse
import hashlib
import json
import math
import subprocess
import sys
import wave
from pathlib import Path
from timeit import default_timer

import numpy as np
from PIL import Image, ImageFont
from scipy.signal import resample_poly
from tqdm import tqdm

import cut_film as C
import cut_film_v2 as V
from gothic_score import score

OUT = C.HERE / "v3"
OUT.mkdir(parents=True, exist_ok=True)
C.OUT = V.OUT = OUT
ROOT, W, H = C.ROOT, C.W, C.H
read = C.read
TOURS = C.HERE / "tours"
VO = C.HERE / "v2/vo"
LIME, PAPER, COPPER = C.LIME, C.PAPER, C.COPPER
SITE = V.SITE
RATE = 48000


# ---------- clips ----------
def take(name, shot_name, seconds, offset=.1, overlay=None, cue="", night=False):
    record = read(TOURS / f"tour-{name}.json")
    start = dict(record["starts"])[shot_name] / 60 + offset
    return C.Clip(f"{name}-{shot_name}", Path(record["clip"]), seconds, start, 1, "ue", overlay,
                  crop=V.NIGHT_LIFT if night else "", cue=cue)


def tour_still(world, shot):
    """A frame from the cinematic tour at the same landmark, so drawn-vs-built boards show the new Unreal look."""
    record = read(TOURS / f"tour-{world}.json")
    name = f"landmark-{shot['id']}"
    starts = dict(record["starts"])
    if name not in starts:
        return None
    seconds = next(s["seconds"] for s in record["shots"] if s["name"] == name)
    out = OUT / f"still-{world}-{shot['id']}.png"
    subprocess.run([C.FFMPEG, "-hide_banner", "-loglevel", "error", "-y", "-ss", f"{starts[name] / 60 + seconds * .55:.3f}",
                    "-i", record["clip"], "-frames:v", "1", str(out)], check=True)
    return out


def split(world, prefer):
    shot = V.showcase_shot(world, prefer)
    frame = tour_still(world, shot)
    if frame is not None:
        V.SHOWCASE_OVERRIDE[(world, shot["id"])] = frame
    return V.still(f"split-{world}", V.split_board(f"split-{world}", world, shot), 2.2, cue="pass")


def slowmo(clip, speed):
    clip.speed = speed
    clip.name += "-slow"
    return clip


def world_take(world, shot_name, seconds, offset=.1, overlay=None, cue=""):
    night = read(ROOT / f"runtime/frankenstein-demo/presets/{world}/scene.json").get("time_of_day") == "night"
    return take(world, shot_name, seconds, offset, overlay, cue, night)


def landmarks(world):
    return [s["name"] for s in read(TOURS / f"tour-{world}.json")["shots"] if s["name"].startswith("landmark-")]


def scroll_board(name, rel, title, subtitle, highlight=(), start=0, lines=60):
    """A real repository file in an editor pane whose code scrolls during the shot (kind 'scroll')."""
    text = (ROOT / rel).read_text(encoding="utf-8").splitlines()[start:start + lines]
    paper, d = C.board()
    d.text((100, 92), "BUILT WITH KIRO", font=V.fredoka(30), fill=LIME)
    d.text((96, 132), title, font=C.monster(84), fill=PAPER)
    d.text((100, 236), subtitle, font=V.fredoka(32, b"Regular"), fill="#d7e3d3")
    d.rounded_rectangle((100, 310, 1820, 1010), radius=20, fill="#0c1814", outline=COPPER, width=4)
    d.rounded_rectangle((100, 310, 1820, 362), radius=20, fill="#1d3329")
    d.text((130, 318), rel, font=ImageFont.truetype(str(V.MONO), 26), fill=LIME)
    base = OUT / f"{name}-base.png"
    paper.save(base)
    mono = ImageFont.truetype(str(V.MONO), 25)
    rows = []
    for i, line in enumerate(text, start + 1):
        wrapped = V.textwrap.wrap(line, 104, subsequent_indent="    ") or [""]
        rows += [(i if k == 0 else None, row, i in highlight) for k, row in enumerate(wrapped)]
    code = Image.new("RGB", (1700, max(640, 30 * len(rows) + 40)), "#0c1814")
    cd = __import__("PIL.ImageDraw", fromlist=["ImageDraw"]).Draw(code)
    for n, (num, row, hot) in enumerate(rows):
        y = 16 + n * 30
        if hot:
            cd.rectangle((0, y - 3, 1700, y + 27), fill="#2b4a1f")
        if num is not None:
            cd.text((12, y), f"{num:>3}", font=mono, fill="#5e7a69")
        cd.text((80, y), row, font=mono, fill="#e9f3e3")
    panel = OUT / f"{name}-code.png"
    code.save(panel)
    return base, panel


def scroll(name, base_panel, seconds, cue=""):
    clip = C.Clip(name, base_panel[0], seconds, kind="scroll", cue=cue)
    clip.graphics = base_panel[1]
    return clip


def render(clip, out):
    if clip.kind == "frames":
        subprocess.run([C.FFMPEG, "-hide_banner", "-loglevel", "error", "-y", "-framerate", "60", "-i", str(clip.source / "%04d.png"),
                        "-frames:v", str(round(clip.seconds * 60)), "-c:v", "h264_nvenc", "-preset", "p5", "-rc", "vbr", "-cq", "16",
                        "-b:v", "0", "-pix_fmt", "yuv420p", str(out)], check=True)
        return
    if clip.kind != "scroll":
        C.transcode(clip, out)
        return
    frames = round(clip.seconds * 60)
    view_h = 636
    expr = f"min(max(ih-{view_h},0),max(ih-{view_h},0)*max(0,t-0.6)/{max(clip.seconds - 1.2, .5):.3f})"
    cmd = [C.FFMPEG, "-hide_banner", "-loglevel", "error", "-y", "-loop", "1", "-framerate", "60", "-i", str(clip.source),
           "-loop", "1", "-framerate", "60", "-i", str(clip.graphics), "-filter_complex",
           f"[1:v]crop=1700:{view_h}:0:'{expr}'[c];[0:v][c]overlay=110:368,format=yuv420p[v]", "-map", "[v]",
           "-frames:v", str(frames), "-an", "-c:v", "h264_nvenc", "-preset", "p5", "-rc", "vbr", "-cq", "16", "-b:v", "0",
           str(out)]
    subprocess.run(cmd, check=True)



# ---------- Kiro evidence boards (animated, from recorded data) ----------
KIRO_USAGE = ROOT / "docs/kiro_usage.json"
MCP_SESSION = ROOT / "experiments/kiro_mcp_session"


def frames_clip(name, seconds, draw, cue=""):
    """Render an animated board frame by frame: draw(t, seconds) -> PIL image."""
    folder = OUT / f"{name}-frames"
    folder.mkdir(exist_ok=True)
    for f in range(round(seconds * 60)):
        draw(f / 60, seconds).save(folder / f"{f:04d}.png", compress_level=1)
    return C.Clip(name, folder, seconds, kind="frames", cue=cue)


def ease(x):
    x = min(max(x, 0), 1)
    return 1 - (1 - x) ** 3


def head(d, kicker, title, sub=""):
    d.text((100, 92), kicker, font=V.fredoka(30), fill=LIME)
    d.text((96, 132), title, font=C.monster(80), fill=PAPER)
    if sub:
        d.text((100, 232), sub, font=V.fredoka(30, b"Regular"), fill="#d7e3d3")


def mcp_board():
    shot = V.frame_image(Image.open(MCP_SESSION / "artifacts/editor_perspective_r1.png").convert("RGB"), (900, 560))
    mono = ImageFont.truetype(str(V.MONO), 26)
    calls = [("create_world", "kiro_agent_v3 from drawing_v3_a", "revision 1, 8 entities"),
             ("sync_to_editor", "kiro_agent_v3", "actors in the open Unreal Editor, verified"),
             ("capture_editor_view", "perspective", "engine viewport, right"),
             ("run_playtest", "both_jump on the drawn route", "job 3587d111"),
             ("get_playtest", "3587d111", "PPO 1/1, reference 1/1, bridge crossed")]

    def draw(t, total):
        paper, d = C.board()
        head(d, "BUILT WITH KIRO / MCP", "A Kiro agent drives Unreal", "Real tool calls from a Kiro workflow session, 19 Nov 2026.")
        paper.paste(shot, (930, 300))
        d.text((936, 300 + shot.height + 14), "Unreal Editor viewport, captured by the Kiro agent", font=V.fredoka(24, b"Regular"), fill="#bed1bd")
        for i, (tool, args, result) in enumerate(calls):
            a = ease((t - .3 - i * .7) / .35)
            if a <= 0:
                continue
            y = 320 + i * 128
            x = 100 - round((1 - a) * 40)
            d.rounded_rectangle((x, y, x + 780, y + 108), radius=14, fill="#16301f", outline=LIME if a >= 1 else "#2f4a3a", width=2)
            d.ellipse((x + 20, y + 22, x + 46, y + 48), fill=LIME)
            d.line((x + 26, y + 36, x + 32, y + 42, x + 41, y + 28), fill="#12261c", width=4)
            d.text((x + 62, y + 18), tool, font=mono, fill=LIME)
            d.text((x + 62 + mono.getlength(tool) + 14, y + 20), f"({args})", font=V.fredoka(22, b"Regular"), fill="#9fb5a4")
            d.text((x + 62, y + 62), result, font=V.fredoka(26, b"Medium"), fill=PAPER)
        return paper
    return draw


def stats_board():
    u = read(KIRO_USAGE)
    tools = u["tool_calls_by_kind"]
    numbers = [(u["sessions"], "Kiro sessions"), (len(u["workflows"]), "autonomous workflows"),
               (u["agent_tool_calls"], "agent actions"), (u["hook_runs"], "hook runs")]
    detail = (f"{tools.get('Read File', 0):,} file reads, {tools.get('Replace in File', 0):,} edits, {tools.get('Run Command', 0):,} commands, "
              f"{u['steering_inclusions']} steering loads")
    hooks = ", ".join(f"{n} {k}" for k, n in u["hook_runs_by_hook"].items())

    def draw(t, total):
        paper, d = C.board()
        head(d, "BUILT WITH KIRO", "Kiro by the numbers", f"From Kiro's own session logs, {u['first_day']} to {u['last_day']}.")
        for i, (value, label) in enumerate(numbers):
            x = 100 + i * 440
            shown = round(value * ease((t - .2 - i * .15) / 1.6))
            d.rounded_rectangle((x, 330, x + 400, 620), radius=22, fill="#16301f", outline=COPPER, width=3)
            d.text((x + 30, 360), f"{shown:,}", font=C.monster(120), fill=LIME)
            d.text((x + 34, 540), label, font=V.fredoka(32), fill=PAPER)
        if t > 1.6:
            d.text((100, 680), detail, font=V.fredoka(30, b"Regular"), fill="#d7e3d3")
            d.text((100, 740), "Hooks: " + hooks, font=V.fredoka(26, b"Regular"), fill="#bed1bd")
        return paper
    return draw


def workflow_board():
    u = read(KIRO_USAGE)
    rows = []
    for folder in sorted((ROOT / "docs/kiro_workflow").glob("*/verdict.json")):
        feats = folder.parent / "features"
        features = len(list(feats.glob("FEAT-*.json"))) if feats.is_dir() else 0
        rows.append((folder.parent.name, features, u["workflow_verdicts"].get(folder.parent.name, ""), (folder.parent / "plan.md").is_file()))
    names = {"sketch-world-overnight": "Overnight product push", "r20-r27": "Bridge rule + recorded demo",
             "r29-ui-redesign": "Monster-lab UI redesign", "studio-lab-theme": "Light Frankenstein theme"}

    def draw(t, total):
        paper, d = C.board()
        head(d, "BUILT WITH KIRO / WORKFLOWS", "Plan. Code. Review. Approve.",
             "Autonomous Kiro workflows built the features; a reviewer agent signed each off.")
        for i, (key, features, verdict, planned) in enumerate(rows):
            a = ease((t - .2 - i * .45) / .4)
            if a <= 0:
                continue
            y = 320 + i * 160
            d.text((100, y + 30), names.get(key, key), font=V.fredoka(36), fill=PAPER)
            chips = (["Planner"] if planned else []) + [f"{features} coder agents" if features else "Coder agent", "Reviewer", verdict]
            x = 760
            for k, chip in enumerate(chips):
                last = k == len(chips) - 1
                w = round(V.fredoka(28).getlength(chip)) + 44
                d.rounded_rectangle((x, y + 20, x + w, y + 84), radius=30, fill="#2b4a1f" if last else "#16301f",
                                    outline=LIME if last else "#3c5a46", width=3)
                d.text((x + 22, y + 34), chip, font=V.fredoka(28), fill=LIME if last else PAPER)
                x += w
                if not last:
                    d.line((x + 8, y + 52, x + 34, y + 52), fill=COPPER, width=4)
                    x += 42
        return paper
    return draw


# ---------- the story ----------
def sections(kiro_recording):
    proof = read(V.PAGES / "worlds.json")["proof"]
    data = read(C.HERE / "browser/session.json")
    marks = data["moments"]
    here = lambda p: C.HERE / "browser" / Path(p).name  # recorded under runtime/sw-award; the files now live next to session.json
    first = here(data.get("first_capture", "studio-session.webm"))
    second = here(data.get("second_capture", first))
    views = {r: read(C.HERE / f"unreal-{r}.json") for r in ("house-original", "house-edit", "redraw")}
    distance = math.dist(data["house_before"][:2], data["house_after"][:2])
    C.map_cards(data["session"])
    Image.open(C.HERE / "browser/interpreted.png").crop((438, 123, 1558, 753)).save(OUT / "studio-ink-detail.png")

    def ue(r, name, seconds, offset=.18, overlay=None, cue=""):
        hits = dict(views[r]["starts"])
        return C.Clip(f"{r}-{name}", Path(views[r]["clip"]), seconds, hits[name] / 60 + offset, 1, "ue", overlay, cue=cue)

    def live(name, start, seconds, speed=1, crop="", overlay=None, cue="", resumed=False):
        return C.Clip(name, second if resumed else first, seconds, max(0, start), speed, "browser", overlay, crop, cue)

    corner = lambda key, text: C.plate(key, "", text, "", "corner")
    tag = lambda key, kicker, title, sub="": C.plate(key, kicker, title, sub)
    S = []
    S.append(("hook", [take("bridge-r2", "chase", 2.6, 0, tag("fall", "UNREAL PLAYTEST · DRAWN BRIDGE", "It falls in.",
                                                              "The bridge on the sketch is too short."), "thunder"),
                       take("bridge-r2", "side", 1.6, 0),
                       slowmo(take("bridge-r2", "side", 2.8, .5), .5)]))  # replay of the drop at half speed  # cut as the tester drops: the chase camera follows it under the water
    S.append(("fix", [take("bridge-r3", "chase", 3.0, 0, tag("cross", "SAME TESTER · LONGER BRIDGE", "It crosses.",
                                                             "PPO 10 / 10 runs after the repair."), "pass"),
                      take("bridge-r3", "side", 2.6, 0), take("bridge-r3", "front", 2.2, 0)]))
    S.append(("title", [world_take("market", "establish", 4.2, 0, C.plate("title", "Frankenstein · Kiroween 2026", "IT'S ALIVE!",
                                                                       "Draw a level. Unreal builds it. A trained tester walks it.", "hook"), "alive"),
                        V.still("paper", OUT / "paper.png", 2.0, cue="paper")]))
    S.append(("studio", [live("activate", marks["before-interpret"] - .26, 1.3, speed=1.12, overlay=corner("activate", "Bring it to life"), cue="switch"),
                         V.still("read-ink", OUT / "studio-ink-detail.png", 2.1, overlay=corner("read", "Studio reads the route and props")),
                         world_take("market", "follow", 3.4, .2, corner("walk", "A trained tester walks the red route"))]))
    m = landmarks("market")
    S.append(("worlds", [world_take("market", m[0], 3.0, .1, tag("w-market", "FROM SKETCH TO UNREAL", "Village Market",
                                                                "Houses, stalls, a well, a windmill."), "whoosh"),
                         world_take("market", m[1], 3.0, .1),
                         split("market", "well"),
                         world_take("market", "hero", 3.0, .1)]))
    for world, prefer, line in (("camp", "bridge", "Tents, a campfire, a river and two bridges."),
                                ("river", "bridge", "A winding river, houses and a tower."),
                                ("rocky", "house", "Rocks, a hill, a fenced house."),
                                ("parkour", "stall", "Three houses, two stalls, a well.")):
        L = landmarks(world)
        clips = [world_take(world, "establish", 3.6, .4, tag(f"w-{world}", "FROM SKETCH TO UNREAL", V.WORLD_NAMES[world], line), "whoosh"),
                 world_take(world, L[1] if world == "parkour" else L[0], 3.0, .1)]  # parkour: the first orbit passes behind a tree
        if world != "rocky":
            clips.append(split(world, prefer))
        S.append((world, clips))
    S.append(("redraw", [
        ue("house-original", "house-match", 2.6, .3, tag("r1", "WORLD 01", "This is our house.", "Original position."), "whoosh"),
        live("house-edit", marks["pickup-house"] - .05, 3.0, speed=1.25, crop="crop=970:546:447:253",
             overlay=tag("edit", "STUDIO", "Move the house on the map."), cue="switch"),
        ue("house-edit", "house-match", 2.6, .3, tag("r2", "WORLD 02", "Edit saved.", f"Same house, moved {distance:.1f} m."), "pass"),
        V.still("redrawn-paper", OUT / "new-paper.png", 2.6, cue="paper"),
        live("review", marks["review-drawing-patch"] - .36, 1.6, crop="crop=1504:846:96:86",
             overlay=corner("patch", "Review the changes, then apply"), cue="switch", resumed=True),
        ue("redraw", "house-match", 2.8, .3, tag("r3", "WORLD 03", "The house stays.", "Your placement carried into the next drawing."), "pass")]))
    S.append(("break", [V.still("proof-1", V.proof_board("proof-1", proof[0]), 2.4, cue="switch"),
                        V.still("proof-2", V.proof_board("proof-2", proof[1]), 3.4, cue="thunder")]))
    doctor = []
    if kiro_recording:
        path, km = kiro_recording
        labels = ["Ask Kiro's Level Doctor", "It previews the smallest fix", "You approve it", "Same seed, retested in Unreal"]
        doctor = [C.Clip(f"kiro-{i}", path, 2.6, at, 1, "browser", corner(f"kiro-{i}", f"Kiro · {label}"), cue="arc" if i == 0 else "switch")
                  for i, (at, label) in enumerate(zip(km, labels))]
    else:
        doctor = [scroll("doctor", scroll_board("doctor", ".kiro/agents/level-doctor.md", "Level Doctor",
                                                "A Kiro custom agent: playtest, preview a patch, ask, apply, retest.",
                                                highlight=(28, 30, 31, 32), start=20), 4.2, cue="switch")]
    S.append(("doctor", [frames_clip("kiro-mcp", 6.0, mcp_board(), cue="arc")] + doctor +
              [V.still("proof-3", V.proof_board("proof-3", proof[2]), 3.0, cue="pass")]))
    S.append(("retest", [live("pull-switch", marks["test-start"] - .72, 1.6, speed=1.06, overlay=corner("run", "Run the Unreal playtest again"),
                              cue="arc", resumed=True),
                         ue("redraw", "side-track", 2.6, .7), ue("redraw", "final-run", 3.0, .45, corner("tester", "Same five starts, same seed"))]))
    spec = ".kiro/specs/next-phase/requirements.md"
    S.append(("kiro", [frames_clip("kiro-stats", 4.4, stats_board(), cue="switch"),
                       frames_clip("kiro-workflows", 3.8, workflow_board(), cue="pass"),
                       scroll("kiro-spec", scroll_board("kiro-spec", spec, "Specs", "Every feature has requirement IDs that commits and tests cite."), 2.6, "switch"),
                       scroll("kiro-hook", scroll_board("kiro-hook", ".kiro/hooks/scene-contract-check.json", "Hooks",
                                                        "Save a scene: Kiro checks the contract and runs the tests."), 2.4)]))
    S.append(("close", [world_take("camp", "establish", 5.0, 0, C.plate("end", "FRANKENSTEIN CATEGORY", "SKETCH WORLD",
                                                                        f"Draw it. Break it. Fix it.  ·  {SITE}", "end"), "alive")]))
    return S


# ---------- audio ----------
def read_wav(path):
    with wave.open(str(path)) as w:
        data = np.frombuffer(w.readframes(w.getnframes()), "<i2").astype(np.float32) / 32768
        data = data.reshape(-1, w.getnchannels()).mean(axis=1) if w.getnchannels() > 1 else data
        return data, w.getframerate()


def mix(music_path, voice, duration, out):
    with wave.open(str(music_path)) as w:
        music = np.frombuffer(w.readframes(w.getnframes()), "<i2").astype(np.float32).reshape(-1, 2) / 32768
    n = round(duration * RATE)
    music = np.pad(music, ((0, max(0, n - len(music))), (0, 0)))[:n]
    vo = np.zeros(n, np.float32)
    for at, path in voice:
        x, rate = read_wav(path)
        if rate != RATE:
            g = math.gcd(rate, RATE)
            x = resample_poly(x, RATE // g, rate // g).astype(np.float32)
        a = round(at * RATE)
        vo[a:a + len(x)] += x[:max(0, n - a)]
    # Duck the score ~9 dB while the voice speaks: hold the speech mask 0.35 s around words, then smooth it.
    speech = (np.abs(vo) > .01).astype(np.float32)
    hold = round(.35 * RATE)
    held = (np.convolve(speech, np.ones(2 * hold + 1, np.float32), "same") > 0).astype(np.float32)
    smooth = round(.15 * RATE)
    env = np.convolve(held, np.ones(smooth, np.float32) / smooth, "same").clip(0, 1)
    gain = 1 - .645 * env
    voice_peak = float(np.max(np.abs(vo))) or 1
    vo = vo / voice_peak * .8
    stereo = music * gain[:, None] * .9 + vo[:, None]
    stereo = np.tanh(stereo * 1.1) / math.tanh(1.1)
    with wave.open(str(out), "wb") as w:
        w.setparams((2, 2, RATE, n, "NONE", "not compressed"))
        w.writeframes(np.round(stereo * 30000).astype("<i2").tobytes())


def make(kiro_recording):
    clock = default_timer()
    vo = read(VO / "vo.json")["lines"]
    S = sections(kiro_recording)
    outputs, cues, cuts, voice, report = [], [], [], [], []
    timeline, vo_end, n = 0.0, 0.0, 0
    for key, clips in tqdm(S, desc="Film v3", unit="section", file=sys.stdout):
        start = timeline
        for clip in clips:
            n += 1
            out = OUT / f"v3_{n:02}.mp4"
            render(clip, out)
            outputs.append(out)
            seconds = round(clip.seconds * 60) / 60
            cuts.append(dict(section=key, shot=clip.name, kind=clip.kind, start_s=round(timeline, 3), duration_s=round(seconds, 3),
                             source=str(clip.source)))
            if clip.cue:
                cues.append((timeline + (.1 if clip.cue == "thunder" else 0), clip.cue))
            timeline += seconds
        if key in vo:
            at = max(start + .35, vo_end + .3)
            vo_end = at + vo[key]["seconds"]
            voice.append((at, VO / vo[key]["file"]))
            report.append(dict(section=key, section_start_s=round(start, 2), section_end_s=round(timeline, 2), vo_start_s=round(at, 2),
                               vo_end_s=round(vo_end, 2), spill_s=round(max(0, vo_end - timeline), 2), text=vo[key]["text"]))
    tape = OUT / "timeline.txt"
    tape.write_text("\n".join(f"file '{p.as_posix()}'" for p in outputs), encoding="utf-8")
    music = OUT / "gothic-score.wav"
    score(music, timeline, cues)
    audio = OUT / "mix.wav"
    mix(music, voice, timeline, audio)
    film = OUT / "Sketch-World-Its-Alive.mp4"
    subprocess.run([C.FFMPEG, "-hide_banner", "-loglevel", "error", "-y", "-f", "concat", "-safe", "0", "-i", str(tape), "-i", str(audio),
                    "-map", "0:v", "-map", "1:a", "-vf", "fps=60,setsar=1", "-c:v", "h264_nvenc", "-preset", "p6", "-rc", "vbr", "-cq", "17",
                    "-b:v", "0", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-af", "loudnorm=I=-14:TP=-1.5:LRA=9",
                    "-ar", "48000", "-movflags", "+faststart", str(film)], check=True)
    digest = hashlib.sha256(film.read_bytes()).hexdigest()
    (OUT / "film-v3.json").write_text(json.dumps(dict(duration_s=round(timeline, 2), film=str(film), film_sha256=digest, narration=report,
                                                      cuts=cuts, wall_s=round(default_timer() - clock, 1)), indent=2), encoding="utf-8")
    for r in report:
        flag = "  <-- voice runs past the section" if r["spill_s"] > .6 else ""
        print(f"{r['section']:8} {r['section_start_s']:6.1f}-{r['section_end_s']:6.1f}  voice {r['vo_start_s']:6.1f}-{r['vo_end_s']:6.1f}{flag}", flush=True)
    print(f"Film v3 {film} · {timeline:.1f} s · {len(outputs)} shots · sha256 {digest[:16]}", flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--kiro-recording", type=Path)
    parser.add_argument("--kiro-marks", default="")
    args = parser.parse_args()
    km = [float(v) for v in args.kiro_marks.split(",") if v.strip()]
    make((args.kiro_recording, km) if args.kiro_recording else None)
