"""Make a paper-first alternate edit using Sketch World's own lab artwork."""

from functools import lru_cache
import hashlib
from pathlib import Path
from tempfile import TemporaryDirectory
import wave

import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageOps
from playwright.sync_api import sync_playwright

from make_route_cut import EXP, FPS, H, ROOT, W, Layer, Scene, export, read, soundtrack, transparent

HERE = Path(__file__).resolve().parent
OUT = HERE / "artifacts/lab-cut"
LAB = ROOT / "apps/studio/assets/lab"
FONTS = LAB.parent / "fonts"
ARCHIVE = HERE / "artifacts/cinematic/captures"
OUTPUT = "sketch-world-paper-lab-1440p60.mp4"
WALL, TILE, INK, GREEN = "#eef2e6", "#dce3d2", "#24322a", "#2f6b2a"
SOFT, COPPER, SPARK, PAPER = "#526653", "#b8662e", "#ffe14d", "#fffdf4"


@lru_cache
def font(size, family):
    files = {"title": "Creepster-Regular.ttf", "hand": "PatrickHand-Regular.ttf", "text": "Fredoka-wdth-wght.ttf"}
    return ImageFont.truetype(FONTS / files[family], size)


def write(draw, xy, text, size, color=INK, family="text", anchor="lt"):
    draw.text(xy, text, font=font(size, family), fill=color, anchor=anchor)


def lab_page(step, title, foot):
    art = Image.new("RGB", (W, H), WALL)
    d = ImageDraw.Draw(art)
    for x in range(0, W, 80):
        d.line((x, 0, x, H), TILE, 2)
    for y in range(0, H, 80):
        d.line((0, y, W, y), TILE, 2)
    d.rectangle((0, 0, W, 155), fill=PAPER)
    d.rectangle((0, 150, W, 158), fill=COPPER)
    write(d, (104, 43), "SKETCH WORLD", 70, GREEN, "title")
    d.rounded_rectangle((882, 78, 2206, 86), 4, fill=COPPER)
    for idx, name in enumerate(("Draw", "Photograph", "Upload", "Play")):
        x = 900 + idx * 430
        color = SPARK if idx == step else "#9bd16e" if idx < step else "#f9fbf5"
        d.ellipse((x - 28, 55, x + 28, 111), fill=color, outline=GREEN, width=3)
        write(d, (x, 83), str(idx + 1), 31, INK, "text", "mm")
        write(d, (x, 124), name, 23, SOFT, "text", "mt")
    write(d, (104, 219), title, 104, INK, "hand")
    d.line((104, 1312, W - 104, 1312), fill="#a5b89f", width=2)
    write(d, (106, 1343), foot, 29, SOFT)
    return art


def card(image, width, height, crop=None, tape=False):
    with Image.open(image) as raw:
        source = raw.convert("RGB")
    if crop:
        source = source.crop(crop)
    source = ImageOps.contain(source, (width - 42, height - 42), Image.Resampling.LANCZOS)
    art = transparent(source.width + 42, source.height + 42)
    d = ImageDraw.Draw(art)
    d.rounded_rectangle((11, 13, art.width - 1, art.height - 1), 17, fill="#b2bea9")
    d.rounded_rectangle((0, 0, art.width - 11, art.height - 12), 17, fill=PAPER, outline="#8e9d84", width=2)
    art.paste(source, (15, 15))
    if tape:
        d.polygon([(9, 35), (102, 3), (112, 27), (17, 60)], fill=(255, 215, 67, 220))
        x = art.width - 120
        d.polygon([(x, 3), (x + 93, 35), (x + 85, 60), (x - 10, 27)], fill=(255, 215, 67, 220))
    return art


def camera_card(photo):
    art = transparent(1445, 887)
    d = ImageDraw.Draw(art)
    d.rounded_rectangle((0, 0, 1444, 886), 49, fill="#2f3930", outline="#54624a", width=7)
    with Image.open(photo) as source:
        shot = ImageOps.fit(source.convert("RGB"), (1219, 805), Image.Resampling.LANCZOS)
    art.paste(shot, (40, 40))
    for x, y, sx, sy in ((95, 92, 1, 1), (1206, 92, -1, 1), (95, 792, 1, -1), (1206, 792, -1, -1)):
        d.line((x, y + 53 * sy, x, y, x + 53 * sx, y), fill=PAPER, width=8)
    d.ellipse((1303, 387, 1405, 489), fill="#283629", outline=PAPER, width=5)
    d.ellipse((1313, 397, 1395, 479), fill=PAPER)
    return art


def sketch_marks():
    sheet = transparent(790, 590)
    d = ImageDraw.Draw(sheet)
    d.rounded_rectangle((11, 12, 789, 589), 26, fill="#bec9b5")
    d.rounded_rectangle((0, 0, 777, 575), 23, fill=PAPER, outline="#9ba78e", width=3)
    for y in range(66, 564, 54):
        d.line((30, y, 749, y), fill="#edf0e7", width=3)
    river = transparent(*sheet.size)
    d = ImageDraw.Draw(river)
    d.line(((441, 25), (459, 98), (442, 174), (419, 259), (453, 346), (440, 439), (463, 551)),
           fill="#5aa9da", width=62, joint="curve")
    route = transparent(*sheet.size)
    d = ImageDraw.Draw(route)
    d.rounded_rectangle((354, 239, 531, 295), 10, fill="#efca8b", outline=COPPER, width=7)
    d.line(((71, 270), (249, 255), (355, 269), (529, 264), (597, 311), (661, 437)), fill="#bc4334", width=11, joint="curve")
    return [Layer(sheet, 114, 490), Layer(river, 114, 490, 0.39), Layer(route, 114, 490, 1.13)]


def creature(work):
    svg = (LAB / "monster.svg").read_text(encoding="utf-8")
    css = (LAB / "lab.css").read_text(encoding="utf-8")
    with sync_playwright() as p, p.chromium.launch() as browser:
        page = browser.new_page(viewport={"width": 520, "height": 1040})
        page.set_content(f'<style>{css}\nhtml,body{{margin:0;background:transparent}}.monster-wrap{{width:500px}}</style>'
                         f'<div class="monster-wrap mood-happy hand-on eyes-on brain-on heart-on legs-on arms-on">{svg}</div>')
        path = work / "monster.png"
        page.locator(".monster-wrap").screenshot(path=path, omit_background=True)
    with Image.open(path) as raw:
        return raw.convert("RGBA")


def live(title, detail, take, duration, lead, name):
    art = transparent()
    d = ImageDraw.Draw(art)
    d.rounded_rectangle((92, 99, 719, 202), 30, fill=PAPER, outline=GREEN, width=4)
    write(d, (121, 127), "SKETCH WORLD  /  UNREAL", 43, GREEN, "title")
    d.rounded_rectangle((84, 1081, 2268, 1348), 39, fill=(248, 254, 236, 244), outline=GREEN, width=4)
    d.rounded_rectangle((109, 1111, 123, 1312), 6, fill=SPARK)
    write(d, (155, 1115), title, 94, INK, "hand")
    write(d, (159, 1241), detail, 37, SOFT)
    return Scene(name, duration, [Layer(art)], [take], take, lead)


def edit(monster):
    session = read(OUT / "studio-session.json")
    photo = OUT / session.get("photo_file", "input-photo.jpg")
    meta = OUT / "studio-session.json"
    real_world = OUT / "captures/photo-world/photo-world.mp4"
    record = read(real_world.with_name("record.json"))
    if (record["world"], record["fps"]) != (session["world"], FPS):
        raise ValueError("The playable Unreal take must come from the recorded Studio upload")
    if hashlib.sha256(photo.read_bytes()).hexdigest() != session["photo_sha256"]:
        raise ValueError("The phone image differs from the Studio input")
    disclosure = ("Simulated phone photo  •  Actual Studio upload and Unreal render"
                  if session["input_provenance"].startswith("synthetic") else "Supplied image  •  Actual Studio upload and Unreal render")
    rectified = OUT / "rectified.png"
    opening = lab_page(0, "Draw a world on paper.", disclosure)
    d = ImageDraw.Draw(opening)
    write(d, (108, 363), "Sketch a river, a bridge and a red route.", 43, SOFT)
    write(d, (108, 1184), "Then bring that exact map to life.", 56, GREEN, "hand")
    yield Scene("Draw a map on paper", 4.5, [Layer(opening), *sketch_marks(),
                Layer(monster.resize((338, 692), Image.Resampling.LANCZOS), 2070, 497, 0.55, 25),
                Layer(card(rectified, 1059, 753, tape=True), 1011, 455, 0.18, 22)], [rectified, LAB / "monster.svg", meta])

    shoot = lab_page(1, "Take a photo of the page.", disclosure)
    d = ImageDraw.Draw(shoot)
    write(d, (106, 505), "Keep the whole drawing", 49, INK)
    write(d, (106, 573), "inside the frame.", 49, INK)
    write(d, (106, 730), "The photo is the level input.", 53, GREEN, "hand")
    yield Scene("Photograph the drawing", 4.2, [Layer(shoot), Layer(camera_card(photo), 983, 373, 0.28, 29)], [photo, meta])

    studio = OUT / "studio-upload.png"
    upload = lab_page(2, "Upload your map to the lab.", disclosure)
    d = ImageDraw.Draw(upload)
    write(d, (112, 1203), "Studio straightens the photo and keeps the marks where you drew them.", 44, GREEN, "hand")
    yield Scene("Upload the same photo to Studio", 5.3, [Layer(upload),
                Layer(card(studio, 2230, 827, crop=(12, 101, 1540, 861)), 380, 352, 0.17, 25)], [studio, photo, meta])

    overlay = OUT / "overlay.png"
    mapped = lab_page(2, "The lab reads the drawing.", "Live hybrid run  •  SAM 3.1 + Gemma + OpenCV")
    d = ImageDraw.Draw(mapped)
    write(d, (138, 1160), "Straightened photo", 44, SOFT, "hand")
    write(d, (1340, 1160), "Extracted objects and route", 44, GREEN, "hand")
    yield Scene("Interpret the drawing's geometry", 5.1, [Layer(mapped), Layer(card(rectified, 1105, 777, tape=True), 110, 365, 0.12, 15),
                Layer(card(overlay, 1105, 777, tape=True), 1320, 365, 0.85, 20)], [rectified, overlay, meta])

    built = OUT / "studio-built.png"
    spark = lab_page(3, "It's alive!", disclosure)
    d = ImageDraw.Draw(spark)
    d.polygon([(328, 377), (238, 651), (354, 638), (300, 863), (517, 535), (388, 550), (479, 377)], fill=SPARK, outline=COPPER, width=5)
    write(d, (121, 984), "Build the world", 75, GREEN, "hand")
    yield Scene("Build the world", 2.65, [Layer(spark),
                Layer(card(built, 1680, 890, crop=(12, 100, 1535, 866)), 701, 362, 0.24, 18)], [built, meta])

    overhead = OUT / "unreal-overview.png"
    match = lab_page(3, "Your river. Your bridge. Your level.", "Side by side  •  Uploaded photo and its Unreal world")
    d = ImageDraw.Draw(match)
    write(d, (156, 1164), "The map you drew", 44, SOFT, "hand")
    write(d, (1340, 1164), "The same map from above in Unreal", 44, GREEN, "hand")
    with Image.open(overhead) as source:
        content_box = source.convert("L").point(lambda value: 255 if value > 22 else 0).getbbox()
    yield Scene("Match the uploaded map to the Unreal world", 5.1, [Layer(match),
                Layer(card(rectified, 1108, 788, tape=True), 111, 359, 0.08, 14),
                Layer(card(overhead, 1108, 788, crop=content_box, tape=True), 1320, 359, 0.62, 24)], [rectified, overhead, meta])

    lead = min(4.6, max(0.15, record["frames"] / FPS - 8.2))
    playable = live("Walk inside your drawing.", "The tester follows the route from the uploaded map.",
                    real_world, min(8.0, record["frames"] / FPS - lead - 0.1), lead, "The uploaded drawing in Unreal")
    playable.sources.append(meta)
    playable.jobs = [session["world"]]
    yield playable

    edits = lab_page(3, "Then test and revise the level.", "A separate bridge test  •  Drawing 2-B  •  Seed 0")
    d = ImageDraw.Draw(edits)
    write(d, (113, 391), "The lab can find where a run fails.", 54, INK, "hand")
    write(d, (113, 477), "Edit the bridge and run the same route again.", 54, INK, "hand")
    write(d, (114, 716), "Short bridge", 40, SOFT)
    write(d, (114, 789), "6/10", 95, COPPER, "title")
    write(d, (668, 716), "Extended bridge", 40, SOFT)
    write(d, (668, 789), "10/10", 95, GREEN, "title")
    write(d, (115, 1005), "Learned PPO tester crossings across matched starts.", 34, SOFT)
    report = EXP / "playtest_report_v2/artifacts/drawing_rev_b_r2/db7f9b5deb644d6290c5066ee3e1e69c/result.json"
    fixed = EXP / "playtest_report_v2/artifacts/drawing_rev_b_r3/bc13ea0addc646198101b477b041df22/result.json"
    if [next(s for s in read(p)["summary"] if s["controller"] == "ppo_jump")["successes"] for p in (report, fixed)] != [6, 10]:
        raise ValueError("The recorded bridge results differ from the illustrated result card")
    yield Scene("See what a revised level changes", 4.7, [Layer(edits), Layer(monster.resize((451, 922), Image.Resampling.LANCZOS),
                1680, 336, 0.25, 25)], [report, fixed, LAB / "monster.svg"])

    before = ARCHIVE / "bridge-2/bridge-2.mp4"
    after = ARCHIVE / "bridge-3/bridge-3.mp4"
    yield live("The tester falls at the gap.", "Drawing 2-B  /  Before the bridge extension",
               before, 3.3, 1.35, "Short bridge")
    yield live("The revised bridge holds.", "Drawing 2-B  /  Same route, after the bridge extension",
               after, 4.9, 3.9, "Extended bridge")


def lab_score(path, scenes):
    soundtrack(path, scenes)
    with wave.open(str(path), "rb") as score:
        params = score.getparams()
        audio = np.frombuffer(score.readframes(params.nframes), dtype="<i2").reshape(-1, 2).astype(np.float32) / 32768
    rng = np.random.default_rng(22)
    for scene_name, offset, length, gain, pitch in (
        ("Photograph the drawing", 1.0, 0.12, 0.14, 950),
        ("Build the world", 0.28, 0.48, 0.18, 122),
    ):
        elapsed = 0.0
        for scene in scenes:
            if scene.name == scene_name:
                break
            elapsed += scene.seconds
        index = round((elapsed + offset) * params.framerate)
        t = np.arange(round(length * params.framerate)) / params.framerate
        envelope = np.minimum(t / 0.012, 1) * np.exp(-6 * t / length)
        effect = (0.65 * rng.uniform(-1, 1, len(t)) + 0.35 * np.sin(2 * np.pi * pitch * t)) * envelope * gain
        audio[index:index + len(t)] += effect[:, None]
    with wave.open(str(path), "wb") as score:
        score.setparams(params)
        score.writeframes((np.clip(audio, -1, 1) * 32767).astype("<i2").tobytes())


def main():
    with TemporaryDirectory() as folder:
        export(list(edit(creature(Path(folder)))), OUT, OUTPUT, "lab-cut.json", "Sketch World | The Paper Lab Cut",
               audio_builder=lab_score)


if __name__ == "__main__":
    main()
