"""Cut a labeled English award preview from measured local evidence and engine footage."""
import hashlib
import json
import subprocess
from pathlib import Path
from timeit import default_timer

from PIL import Image, ImageDraw, ImageFont, ImageOps
from tqdm import tqdm

HERE = Path(__file__).resolve().parents[2] / 'runtime/award-evidence'  # cut outputs
ROOT = Path(__file__).resolve().parents[2]
PREVIOUS = ROOT / 'runtime/release-evidence'
OUT = HERE / 'award-cut'
OUT.mkdir(exist_ok=True)
FONTS = ROOT / 'apps/studio/assets/fonts'
W, H = 1920, 1080

clips = [
    (12, 'Draw it. Play it. Change it.', 'Paper sketch to a playable, versioned Unreal world.',
     [(HERE/'inputs/pazar-yeni.png', 'ImageGen marker sketch'),
      (HERE/'windows-showcase-render/baseline_unreal.png', 'Packaged Unreal player')]),
    (15, 'Read the sketch in layers', 'OpenCV traces red ink. SAM 3.1 masks objects. Gemma checks candidates.',
     [(HERE/'input-gece-kampi-yeni-phase-4.png', 'Studio during a live model run'),
      (HERE/'market-showcase/overlay.png', 'Editable geometry in metres')]),
    (15, 'Move the start on the map', 'The start changed from 0.60 to 2.49 m. The other 28 route points stayed put.',
     [(HERE/'route-before-chromium.png', 'Walkable-boundary warning'),
      (HERE/'route-corrected-chromium.png', 'Correction saved in Studio')]),
    (13, 'Play the market in Unreal', 'The Windows player loads the exact tested scene JSON.',
     [(HERE/'windows-showcase-render/baseline_unreal.png', 'Village market')]),
    (18, 'Change the drawing, keep your edit', 'A revised sketch moved a stall and a road. The manually edited house stayed put.',
     [(PREVIOUS/'studio-market/01-transform.png', 'Manual house transform'),
      (PREVIOUS/'studio-market/02-preview.png', 'Second drawing revision preview')]),
    (16, 'Draw the rules of the level', 'A required checkpoint gates the goal. A collectible awards progress once.',
     [(HERE/'authored-gameplay-drawing.png', 'Checkpoint and collectible placed in Studio'),
      (HERE/'authored-gameplay-test.png', 'Real engine telemetry across 20 trials')]),
    (17, 'Find what blocks the route', 'The engine observed a stall by the rock. The proposed move kept the route fixed.',
     [(HERE/'obstacle-before-plot.png', 'Before • PPO 0/10, reference 0/10'),
      (HERE/'obstacle-after-plot.png', 'After • PPO 10/10, reference 10/10')]),
    (16, 'Keep the editor in the loop', 'Preview a transform, reject a stale preview, then save the current editor values.',
     [(HERE/'editor-transform-preview.png', 'Editor transform preview in Studio'),
      (HERE/'editor-transform-applied.png', 'Saved revision and portable scene export')]),
    (15, 'Give each world a visual identity', 'Market and camp were re-tested with the same forty starts after lighting and dressing.',
     [(HERE/'polish/after/market/baseline_unreal.png', 'Village market'),
      (HERE/'polish-camp-wide/after/camp/baseline_unreal.png', 'Night camp')]),
    (13, 'Sketch World', 'Kiro specs and MCP tools tie changes to a repeatable physics check.',
     [(HERE/'route-playtest-chromium.png', 'Local demo preview • Kiro IDE approval scene pending')]),
]


def font(name, size):
    return ImageFont.truetype(FONTS / name, size)


def slide(panels, title, line, index):
    image = Image.new('RGB', (W, H), '#eaf1e4')
    draw = ImageDraw.Draw(image)
    for x in range(0, W, 64):
        draw.line((x, 0, x, H), fill='#dde7d6', width=1)
    for y in range(0, H, 64):
        draw.line((0, y, W, y), fill='#dde7d6', width=1)
    draw.rectangle((0, 0, W, 16), fill='#5c3624')
    brand = font('Creepster-Regular.ttf', 40)
    ui = font('Fredoka-wdth-wght.ttf', 31)
    detail = font('Fredoka-wdth-wght.ttf', 26)
    draw.text((57, 37), 'SKETCH WORLD', fill='#245821', font=brand)
    draw.text((57, 106), title, fill='#17281f', font=font('PatrickHand-Regular.ttf', 80))
    draw.text((57, 207), line, fill='#284031', font=ui)
    margin, gap, socket_y, socket_h = 52, 25, 277, 713
    tile_w = (W - 2*margin - (len(panels) - 1)*gap) // len(panels)
    for pos, (path, label) in enumerate(panels):
        x = margin + pos*(tile_w+gap)
        draw.rounded_rectangle((x, socket_y, x+tile_w, socket_y+socket_h), radius=17, fill='#fffcf1', outline='#a5b59d', width=3)
        with Image.open(path) as raw:
            thumb = ImageOps.contain(raw.convert('RGB'), (tile_w-28, socket_h-82), Image.Resampling.LANCZOS)
            image.paste(thumb, (x+(tile_w-thumb.width)//2, socket_y+10+(socket_h-82-thumb.height)//2))
        draw.text((x+22, socket_y+socket_h-54), label, fill='#244533', font=detail)
    draw.text((58, 1021), 'KIROWEEN 2026  /  FRANKENSTEIN', fill='#415648', font=detail)
    draw.text((W-58, 1021), f'{index:02d} / {len(clips):02d}', fill='#415648', font=detail, anchor='ra')
    return image


started = default_timer()
metadata = []
parts = []
motion = OUT/'market-motion/market_motion.mp4'
motion_record = OUT/'market-motion/record.json'
for number, (duration, title, line, panels) in enumerate(tqdm(clips, desc='English award cut'), 1):
    still = OUT/f'shot_{number:02}.png'
    slide(panels, title, line, number).save(still)
    part = OUT/f'shot_{number:02}.mp4'
    source = ['-loop','1','-framerate','30','-i',str(still),'-vf','format=yuv420p']
    if number == 4 and motion.exists() and motion_record.exists():
        origin = json.loads(motion_record.read_text(encoding='utf-8'))
        assert origin['world'] == 'studio_82fab27e74' and origin['result'] == 'success' and origin['fps'] == 60
        cover = Image.new('RGBA', (W,H))
        draw = ImageDraw.Draw(cover)
        draw.rounded_rectangle((36,35,605,125),radius=16,fill=(22,41,31,229))
        draw.text((57,49),'Village market',font=font('PatrickHand-Regular.ttf',40),fill='white')
        draw.text((57,90),'Engine capture · one frozen PPO run',font=font('Fredoka-wdth-wght.ttf',24),fill='#d5e6d4')
        caption = OUT/'market-motion-overlay.png'
        cover.save(caption)
        source = ['-i',str(motion),'-loop','1','-framerate','30','-i',str(caption),'-filter_complex',
                  '[0:v]fps=30,scale=1920:1080[base];[base][1:v]overlay=0:0:shortest=1,format=yuv420p']
        panels = [(motion,'Engine footage'),(motion_record,'Capture provenance')]
    subprocess.run(['ffmpeg','-hide_banner','-loglevel','error','-y',*source,
                    '-t',str(duration),'-c:v','libx264','-threads','3','-preset','veryfast',
                    '-crf','16','-r','30',str(part)],check=True)
    parts.append(part)
    metadata.append(dict(title=title, seconds=duration, sources=[dict(path=str(p), sha256=hashlib.sha256(p.read_bytes()).hexdigest()) for p,_ in panels]))
    print(f'{number:02}: {title} · {duration}s',flush=True)
listing = OUT/'ordered.txt'
listing.write_text(''.join(f"file '{p.name}'\n" for p in parts),encoding='utf-8')
output = OUT/'sketch-world-award-preview.mp4'
subprocess.run(['ffmpeg','-hide_banner','-loglevel','error','-y','-f','concat','-safe','0','-i',str(listing),'-c','copy','-movflags','+faststart',str(output)],check=True)
probe = json.loads(subprocess.check_output(['ffprobe','-v','error','-show_format','-show_streams','-of','json',str(output)],text=True))
seconds = float(probe['format']['duration'])
assert seconds == sum(shot[0] for shot in clips) == 150
(OUT/'cut.json').write_text(json.dumps(dict(duration_s=seconds, dimensions=[W,H], status='draft, evidence storyboard',
    chapters=metadata, elapsed_s=round(default_timer()-started,2)),indent=2),encoding='utf-8')
print(f'{output}: {seconds:.2f}s at {W}x{H}, elapsed {default_timer()-started:.1f}s',flush=True)
