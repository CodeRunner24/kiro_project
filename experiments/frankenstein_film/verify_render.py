"""Check the full rendered film and make a review frame for every cut."""
from io import BytesIO
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys

from PIL import Image, ImageDraw, ImageFont
from tqdm import tqdm

HERE = Path(__file__).resolve().parents[2] / 'runtime/award-evidence/frankenstein-film'  # recorded takes and edits
FFMPEG = shutil.which('ffmpeg')
FFPROBE = shutil.which('ffprobe')
read = lambda p: json.loads(p.read_text(encoding='utf-8'))
meta = read(HERE/'film.json')
file = Path(meta['film'])
probe = json.loads(subprocess.check_output([FFPROBE,'-v','error','-show_format','-show_streams','-of','json',str(file)]))
video, audio = [next(s for s in probe['streams'] if s['codec_type']==kind) for kind in ('video','audio')]
expected_frames = sum(round(c['duration_s']*60) for c in meta['cuts'])
assert (video['width'],video['height'],video['r_frame_rate'],int(video['nb_frames']))==(1920,1080,'60/1',expected_frames)
assert audio['channels']==2 and audio['sample_rate']=='48000'
assert abs(float(video['duration']) - float(audio['duration'])) < .08
subprocess.run([FFMPEG,'-v','error','-xerror','-i',str(file),'-f','null','-'],check=True)
mix = subprocess.run([FFMPEG,'-hide_banner','-i',str(file),'-vn','-af','ebur128=peak=true','-f','null','-'],capture_output=True,text=True,check=True)
summary = mix.stderr.split('Summary:')[-1]
loudness = float(re.search(r'I:\s*(-?[\d.]+) LUFS',summary)[1])
true_peak = float(re.search(r'Peak:\s*(-?[\d.]+) dBFS',summary)[1])
assert -18 < loudness < -12 and true_peak < -.8, summary
sheet=Image.new('RGB',(1728,1340),'#11251c')
draw=ImageDraw.Draw(sheet)
font=ImageFont.truetype('C:/Windows/Fonts/segoeuib.ttf',16)
for i,cut in enumerate(tqdm(meta['cuts'],desc='Review frames',unit='cut',file=sys.stdout)):
    sec = cut['start_s'] + cut['duration_s'] * .55
    data=subprocess.check_output([FFMPEG,'-v','error','-ss',f'{sec:.4f}','-i',str(file),'-frames:v','1','-vf','scale=410:-1',
                            '-f','image2pipe','-vcodec','mjpeg','-'])
    frame=Image.open(BytesIO(data)).convert('RGB')
    x,y=12+(i%4)*432,8+(i//4)*266
    draw.text((x,y),f'{sec:05.2f}s    {cut["shot"]}',fill='#d7ffa2',font=font)
    sheet.paste(frame,(x,y+25))
sheet.save(HERE/'Film-Review.png')
record=dict(frames=expected_frames,seconds=float(video['duration']),loudness_lufs=loudness,true_peak_dbtp=true_peak,
            width=video['width'],height=video['height'],bytes=file.stat().st_size,shots=len(meta['cuts']),fully_decoded=True)
(HERE/'film-verification.json').write_text(json.dumps(record,indent=2),encoding='utf-8')
print(json.dumps(record),flush=True)
