"""Build the alternate QHD demo from the two native Unreal takes and recorded results."""

from dataclasses import dataclass, field
from functools import lru_cache
from html import escape
import json
import os
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
from timeit import default_timer
import wave

import imageio_ffmpeg
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageOps
from tqdm import tqdm

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
OUT = HERE / "artifacts/cinematic"
EXP = ROOT / "experiments"
RUNS = EXP / "playtest_report_v2/artifacts"
REPLAY = ROOT / "apps/studio/validation/playtest_export_20261122/replay_comparison.json"
FONTS = Path(os.environ.get("WINDIR", "C:/Windows")) / "Fonts"
OUTPUT = "sketch-world-route-cut-1440p60.mp4"
W, H, FPS = 2560, 1440, 60
BG, WHITE, SUB = "#101923", "#f3f3e9", "#aebac4"
ORANGE, CYAN, LINE = "#ffbd83", "#76e6dc", "#30414e"
FFMPEG = imageio_ffmpeg.get_ffmpeg_exe()


@dataclass
class Layer:
    art: Image.Image
    x: int = 0
    y: int = 0
    at: float = 0.0
    lift: int = 0


@dataclass
class Scene:
    name: str
    seconds: float
    layers: list[Layer]
    sources: list[Path]
    video: Path | None = None
    video_in: float = 0.0
    jobs: list[str] = field(default_factory=list)


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def run_starts(report):
    return {(row["controller"], row["run"]): row["trace"][0]["position"] for row in report["results"]}


@lru_cache
def typeface(size, role):
    face = {"regular": "segoeui.ttf", "bold": "segoeuib.ttf", "code": "consola.ttf"}[role]
    return ImageFont.truetype(FONTS / face, size)


def put(draw, xy, content, size, color=WHITE, role="regular", anchor="lt"):
    if "\n" in content and anchor == "lt":
        for i, line in enumerate(content.splitlines()):
            draw.text((xy[0], xy[1] + i * (size + 13)), line, font=typeface(size, role), fill=color, anchor=anchor)
    else:
        draw.text(xy, content, font=typeface(size, role), fill=color, anchor=anchor)


def transparent(width=W, height=H):
    return Image.new("RGBA", (width, height), (0, 0, 0, 0))


def sheet_label(draw, xy, title):
    width = draw.textlength(title, font=typeface(23, "regular"))
    size = min(23, int(23 * 490 / max(1, width)))
    put(draw, xy, title, size, WHITE)


def page(section):
    art = Image.new("RGB", (W, H), BG)
    draw = ImageDraw.Draw(art)
    for x in range(112, W, 96):
        for y in range(196, H - 90, 96):
            draw.ellipse((x, y, x + 3, y + 3), fill="#263641")
    draw.line((112, 166, W - 112, 166), fill=LINE, width=2)
    draw.line((112, H - 142, W - 112, H - 142), fill=LINE, width=2)
    put(draw, (112, 105), "SKETCH WORLD", 34, CYAN, "bold")
    put(draw, (W - 112, 105), section, 28, SUB, "code", "rt")
    return art


def rounded_photo(path, width, height, *, cover=False):
    with Image.open(path) as source:
        transform = ImageOps.fit if cover else ImageOps.contain
        shot = transform(source.convert("RGB"), (width, height), Image.Resampling.LANCZOS)
    card = transparent(*shot.size)
    mask = Image.new("L", shot.size)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, shot.width - 1, shot.height - 1), 24, fill=255)
    card.paste(shot, (0, 0), mask)
    return card


def footage(name, seconds, path, lead, heading, detail, code, accent=CYAN):
    art = transparent()
    draw = ImageDraw.Draw(art)
    for y in range(875, H):
        opacity = round(232 * ((y - 875) / (H - 875)) ** 1.35)
        draw.line((0, y, W, y), fill=(9, 15, 23, opacity))
    draw.rounded_rectangle((99, 93, 710, 163), 14, fill=BG)
    put(draw, (124, 111), code, 32, accent, "code")
    draw.rounded_rectangle((112, 1138, 123, 1317), 5, fill=accent)
    put(draw, (155, 1134), heading, 78, WHITE, "bold")
    put(draw, (158, 1260), detail, 39, WHITE)
    return Scene(name, seconds, [Layer(art)], [path], path, lead)


def diagram(length, river, side, color):
    art = transparent(1120, 602)
    draw = ImageDraw.Draw(art)
    draw.rounded_rectangle((0, 0, 1119, 601), 30, fill="#172630", outline=LINE, width=3)
    put(draw, (48, 42), side, 29, color, "code")
    put(draw, (48, 112), f"{length:.1f} m bridge", 66, WHITE, "bold")
    center, scale = 560, 30
    half_river, half_deck = river * scale / 2, length * scale / 2
    draw.rounded_rectangle((51, 265, 1069, 473), 16, fill="#29443d")
    draw.rectangle((center - half_river, 266, center + half_river, 472), fill="#285f7f")
    for dx in (-half_river, half_river):
        x = center + dx
        draw.line((x, 244, x, 492), fill="#77a7bb", width=2)
    draw.rounded_rectangle((center - half_deck, 338, center + half_deck, 400), 12, fill=color)
    put(draw, (560, 516), f"River width {river:.1f} m", 31, SUB, anchor="mt")
    return art


def edit():
    before = OUT / "captures/bridge-2/bridge-2.mp4"
    after = OUT / "captures/bridge-3/bridge-3.mp4"
    for capture, expected in ((before, "fall"), (after, "success")):
        rec = read(capture.with_name("record.json"))
        if rec["result"] != expected or rec.get("fps") != FPS:
            raise ValueError(f"{capture} must be a native {FPS} fps capture of {expected}")

    drawing = EXP / "report_drawing_2/artifacts/drawing.png"
    intro = page("DRAW")
    d = ImageDraw.Draw(intro)
    put(d, (111, 325), "A line can be\na route.", 132, WHITE, "bold")
    put(d, (118, 774), "Sketch a level from above.\nWalk it in Unreal.", 52, SUB)
    put(d, (117, 1334), "Drawing 2  /  Code-drawn test fixture", 28, SUB, "code")
    yield Scene("The sketch", 5.2, [Layer(intro), Layer(rounded_photo(drawing, 1200, 907), 1234, 250, 0.25, 26)], [drawing])

    hero = footage("Walk the drawing", 3.9, after, 0.18, "Walk the drawing.",
                   "The level has a route, terrain, a river and a bridge.", "UNREAL ENGINE / GAME VIEW")
    hero.jobs = ["drawing_rev_b:r3:ppo:seed0"]
    yield hero

    clean = EXP / "drawing_3/artifacts/drawing.png"
    interpreted = EXP / "drawing_3/artifacts/hybrid_overlay.png"
    look = page("INTERPRET")
    d = ImageDraw.Draw(look)
    put(d, (110, 222), "Turn marks into geometry.", 78, WHITE, "bold")
    put(d, (115, 1192), "INPUT DRAWING", 29, SUB, "code")
    put(d, (1330, 1192), "MASKS AND WORLD GEOMETRY", 29, CYAN, "code")
    put(d, (115, 1334), "SAM 3.1 proposes  /  Gemma verifies  /  OpenCV measures", 28, SUB, "code")
    yield Scene("Hybrid interpretation", 5.6, [Layer(look), Layer(rounded_photo(clean, 1110, 800), 112, 351, 0.12, 20),
                Layer(rounded_photo(interpreted, 1110, 800), 1328, 351, 0.82, 20)], [clean, interpreted])

    fall = footage("The failed crossing", 4.5, before, 0.25, "The wider river exposes a gap.",
                   "The tester falls before reaching the bridge deck.", "REVISION 2 / PPO TESTER", ORANGE)
    fall.jobs = ["drawing_rev_b:r2:ppo:seed0"]
    yield fall

    configs = [RUNS / f"inputs/drawing_rev_b_r{rev}.json" for rev in (2, 3)]
    parsed = [read(p)["scene"]["entities"] for p in configs]
    lengths = [next(x["size_m"][0] for x in objects if x["type"] == "bridge") for objects in parsed]
    river = next(x["size_m"][0] for x in parsed[0] if x["type"] == "river")
    fix = page("REVISE")
    d = ImageDraw.Draw(fix)
    put(d, (110, 228), "Give both banks a landing.", 79, WHITE, "bold")
    put(d, (115, 1107), "Extend the bridge in the scene revision, then rerun the route.", 42, SUB)
    put(d, (115, 1333), "Span comparison  /  Schematic of Drawing 2-B revisions", 27, SUB, "code")
    yield Scene("The bridge edit", 6.25, [Layer(fix), Layer(diagram(lengths[0], river, "REVISION 2 / SHORT SPAN", ORANGE), 112, 418, 0.12, 26),
                Layer(diagram(lengths[1], river, "REVISION 3 / EXTENDED", CYAN), 1328, 418, 1.02, 26)], configs)

    cross = footage("The repaired crossing", 7.5, after, 2.65, "Run the route again.",
                   "Same starting point and frozen PPO policy.", "REVISION 3 / PPO TESTER")
    cross.jobs = ["drawing_rev_b:r3:ppo:seed0"]
    yield cross

    ids = ["db7f9b5deb644d6290c5066ee3e1e69c", "bc13ea0addc646198101b477b041df22"]
    reports = [RUNS / f"drawing_rev_b_r{rev}/{job}/result.json" for rev, job in zip((2, 3), ids, strict=True)]
    runs = [read(path) for path in reports]
    if any(run["metadata"]["seed"] != 0 for run in runs) or run_starts(runs[0]) != run_starts(runs[1]):
        raise ValueError("The before-and-after results must have the same sampled starts and seed 0")
    by_controller = [{x["controller"]: x for x in run["summary"]} for run in runs]
    proof = page("MEASURE")
    d = ImageDraw.Draw(proof)
    put(d, (112, 223), "Measure the fix across ten starts.", 77, WHITE, "bold")
    put(d, (115, 372), "Learned tester and scripted reference  /  Seed 0  /  Headless Unreal batch", 35, SUB)
    put(d, (1360, 501), "SHORT BRIDGE", 30, ORANGE, "code", "rt")
    put(d, (2406, 501), "EXTENDED BRIDGE", 30, CYAN, "code", "rt")
    layers = [Layer(proof)]
    for idx, (key, title) in enumerate((("ppo_jump", "Learned PPO tester"), ("reactive_jump", "Scripted reference"))):
        row = transparent(2336, 235)
        d = ImageDraw.Draw(row)
        d.rounded_rectangle((0, 0, 2334, 232), 22, fill="#172630", outline=LINE, width=3)
        put(d, (42, 73), title, 49, WHITE, "bold")
        for col, accent in enumerate((ORANGE, CYAN)):
            stats = by_controller[col][key]
            end = (1248, 2294)[col]
            put(d, (end, 49), f"{stats['successes']}/{stats['runs']}", 75, accent, "bold", "rt")
            for run in range(stats["runs"]):
                x = end - (stats["runs"] - run) * 30
                d.rounded_rectangle((x + 6, 167, x + 27, 182), 5, fill=accent if run < stats["successes"] else LINE)
        layers.append(Layer(row, 112, 559 + idx * 263, 0.28 + idx * 0.65, 24))
    yield Scene("Crossings across ten starts", 6.0, layers, reports, jobs=ids)

    export = page("REPLAY")
    d = ImageDraw.Draw(export)
    put(d, (112, 226), "Keep the test with the level.", 83, WHITE, "bold")
    put(d, (117, 402), "Export from Studio. Replay in Unreal. Compare with the baseline.", 41, SUB)
    replay = read(REPLAY)
    if not replay["same_sampled_starts"]:
        raise ValueError("Replay fixture lacks matching starts")
    terminal = transparent(2336, 490)
    t = ImageDraw.Draw(terminal)
    t.rounded_rectangle((0, 0, 2333, 488), 26, fill="#172630", outline=LINE, width=3)
    put(t, (48, 42), "REPLAY AN EXPORTED TEST", 32, CYAN, "code")
    put(t, (49, 157), "python -u apps/world_mcp/playtest_bundle.py playtest_r3.json --compare playtest_r2.json", 43, WHITE, "code")
    put(t, (49, 352), "Scene revision  /  Route  /  Seed  /  Matching starts", 38, SUB, "code")
    put(d, (117, 1333), "The replay bundle preserves the inputs used in the comparison.", 28, SUB, "code")
    yield Scene("Re-run an exported playtest", 6.4, [Layer(export), Layer(terminal, 112, 600, 0.38, 30)], [REPLAY],
                jobs=[replay["before_job"], replay["after_job"]])

    yield footage("Sketch World", 3.8, after, 7.2, "Sketch World",
                  "Draw a level. Play it. Replay the test.", "WALKABLE BY DESIGN")


def encode(*args):
    subprocess.run([FFMPEG, "-nostdin", "-y", "-v", "error", *map(str, args)], check=True)


def encode_scene(scene, index, work):
    inputs, graph = [], []
    clips = scene.layers
    if scene.video:
        if round((scene.video_in + scene.seconds) * FPS) > read(scene.video.with_name("record.json"))["frames"]:
            raise ValueError(f"{scene.name} extends past the captured take")
        inputs += ["-ss", scene.video_in, "-i", scene.video]
        graph.append(f"[0:v]setsar=1,fps={FPS},eq=contrast=1.025:saturation=1.06[base0]")
        source_offset = 1
    else:
        source_offset = 0
    for layer_no, layer in enumerate(clips):
        still = work / f"{index:02d}-{layer_no}.png"
        layer.art.save(still)
        inputs += ["-loop", 1, "-framerate", FPS, "-i", still]
    start = 0 if scene.video else 1
    previous = "base0" if scene.video else "0:v"
    for layer_no in range(start, len(clips)):
        layer = clips[layer_no]
        input_node = f"{layer_no + source_offset}:v"
        if layer.at:
            graph.append(f"[{input_node}]format=rgba,fade=t=in:st={layer.at}:d=0.37:alpha=1[art{layer_no}]")
            input_node = f"art{layer_no}"
        y = f"{layer.y}+{layer.lift}*max(0\,1-max(0\,t-{layer.at})/0.48)^3"
        output_node = f"overlay{layer_no}"
        graph.append(f"[{previous}][{input_node}]overlay=x={layer.x}:y='{y}':format=auto[{output_node}]")
        previous = output_node
    graph.append(f"[{previous}]scale=iw:ih:out_color_matrix=bt709,format=yuv420p[out]")
    shot = work / f"{index:02d}.mp4"
    encode(*inputs, "-filter_complex_threads", 3, "-filter_complex", ";".join(graph), "-map", "[out]",
           "-an", "-frames:v", round(scene.seconds * FPS), "-c:v", "h264_nvenc", "-preset", "p5",
           "-tune", "hq", "-rc", "vbr", "-cq", "17", "-b:v", "0", "-colorspace", "bt709",
           "-color_primaries", "bt709", "-color_trc", "bt709", shot)
    return shot


def soundtrack(target, scenes):
    rate = 48000
    total = sum(s.seconds for s in scenes)
    samples = np.zeros((round(total * rate), 2), dtype=np.float32)

    def synth(start, length, note, volume, pan, kind):
        idx = round(start * rate)
        end = min(idx + round(length * rate), len(samples))
        if end <= idx:
            return
        t = np.arange(end - idx) / rate
        frequency = 440 * 2 ** ((note - 69) / 12)
        phase = 2 * np.pi * frequency * t
        edge = np.minimum(1, (length - t) / 0.08)
        if kind == "kick":
            signal = np.sin(2 * np.pi * (47 * t + 4 * (1 - np.exp(-23 * t)))) * np.exp(-16 * t)
        elif kind == "pad":
            signal = (np.sin(phase) + 0.16 * np.sin(phase * 2.003)) * np.minimum(1, t / 0.46) * np.exp(-0.7 * t)
        else:
            signal = (np.sin(phase) + 0.24 * np.sin(phase * 2.01)) * np.minimum(1, t / 0.014) * np.exp(-6 * t)
        samples[idx:end] += (volume * edge * signal)[:, None] * np.sqrt([1 - pan, pan])

    beat = 60 / 96
    progression = [(38, 57, 62, 65), (34, 53, 58, 62), (41, 57, 60, 65), (36, 55, 60, 64)]
    for measure in range(int(total / (4 * beat)) + 1):
        start = measure * 4 * beat
        chord = progression[measure % len(progression)]
        for note, pan in zip(chord, (0.5, 0.22, 0.78, 0.54), strict=True):
            synth(start, 5 * beat, note, 0.105, pan, "pad")
        for pulse in (0, 2, 3.5):
            synth(start + pulse * beat, 0.42, 36, 0.15, 0.50, "kick")
        for step, idx in enumerate((1, 3, 2, 3, 1, 2, 3, 2)):
            synth(start + step * beat / 2, 0.60, chord[idx] + 12, 0.040, (0.30, 0.70)[step % 2], "pluck")
    at = 0.0
    for scene in scenes[:-1]:
        at += scene.seconds
        synth(at, 0.92, 72, 0.080, 0.42, "pluck")
        synth(at + 0.14, 0.82, 79, 0.052, 0.62, "pluck")
    fade = round(1.9 * rate)
    samples[-fade:] *= np.linspace(1, 0, fade)[:, None]
    with wave.open(str(target), "wb") as output:
        output.setparams((2, 2, rate, 0, "NONE", "not compressed"))
        output.writeframes((np.clip(samples, -1, 1) * 32767).astype("<i2").tobytes())


def export(scenes, out, output, manifest_name, title, *, audio_builder=soundtrack):
    started = default_timer()
    out.mkdir(parents=True, exist_ok=True)
    frames = sum(round(s.seconds * FPS) for s in scenes)
    with TemporaryDirectory() as temp:
        work = Path(temp)
        cuts = [encode_scene(s, i, work) for i, s in enumerate(tqdm(scenes, desc="QHD60 edit", unit="scene"))]
        concat = work / "cuts.txt"
        concat.write_text("".join(f"file '{cut.name}'\n" for cut in cuts), encoding="utf-8")
        score = work / "score.wav"
        audio_builder(score, scenes)
        staging = out / f".{output}"
        encode("-f", "concat", "-safe", 0, "-i", concat, "-i", score, "-map", "0:v:0", "-map", "1:a:0",
               "-c:v", "copy", "-c:a", "aac", "-ar", 48000, "-b:a", "192k",
               "-af", "loudnorm=I=-17:TP=-1.5:LRA=7", "-shortest", "-movflags", "+faststart", staging)
        encode("-xerror", "-i", staging, "-f", "null", "-")
        staging.replace(out / output)

        sheet = Image.new("RGB", (1536, 318 * ((len(scenes) + 2) // 3)), BG)
        text = ImageDraw.Draw(sheet)
        entries = []
        frame_no = 0
        for i, (scene, cut) in enumerate(zip(scenes, cuts, strict=True)):
            still = work / "frame.png"
            encode("-ss", min(2.75, scene.seconds / 2), "-i", cut, "-frames:v", 1, "-vf", "scale=492:276", still)
            x, y = (i % 3) * 512 + 10, (i // 3) * 318 + 8
            with Image.open(still) as art:
                sheet.paste(art, (x, y))
            sheet_label(text, (x, y + 283), f"{frame_no / FPS:05.1f}s  {scene.name}")
            entries.append(dict(title=scene.name, start_s=round(frame_no / FPS, 2), duration_s=scene.seconds,
                                sources=[src.relative_to(ROOT).as_posix() for src in scene.sources], jobs=scene.jobs))
            frame_no += round(scene.seconds * FPS)
        sheet.save(out / "contact-sheet.png")
    manifest = dict(video=output, dimensions=[W, H], fps=FPS, frames=frames, duration_s=round(frames / FPS, 2),
                    music="Original stereo instrumental", scenes=entries)
    (out / manifest_name).write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    chapters = "".join(f'<li>{item["start_s"]:05.1f}s · {escape(item["title"])}</li>' for item in entries)
    (out / "index.html").write_text(
        '<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width">'
        f'<title>{escape(title)}</title><style>body{{background:#101923;color:#f3f3e9;font:1rem system-ui;'
        'width:min(94vw,92rem);margin:2rem auto}video,img{width:100%;height:auto;display:block}'
        f'video{{aspect-ratio:16/9;background:#000}}li{{margin:.4rem}}</style><h1>{escape(title)}</h1>'
        f'<video controls playsinline preload="metadata" src="{escape(output)}"></video><ol>{chapters}</ol>'
        '<img src="contact-sheet.png" alt="Contact sheet"></html>', encoding="utf-8")
    print(f"{output}: {W}x{H}, {FPS} fps, {frames} frames, {frames / FPS:.2f}s ({default_timer() - started:.1f}s wall)")


def main():
    export(list(edit()), OUT, OUTPUT, "route-cut.json", "Sketch World | The Route Cut")


if __name__ == "__main__":
    main()
