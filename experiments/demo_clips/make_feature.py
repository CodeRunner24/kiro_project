"""Edit the short Sketch World demo from recorded runs and evidence images."""

from dataclasses import dataclass
from functools import lru_cache
from html import escape
import json
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
from time import perf_counter
import wave

import imageio_ffmpeg
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageOps
from tqdm import tqdm

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
OUT = HERE / "artifacts"
STUDIO = ROOT / "apps/studio/validation/playtest_export_20261122"
EXP = ROOT / "experiments"
SIZE = (1920, 1080)
FPS = 30
INK, WHITE, MUTE, LIME = "#111b19", "#f5f7ee", "#aebeb2", "#d1fa92"
FONT = ROOT / "apps/studio/assets/fonts/Fredoka-wdth-wght.ttf"
FFMPEG = imageio_ffmpeg.get_ffmpeg_exe()


@dataclass
class Shot:
    key: str
    title: str
    seconds: float
    image: Image.Image
    sources: list[Path]
    ids: tuple[str, ...] = ()
    video: Path | None = None
    lead: float = 0


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


@lru_cache
def font(size, weight="Regular"):
    face = ImageFont.truetype(FONT, size)
    face.set_variation_by_name(weight)
    return face


def label(draw, xy, text, size, fill=WHITE, weight="Regular", anchor="lt"):
    draw.text(xy, text, fill=fill, font=font(size, weight), anchor=anchor)


def canvas():
    canvas = Image.new("RGB", SIZE, INK)
    paint = ImageDraw.Draw(canvas)
    for x in range(0, SIZE[0], 64):
        paint.line((x, 0, x, SIZE[1]), fill="#182420")
    for y in range(0, SIZE[1], 64):
        paint.line((0, y, SIZE[0], y), fill="#182420")
    return canvas


def photo(frame, source, region, crop=None, cover=False, gamma=1.0):
    x, y, w, h = region
    with Image.open(source) as original:
        art = original.convert("RGB")
    if crop:
        art = art.crop(crop)
    if gamma != 1.0:
        art = art.point([round(255 * (value / 255) ** gamma) for value in range(256)] * 3)
    if cover:
        art = ImageOps.fit(art, (w, h), Image.Resampling.LANCZOS)
    else:
        art = ImageOps.contain(art, (w, h), Image.Resampling.LANCZOS)
    x += (w - art.width) // 2
    y += (h - art.height) // 2
    mask = Image.new("L", art.size)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, art.width - 1, art.height - 1), 18, fill=255)
    frame.paste(art, (x, y), mask)


def standard(title, kicker, explanation):
    frame = canvas()
    draw = ImageDraw.Draw(frame)
    label(draw, (70, 58), kicker, 28, LIME, "Medium")
    label(draw, (70, 107), title, 62, weight="Medium")
    label(draw, (72, 1013), explanation, 28, MUTE)
    return frame


def footage(key, title, caption, source, seconds, *, lead=0, ids=(), accent=LIME):
    overlay = Image.new("RGBA", SIZE)
    fade = ImageDraw.Draw(overlay)
    for y in range(730, SIZE[1]):
        alpha = int(222 * ((y - 730) / 350) ** 1.3)
        fade.line((0, y, SIZE[0], y), fill=(10, 19, 17, alpha))
    logo_width = int(fade.textlength("SKETCH WORLD", font=font(28, "Medium")))
    fade.rounded_rectangle((64, 60, 98 + logo_width, 117), 20, fill="#111b19")
    label(fade, (81, 73), "SKETCH WORLD", 28, LIME, "Medium")
    fade.rounded_rectangle((67, 879, 74, 1014), 4, fill=accent)
    label(fade, (96, 878), title, 59, weight="Medium")
    label(fade, (99, 962), caption, 35)
    return Shot(key, title, seconds, overlay, [source], ids, source, lead)


def result_lines(draw, before_after, labels, y):
    for (before, after, count), name in zip(before_after, labels, strict=True):
        label(draw, (118, y + 15), name, 34)
        label(draw, (1000, y), f"{before}/{count}", 52, "#ffc4ae", "Medium", "rt")
        label(draw, (1136, y + 11), "TO", 27, MUTE)
        label(draw, (1680, y), f"{after}/{count}", 52, LIME, "Medium", "rt")
        draw.line((114, y + 83, 1687, y + 83), fill="#304039", width=2)
        y += 122


def shots():
    featured = OUT / "featured"
    for rev, title, subtitle, seconds, lead, accent in (
        (2, "The bridge comes up short.", "The tester falls at the river.", 4.6, 0.75, "#ffc4ae"),
        (3, "One edit. A clean crossing.", "Same route and frozen PPO policy.", 6.4, 2.5, LIME),
    ):
        folder = featured / f"bridge-r{rev}"
        run = read(folder / "record.json")
        expected = "fall" if rev == 2 else "success"
        if run["result"] != expected:
            raise ValueError(f"Expected {expected} for revision {rev}, got {run['result']}")
        yield footage(f"unreal-r{rev}", title, subtitle, folder / f"bridge-r{rev}.mp4", seconds,
                      lead=lead, ids=(f"drawing_rev_b r{rev} ppo seed 0",), accent=accent)

    paper = EXP / "paper_to_world/artifacts/drawing_2"
    drawing = EXP / "report_drawing_2/artifacts/drawing.png"
    world = paper / "render_r1.png"
    frame = standard("From a sketch to a playable level", "SKETCH WORLD", "Code-drawn example  /  Fast CV  /  Unreal Engine")
    photo(frame, drawing, (72, 227, 836, 704))
    photo(frame, world, (1009, 227, 836, 704))
    draw = ImageDraw.Draw(frame)
    label(draw, (958, 557), ">", 62, LIME, "Medium", "mm")
    yield Shot("drawing-to-world", "From a sketch to a playable level", 6.0, frame, [drawing, world])

    studio = read(OUT / "studio_live.json")
    yield footage("bring-it-to-life", "Bring it to life.", "Live Studio capture  /  Drawing 2",
                  OUT / studio["file"], 2.6, lead=0.95, ids=(studio["job_ids"][0],))

    original = EXP / "drawing_3/artifacts/drawing.png"
    hybrid = EXP / "drawing_3/artifacts/hybrid_overlay.png"
    frame = standard("Give the drawing a second look", "HYBRID INTERPRETATION",
                     "SAM 3.1 proposes masks  /  Gemma checks candidates  /  OpenCV measures geometry")
    photo(frame, original, (58, 222, 881, 720))
    photo(frame, hybrid, (977, 222, 881, 720))
    yield Shot("hybrid", "Give the drawing a second look", 5.7, frame, [original, hybrid])

    rev1, rev2 = paper / "render_r1.png", paper / "render_r2.png"
    frame = standard("Widen the river. Keep the placed tree.", "DRAWING REVISION",
                     "Drawing 2 to Drawing 2-B  /  Recorded Unreal renders")
    for x, art in ((71, rev1), (976, rev2)):
        photo(frame, art, (x, 231, 870, 678))
    draw = ImageDraw.Draw(frame)
    label(draw, (104, 920), "Original drawing", 28)
    label(draw, (1010, 920), "Wider river", 28, LIME)
    yield Shot("revision", "Widen the river. Keep the placed tree.", 5.5, frame, [rev1, rev2])

    theme = EXP / "kiroween_theme/artifacts/renders"
    frame = standard("Draw a moon. Change the mood.", "WORLD VARIANTS",
                     "Recorded Unreal scenes  /  The haunted preset adds pines and graveyard props")
    day, night = theme / "day.png", theme / "night_haunted.png"
    photo(frame, day, (55, 235, 879, 650), (120, 155, 1160, 805), cover=True)
    photo(frame, night, (984, 235, 879, 650), (120, 155, 1160, 805), cover=True, gamma=0.66)
    draw = ImageDraw.Draw(frame)
    label(draw, (72, 921), "Daylight", 31)
    label(draw, (1001, 921), "Moonlight + haunted preset", 31, LIME)
    yield Shot("world-variants", "Draw a moon. Change the mood.", 4.8, frame, [day, night])

    fix = OUT / "studio_fix.png"
    frame = standard("Preview the bridge fix in Studio", "LEVEL TEST",
                     "Studio estimates a bridge length that reaches both banks.")
    photo(frame, fix, (68, 220, 1110, 715), (487, 186, 1162, 716))
    photo(frame, fix, (1260, 251, 583, 473), (1179, 185, 1561, 490))
    photo(frame, fix, (1260, 763, 545, 153), (480, 896, 748, 991))
    yield Shot("studio-fix", "Preview the bridge fix in Studio", 7.2, frame, [fix], (studio["job_ids"][1],))

    replay = STUDIO / "replay_comparison.json"
    stats = read(replay)
    if not stats["same_sampled_starts"]:
        raise ValueError("The replay comparison has different sampled start positions.")
    frame = standard("Reproduce the test from the terminal", "EXPORT PLAYTEST",
                     f"Same sampled starts  /  seed {stats['seed']}  /  Recorded Unreal runs")
    draw = ImageDraw.Draw(frame)
    draw.rounded_rectangle((72, 249, 1848, 881), 30, fill="#172521", outline="#304039", width=2)
    label(draw, (117, 311), "python -u apps/world_mcp/playtest_bundle.py playtest_r3.json --compare playtest_r2.json", 33, LIME)
    label(draw, (1000, 432), "BEFORE", 25, MUTE, anchor="rt")
    label(draw, (1680, 432), "AFTER", 25, MUTE, anchor="rt")
    result_lines(draw, [(r["before"], r["after"], r["runs"]) for r in stats["controllers"]],
                 ("Learned PPO tester", "Reference controller"), 486)
    yield Shot("terminal", "Reproduce the test from the terminal", 7.8, frame, [replay],
               (stats["before_job"], stats["after_job"]))

    mcp = EXP / "kiro_level_doctor/artifacts/codex_mcp"
    report = read(mcp / "summary.json")
    frame = standard("Preview, approve, and retest via MCP", "CODEX × LEVEL DOCTOR",
                     "Separate Codex MCP run  /  Same route and seed  /  Extension approved by the user")
    before, after = mcp / "before_result.png", mcp / "after_result.png"
    photo(frame, before, (40, 222, 880, 695))
    photo(frame, after, (1000, 222, 880, 695))
    draw = ImageDraw.Draw(frame)
    for x, side in ((112, "before"), (1072, "after")):
        ppo, reference = report[side]["controllers"]
        label(draw, (x, 918), f"{side.title()}  /  PPO {ppo['label'].split(' ')[0]}  /  Ref {reference['label'].split(' ')[0]}",
              32, LIME if side == "after" else "#ffc4ae")
    yield Shot("mcp", "Preview, approve, and retest via MCP", 7.0, frame, [before, after, mcp / "summary.json"],
               (report["before"]["job_id"], report["after"]["job_id"]))

    race = EXP / "race_tester/artifacts"
    yield footage("race", "Race the ghost.", "Scripted player probe vs. a recorded PPO run.",
                  race / "race_smoke.mp4", 5.0, lead=5.9, ids=(read(race / "race.json")["job"],))
    yield footage("closing", "Sketch World", "Draw it. Play it. Test it again.",
                  featured / "bridge-r3/bridge-r3.mp4", 5.4, lead=6.6)


def encode(*args):
    subprocess.run([FFMPEG, "-nostdin", "-y", "-v", "error", *map(str, args)], check=True)


def render(shot, workspace):
    art = workspace / f"{shot.key}.png"
    shot.image.save(art)
    target = workspace / f"{shot.key}.mp4"
    if shot.video:
        inputs = ["-ss", shot.lead, "-i", shot.video, "-i", art]
        motion = (f"[0:v]scale={SIZE[0]}:{SIZE[1]}:force_original_aspect_ratio=increase:flags=lanczos,"
                  f"crop={SIZE[0]}:{SIZE[1]}:y=0,setsar=1,fps={FPS},"
                  f"tpad=stop_mode=clone:stop_duration={shot.seconds}[game];[game][1:v]overlay")
        filters = ["-filter_complex_threads", 2, "-filter_complex", motion]
    else:
        inputs = ["-loop", 1, "-framerate", FPS, "-i", art]
        filters = []
    encode(*inputs, *filters, "-t", shot.seconds, "-an", "-c:v", "libx264", "-threads", 4,
           "-preset", "fast", "-crf", 15, "-pix_fmt", "yuv420p", "-r", FPS, target)
    return target


def score(path, shots):
    rate = 48000
    length = sum(shot.seconds for shot in shots)
    mix = np.zeros((round(rate * length), 2), dtype=np.float32)

    def tone(start, duration, note, gain, pan=0.5, decay=3.0):
        first = round(start * rate)
        t = np.arange(min(round(duration * rate), len(mix) - first)) / rate
        hz = 440 * 2 ** ((note - 69) / 12)
        env = np.minimum(t / 0.045, 1) * np.minimum((duration - t) / 0.22, 1) * np.exp(-decay * t / duration)
        voice = gain * env * (np.sin(2 * np.pi * hz * t) + 0.17 * np.sin(4 * np.pi * hz * t))
        mix[first:first + len(voice)] += voice[:, None] * np.array([np.sqrt(1 - pan), np.sqrt(pan)])

    beat = 60 / 104
    chords = [(45, 57, 60, 64), (41, 57, 60, 65), (48, 55, 60, 64), (43, 55, 59, 62)]
    phrase = (0, 2, 1, 3, 2, 1, 3, 2)
    for bar in range(int(length / (4 * beat)) + 1):
        start = bar * 4 * beat
        chord = chords[bar % len(chords)]
        for note, pan in zip(chord, (0.5, 0.22, 0.74, 0.58), strict=True):
            tone(start, 5 * beat, note, 0.10, pan, decay=1.1)
        for step, index in enumerate(phrase):
            tone(start + step * beat / 2, 0.75, chord[index] + 12, 0.052, 0.25 + 0.5 * (step % 2))
    cut = 0.0
    for shot in shots[:-1]:
        cut += shot.seconds
        tone(cut, 0.7, 76, 0.074, 0.58)
        tone(cut + 0.10, 0.8, 81, 0.054, 0.42)
    fade_out = round(1.85 * rate)
    mix[-fade_out:] *= np.linspace(1, 0, fade_out)[:, None]
    with wave.open(str(path), "wb") as wav:
        wav.setparams((2, 2, rate, 0, "NONE", "not compressed"))
        wav.writeframes((np.clip(mix, -1, 1) * 32767).astype("<i2").tobytes())


def main():
    start = perf_counter()
    sequence = list(shots())
    duration = sum(shot.seconds for shot in sequence)
    assert duration < 180
    with TemporaryDirectory(dir=OUT) as tmp:
        workspace = Path(tmp)
        paths = [render(shot, workspace) for shot in tqdm(sequence, desc="Encoding Full HD video", unit="shot")]
        concat = workspace / "concat.txt"
        concat.write_text("".join(f"file '{path.name}'\n" for path in paths), encoding="utf-8")
        audio = workspace / "music.wav"
        score(audio, sequence)
        video = workspace / "submission_draft.mp4"
        encode("-f", "concat", "-safe", 0, "-i", concat, "-i", audio,
               "-map", "0:v:0", "-map", "1:a:0", "-c:v", "copy", "-c:a", "aac",
               "-af", "loudnorm=I=-18:TP=-1.5:LRA=7", "-ar", 48000, "-b:a", "192k", "-shortest",
               "-movflags", "+faststart", video)
        encode("-i", video, "-f", "null", "-")
        video.replace(OUT / video.name)

        sheet = Image.new("RGB", (1280, 216 * ((len(sequence) + 2) // 3)), INK)
        draw = ImageDraw.Draw(sheet)
        entries = []
        offset = 0.0
        for i, (shot, path) in enumerate(tqdm(zip(sequence, paths, strict=True), total=len(sequence), desc="Checking preview frames", unit="shot")):
            frame = workspace / "frame.png"
            encode("-ss", min(2, shot.seconds / 2), "-i", path, "-frames:v", 1, "-vf", "scale=408:230", frame)
            x, y = (i % 3) * 426 + 9, (i // 3) * 216 + 6
            with Image.open(frame) as preview:
                sheet.paste(preview.resize((342, 192), Image.Resampling.LANCZOS), (x + 30, y))
            label(draw, (x + 33, y + 194), f"{offset:04.1f}s  {shot.title}", 16, WHITE)
            entries.append(dict(shot=shot.key, title=shot.title, start_s=round(offset, 2), duration_s=shot.seconds,
                                sources=[p.relative_to(ROOT).as_posix() for p in shot.sources], run_ids=list(shot.ids)))
            offset += shot.seconds
        sheet.save(OUT / "contact_sheet.png")
    (OUT / "clips.json").write_text(json.dumps(dict(draft="submission_draft.mp4", duration_s=round(duration, 2),
        width=SIZE[0], height=SIZE[1], fps=FPS, audio="original instrumental score", clips=entries), indent=2) + "\n", encoding="utf-8")
    rows = "".join(f'<li>{x["start_s"]:05.1f}s · {escape(x["title"])}</li>' for x in entries)
    (HERE / "RESULTS.html").write_text(
        '<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width">'
        '<title>Sketch World demo</title><style>body{background:#111b19;color:#f5f7ee;font:1.1rem system-ui;'
        'margin:2rem auto;padding:1rem;max-width:70rem}video,img{width:100%;border-radius:12px}a{color:#d1fa92}</style>'
        '<h1>Sketch World demo</h1><video controls preload="metadata" src="artifacts/submission_draft.mp4"></video>'
        f'<ol>{rows}</ol><img src="artifacts/contact_sheet.png" alt="Frame from each scene"></html>', encoding="utf-8")
    print(f"submission_draft.mp4: {duration:.1f}s, Full HD, {len(sequence)} shots ({perf_counter() - start:.1f}s wall time)")


if __name__ == "__main__":
    main()
