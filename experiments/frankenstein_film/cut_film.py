"""Edit a single, verified Studio-to-Unreal story into the Frankenstein demo film."""
from dataclasses import dataclass
import hashlib
import json
import math
from pathlib import Path
import shutil
import subprocess
import sys
from timeit import default_timer

from PIL import Image, ImageDraw, ImageFont, ImageOps
from tqdm import tqdm

from score import score

HERE = Path(__file__).resolve().parents[2] / 'runtime/award-evidence/frankenstein-film'  # recorded takes and edits
ROOT = Path(__file__).resolve().parents[2]
FFMPEG = shutil.which('ffmpeg')
FFPROBE = shutil.which('ffprobe')
OUT = HERE / 'edit'
OUT.mkdir(exist_ok=True)
W, H = 1920, 1080
LIME, PAPER, COPPER = '#deff83', '#f7f4e5', '#d59b61'
FONT_PATH = ROOT / 'apps/studio/assets/fonts'
SANS_PATH = Path('C:/Windows/Fonts/segoeuib.ttf')

read = lambda path: json.loads(path.read_text(encoding='utf-8'))
font = lambda size: ImageFont.truetype(str(SANS_PATH), size)
monster = lambda size: ImageFont.truetype(str(FONT_PATH / 'Creepster-Regular.ttf'), size)


def plate(name, kicker='', title='', subtitle='', style='tag'):
    layer = Image.new('RGBA', (W, H))
    draw = ImageDraw.Draw(layer)
    if style in ('hook', 'end'):
        for x in range(1260):
            opacity = round((212 if style=='hook' else 240)*(1-x/1260)**1.45)
            draw.line((x, 0, x, H), fill=(10, 21, 17, opacity))
        x = 100
        y = 688 if style == 'hook' else 395
        draw.line((x, y-40, x+132, y-40), fill=LIME, width=4)
        draw.text((x,y), kicker.upper(), font=font(25), fill=LIME)
        draw.text((x-2,y+27), title, font=monster(118 if style=='end' else 110), fill=PAPER,
                  stroke_width=2, stroke_fill='#12261c')
        draw.text((x,y+159), subtitle, font=font(35), fill=PAPER)
    elif style == 'tag':
        label = title or kicker
        if label:
            width = round(max(draw.textlength(label, font=font(46)), draw.textlength(kicker.upper(),font=font(21)),
                              draw.textlength(subtitle,font=font(25))) + 74)
            x,y = 75, 845 if subtitle else 895
            draw.rounded_rectangle((x,y,x+width,1030), radius=22, fill=(12, 26, 20, 234))
            draw.line((x+2,y+25,x+2,1002), fill=LIME, width=5)
            draw.text((x+33,y+14), kicker.upper(),font=font(21),fill=LIME)
            draw.text((x+31,y+45),label,font=font(46),fill=PAPER)
            if subtitle:
                draw.text((x+33,y+109),subtitle,font=font(25),fill=PAPER)
    elif style == 'corner':
        width=round(draw.textlength(title, font=font(28)))+64
        draw.rounded_rectangle((65,55,65+width,114),radius=15,fill=(13,28,22,226))
        draw.text((97,66),title,font=font(28),fill=LIME)
    path = OUT / f'{name}-overlay.png'
    layer.save(path)
    return path


def board():
    paper = Image.new('RGB', (W,H), '#11251e')
    d = ImageDraw.Draw(paper)
    for x in range(32, W, 48):
        d.line((x,0,x,H),fill='#1a3329',width=1)
    for y in range(20, H, 48):
        d.line((0,y,W,y),fill='#1a3329',width=1)
    for x0,x1 in [(61,W-62),(94,W-95)]:
        d.line((x0,74,x1,74),fill=COPPER if x0==61 else '#304237',width=3)
    return paper,d


def mount(img, paper, rect, rotate=0):
    img = ImageOps.contain(img.convert('RGB'), (rect[2], rect[3]), Image.Resampling.LANCZOS)
    img = ImageOps.expand(img, border=7, fill='#ede4c8')
    img = img.convert('RGBA').rotate(rotate, expand=True, resample=Image.Resampling.BICUBIC)
    xy=(rect[0]+(rect[2]-img.width)//2,rect[1]+(rect[3]-img.height)//2)
    paper.paste(img,xy,img)


def map_cards(session):
    first,second = (Image.open(ROOT / f'runtime/studio_sessions/{session}' / name).convert('RGB')
                    for name in ('drawing.png','revision_candidate_r2.png'))
    intro,d = board()
    mount(first,intro,(760,146,1060,810),rotate=-2.8)
    d.text((102,280),'FRANKENSTEIN  /  THE SKETCH WORLD LAB',font=font(23),fill=LIME)
    d.text((95,331),'IT STARTS\nON PAPER',font=monster(108),fill=PAPER,spacing=-10)
    d.text((105,635),'One market.\nOne house to remember.',font=font(44),fill=PAPER,spacing=14)
    d.text((105,920),'Image-generated sketch used in Studio',font=font(22),fill='#bed1bd')
    intro.save(OUT/'paper.png')
    pair,d = board()
    d.text((108,112),'A second sketch',font=monster(79),fill=PAPER)
    d.text((111,222),'The green stall and its road move.',font=font(38),fill=LIME)
    for i,(im,k) in enumerate(((first,'EARLIER DRAWING'),(second,'NEXT DRAWING'))):
        draw=ImageDraw.Draw(im)
        # Positions are taken from the actual scene centres, expressed on the rectified paper.
        world = read(HERE / ('original.json' if i==0 else 'redraw.json'))
        e = next(e for e in world['entities'] if e['id']=='stall_2')
        x,y = (e['center_m'][n]/world['world_size_m'][n]*im.size[n] for n in range(2))
        draw.ellipse((x-49,y-38,x+49,y+38),outline='#2d9c54',width=7)
        rect = (99+i*882,300,830,620)
        mount(im,pair,rect,rotate=1.25 if i else -1.25)
        d.rounded_rectangle((rect[0],956,rect[0]+256,1008),radius=14,fill='#213b2d')
        d.text((rect[0]+18,969),k,font=font(23),fill=LIME)
    pair.save(OUT/'new-paper.png')


@dataclass
class Clip:
    name: str
    source: Path
    seconds: float
    start: float = 0
    speed: float = 1
    kind: str = 'ue'
    graphics: Path | None = None
    crop: str = ''
    cue: str = ''


def transcode(clip: Clip, out: Path):
    cmd=[FFMPEG,'-hide_banner','-loglevel','error','-y','-filter_threads','2','-filter_complex_threads','2']
    if clip.kind=='still':
        cmd += ['-loop','1','-framerate','60','-i',str(clip.source)]
    else:
        cmd += ['-ss',f'{clip.start:.5f}','-i',str(clip.source)]
    if clip.graphics:
        cmd += ['-i',str(clip.graphics)]
    filters=[]
    if clip.crop:
        filters.append(clip.crop)
    if clip.kind=='still':
        frames=round(clip.seconds*60)
        filters+=['scale=1920:1080',f"zoompan=z='1.018+0.026*on/{frames}':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d=1:s=1920x1080:fps=60"]
    else:
        if clip.speed!=1:
            filters.append(f'setpts={1/clip.speed:.6f}*(PTS-STARTPTS)')
        filters += ['fps=60','scale=1920:1080:force_original_aspect_ratio=decrease:flags=lanczos',
                    'pad=1920:1080:(ow-iw)/2:(oh-ih)/2:color=0x10251d','setsar=1']
    if clip.kind=='ue':
        filters.append('eq=saturation=1.14:contrast=1.035:gamma=0.99')
    effect = ','.join(filters)
    if clip.graphics:
        cmd += ['-filter_complex',f'[0:v]{effect}[base];[base][1:v]overlay=eof_action=repeat[out]','-map','[out]']
    else:
        cmd += ['-vf',effect]
    frames=round(clip.seconds*60)
    cmd += ['-frames:v',str(frames),'-an','-c:v','h264_nvenc','-preset','p5','-rc','vbr','-cq','16','-b:v','0',
            '-pix_fmt','yuv420p','-movflags','+faststart',str(out)]
    subprocess.run(cmd,check=True)
    probe=json.loads(subprocess.check_output([FFPROBE,'-v','error','-select_streams','v:0','-show_streams','-of','json',str(out)]))['streams'][0]
    assert int(probe['nb_frames'])==frames, (clip.name,frames,probe.get('nb_frames'))


def make():
    clock=default_timer()
    data=read(HERE/'browser/session.json')
    marks=data['moments']
    first_video=Path(data.get('first_capture', HERE/'browser/studio-session.webm'))
    second_video=Path(data.get('second_capture', first_video))
    views={r:read(HERE/f'unreal-{r}.json') for r in ('original','house-original','house-edit','redraw')}
    scene_files = {'original':'original','house-original':'original','house-edit':'hand-edit','redraw':'redraw'}
    by_hash = hashlib.file_digest
    sys.path.insert(0, str(ROOT/'apps/world_mcp'))
    from world_store import scene_sha256
    for r,n in views.items():
        assert n['source_sha256']==scene_sha256(read(HERE/f'{scene_files[r]}.json')), r
        assert Path(n['source']).parent.name==data['world'],n['source']
        with Path(n['clip']).open('rb') as inp:
            assert by_hash(inp,'sha256').hexdigest()==n['clip_hash']
    measurement=read(HERE/'playtest.json')
    assert measurement['metadata']['world']==data['world'] and measurement['metadata']['scene_sha256']==views['redraw']['source_sha256']
    baseline=read(HERE/'baseline.json')
    assert baseline['metadata']['scene_sha256']==views['original']['source_sha256']
    assert baseline['metadata']['seed']==measurement['metadata']['seed']==0
    assert baseline['metadata']['jump_policy_sha256']==measurement['metadata']['jump_policy_sha256']
    assert [r['start_m'] for r in baseline['results']]==[r['start_m'] for r in measurement['results']]
    assert [r['successes'] for r in baseline['summary']]==[r['successes'] for r in measurement['summary']]==[10,10]
    map_cards(data['session'])
    Image.open(HERE/'browser/interpreted.png').crop((438,123,1558,753)).save(OUT/'studio-ink-detail.png')
    distance=math.dist(data['house_before'][:2],data['house_after'][:2])

    def ue(r, name, seconds, offset=.18, end_speed=1, overlay=None, cue=''):
        take=views[r]
        hits=dict(take['starts'])
        return Clip(f'{r}-{name}',Path(take['clip']),seconds,hits[name]/60+offset,end_speed,'ue',overlay,cue=cue)

    def live(name,start,seconds,speed=1,crop='',overlay=None,cue='',resumed=False):
        return Clip(name,second_video if resumed else first_video,seconds,max(0,start),speed,'browser',overlay,crop,cue)

    def still(name,source,seconds,overlay=None,cue=''):
        return Clip(name,source,seconds,kind='still',graphics=overlay,cue=cue)

    clips=[
        ue('original','street',2.35,offset=.38,overlay=plate('hook','Sketch World / The lab',"IT'S ALIVE!",'A drawing you can walk into.','hook'),cue='arc'),
        still('paper',OUT/'paper.png',2.15,cue='paper'),
        ue('original','flight',2.9,offset=.13,overlay=plate('flight','', 'Unreal Engine','', 'corner'),cue='whoosh'),
        ue('redraw','side-track',1.68,offset=.52),
        live('activate',marks['before-interpret']-.26,1.22,speed=1.12,
             overlay=plate('activate','', 'Bring it to life','', 'corner'),cue='switch'),
        still('read-ink',OUT/'studio-ink-detail.png',1.8,
              overlay=plate('read','', 'Studio reads the route and props','', 'corner')),
        ue('house-original','house-match',2.44,offset=.40,overlay=plate('r1','WORLD 01','This is our house.','Original position.'),cue='whoosh'),
        live('house-edit',marks['pickup-house']-.05,3.22,speed=1.20,crop='crop=970:546:447:253',
             overlay=plate('edit','STUDIO', 'Move the house on the map.'),cue='switch'),
        ue('house-edit','house-match',2.50,offset=.38,overlay=plate('r2','WORLD 02','Edit saved.',f'Same house, moved {distance:.1f} m.'),cue='pass'),
        still('redrawn-paper',OUT/'new-paper.png',3.62,cue='paper'),
        live('second-upload',marks['upload-second-drawing']+.15,1.15,speed=1.04,
             overlay=plate('next','', 'Load the second sketch','', 'corner')),
        live('review',marks['review-drawing-patch']-.36,1.65,speed=1.0,crop='crop=1504:846:96:86',
             overlay=plate('patch','', 'Review the changes, then apply','', 'corner'),cue='switch',resumed=True),
        ue('redraw','house-match',2.66,offset=.27,overlay=plate('r3','WORLD 03','The house stays.', 'Your placement carried into the next drawing.'),cue='pass'),
        ue('redraw','past-stalls',3.41,offset=.14,overlay=plate('stall','', 'The green stall moves.','','corner'),cue='whoosh'),
        ue('redraw','courtyard-rise',3.69,offset=.15),
        live('pull-switch',marks['test-start']-.72,1.63,speed=1.06,
             overlay=plate('run','', 'Run the Unreal playtest again','', 'corner'),cue='arc',resumed=True),
        ue('redraw','side-track',3.01,offset=.70,overlay=plate('tester','', 'Frozen PPO tester','','corner')),
        ue('redraw','final-run',3.77,offset=.45),
        live('verified',marks['test-result']-.13,1.3,speed=1.0,
             overlay=plate('score','REAL UNREAL RETEST','10 / 10 PPO   •   10 / 10 reference','Same starts as the first version.'),cue='pass',resumed=True),
        ue('redraw','courtyard-rise',3.12,offset=.40,
           overlay=plate('close','FRANKENSTEIN CATEGORY','SKETCH WORLD','Draw a world. Change it. Play it.','end')),
    ]
    cues=[]; sections=[]; timeline=0; outputs=[]
    for i,c in enumerate(tqdm(clips,desc='Film edit',unit='shot',file=sys.stdout),1):
        file=OUT/f'cut_{i:02}.mp4'
        transcode(c,file)
        outputs.append(file)
        sections.append(dict(shot=c.name,kind=c.kind,start_s=timeline,source=str(c.source),take_start_s=round(c.start,3),
                             duration_s=round(c.seconds*60)/60))
        if c.cue: cues.append((timeline,c.cue))
        timeline+=round(c.seconds*60)/60
    tape=OUT/'timeline.txt'
    tape.write_text('\n'.join(f"file '{f.as_posix()}'" for f in outputs),encoding='utf-8')
    audio=OUT/'frankenstein-score.wav'
    score(audio,timeline,cues)
    film=HERE/'Sketch-World-Its-Alive.mp4'
    subprocess.run([FFMPEG,'-hide_banner','-loglevel','error','-y','-f','concat','-safe','0','-i',str(tape),'-i',str(audio),
                    '-map','0:v','-map','1:a','-c:v','copy','-c:a','aac','-b:a','192k','-af',
                    'loudnorm=I=-15:TP=-1.7:LRA=8','-ar','48000','-movflags','+faststart',str(film)],check=True)
    with film.open('rb') as inp:
        digest=by_hash(inp,'sha256').hexdigest()
    (HERE/'film.json').write_text(json.dumps(dict(duration_s=round(timeline,2),film_sha256=digest,world=data['world'],job=data['job'],
        house_move_m=round(distance,3),film=str(film),cuts=sections,wall_s=round(default_timer()-clock,2)),indent=2),encoding='utf-8')
    print(f'Film output {film}; {timeline:.2f}s; SHA-256 {digest}',flush=True)


if __name__=='__main__':
    make()
