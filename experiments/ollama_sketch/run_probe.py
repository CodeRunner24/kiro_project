"""Controlled local vision probe. No ground-truth coordinates are sent to Ollama."""
import argparse
import base64
import json
import math
import sys
import time
import timeit
from pathlib import Path

import requests
from PIL import Image, ImageDraw, ImageFont
from tqdm import tqdm

ROOT = Path(__file__).resolve().parent
OUT = ROOT / 'artifacts'
W, H = 1024, 768
KINDS = ['forest', 'river', 'house', 'bridge', 'road']
PROMPT = '''Analyze this top-down outdoor game-world sketch. Detect visible map entities
using only these types: forest, river, house, bridge, road. Treat a forest patch as one
entity, not individual trees. Do not invent objects. Return each object's tight 2D
axis-aligned bounding box as [xmin,ymin,xmax,ymax] in normalized coordinates 0..1000,
origin top-left, x rightward, y downward. Boxes must enclose the entire visible entity;
road boxes enclose its whole path. Return JSON only with this structure:
{"objects":[{"type":"river","bbox":[0,0,1,1]}],
 "bridge_spans_river":true,"description":"short description of what is visible"}.
bridge_spans_river means the bridge visibly reaches dry land on both sides at its
crossing. Use null if you cannot determine this. Do not infer terrain height from colors.
The coordinate example above demonstrates the format only, not the image contents.'''


def save_json(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2), encoding='utf-8')


def fixture(case, dx=0, dy=0, wide=False):
    image = Image.new('RGB', (W, H), '#faf8ef')
    d = ImageDraw.Draw(image)
    def box(b): return [b[0]+dx,b[1]+dy,b[2]+dx,b[3]+dy]
    def points(ps): return [(x+dx,y+dy) for x,y in ps]
    river = [(440,40),(550,40),(560,240),(545,380),(560,540),(550,650),(440,650),(450,540),(435,380),(450,240)]
    if wide:
        river = [(x-100 if x<500 else x+100,y) for x,y in river]
    d.polygon(points(river), fill='#73c8ea', outline='#23769c', width=4)
    forest = box([110,120,330,310])
    d.ellipse(forest, fill='#99cc8a', outline='#326d3b', width=4)
    for x,y in [(155,190),(205,160),(265,180),(180,250),(245,255)]:
        d.polygon(points([(x,y-25),(x-17,y+15),(x+17,y+15)]), fill='#317542', outline='#245732')
        d.line(points([(x,y+15),(x,y+25)]), fill='#775139', width=5)
    road = [(600,460),(780,460),(780,260)]
    d.line(points(road), fill='#a77b4b', width=28, joint='curve')
    house = box([720,130,840,250])
    d.rectangle(house, fill='#e3986f', outline='#77432e', width=4)
    d.line(points([(720,130),(840,250)]), fill='#77432e', width=4)
    d.line(points([(840,130),(720,250)]), fill='#77432e', width=4)
    bridge = box([400,430,600,490])
    d.rectangle(bridge, fill='#dfbe79', outline='#76522e', width=4)
    for x in range(410,600,16):
        d.line(points([(x,434),(x,486)]), fill='#9a7447', width=2)
    image.save(OUT / f'{case}.png')
    boxes = {'forest':forest, 'river':[min(x for x,y in river)+dx,40+dy,max(x for x,y in river)+dx,650+dy],
             'house':house,'bridge':bridge,'road':box([600,260,794,474])}
    return {'case':case,'width':W,'height':H,'objects':[{'type':k,'bbox_px':b} for k,b in boxes.items()],
            'bridge_spans_river':not wide,'translation_px':[dx,dy],
            'scope':'Synthetic controlled diagram, not a hand-drawn or photographed sketch. One entity per type.'}


def iou(a,b):
    inter=max(0,min(a[2],b[2])-max(a[0],b[0]))*max(0,min(a[3],b[3])-max(a[1],b[1]))
    union=(a[2]-a[0])*(a[3]-a[1])+(b[2]-b[0])*(b[3]-b[1])-inter
    return inter/union if union>0 else 0


def call_model(model, case):
    request={'model':model,'messages':[{'role':'user','content':PROMPT,
             'images':[base64.b64encode((OUT/f'{case}.png').read_bytes()).decode()]}],
             'format':'json','stream':True,'think':False,'keep_alive':'5m',
             'options':{'temperature':0,'seed':42,'num_ctx':8192,'num_predict':1800}}
    # Request manifest excludes image bytes; the PNG and hash provide provenance.
    import hashlib
    manifest={k:v for k,v in request.items() if k!='messages'}
    manifest.update(prompt=PROMPT,image_file=f'{case}.png',image_sha256=hashlib.sha256((OUT/f'{case}.png').read_bytes()).hexdigest())
    save_json(OUT/f'{case}.request.json',manifest)
    started=timeit.default_timer()
    print(f'\n[{case}] sending image to {model}; ETA unknown (first load included)',flush=True)
    chunks=[]; content='';final=None
    with requests.post('http://127.0.0.1:11434/api/chat',json=request,stream=True,timeout=(15,600)) as response:
        response.raise_for_status()
        with (OUT/f'{case}.stream.jsonl').open('w',encoding='utf-8') as raw, tqdm(desc=f'{case} response chunks',unit='chunk',file=sys.stdout) as bar:
            for line in response.iter_lines():
                if not line:continue
                part=json.loads(line);raw.write(json.dumps(part,ensure_ascii=False)+'\n');raw.flush()
                if part.get('error'):raise RuntimeError(part['error'])
                delta=part.get('message',{}).get('content','');content+=delta;bar.update(1)
                if delta:print(delta,end='',flush=True)
                if part.get('done'):final=part
    elapsed=timeit.default_timer()-started
    (OUT/f'{case}.content.txt').write_text(content,encoding='utf-8')
    if final is None:raise RuntimeError('Stream ended without final done message')
    parsed=json.loads(content)
    save_json(OUT/f'{case}.prediction.json',parsed)
    timing={k:final.get(k) for k in ['done_reason','total_duration','load_duration','prompt_eval_count','prompt_eval_duration','eval_count','eval_duration']}
    timing['wall_seconds']=elapsed
    if timing.get('eval_duration'):timing['tokens_per_second']=timing['eval_count']/(timing['eval_duration']/1e9)
    save_json(OUT/f'{case}.timing.json',timing)
    print(f'\n[{case}] finished in {elapsed:.2f}s; done_reason={timing["done_reason"]}',flush=True)
    return parsed,timing


def evaluate(gt,pred):
    objs=pred.get('objects',[])
    if not isinstance(objs,list):raise ValueError('objects must be an array')
    valid=[];invalid=[]
    for obj in objs:
        b=obj.get('bbox') if isinstance(obj,dict) else None
        ok=(isinstance(b,list) and len(b)==4 and all(isinstance(x,(int,float)) and not isinstance(x,bool) and math.isfinite(x) for x in b)
            and 0<=b[0]<b[2]<=1000 and 0<=b[1]<b[3]<=1000 and obj.get('type') in KINDS)
        if not ok:invalid.append(obj);continue
        valid.append({'type':obj['type'],'bbox_px':[b[0]*W/1000,b[1]*H/1000,b[2]*W/1000,b[3]*H/1000]})
    metrics=[];matched=[]
    for truth in gt['objects']:
        candidates=[(idx,p) for idx,p in enumerate(valid) if p['type']==truth['type'] and idx not in matched]
        best=max(candidates,key=lambda pair:iou(truth['bbox_px'],pair[1]['bbox_px'])) if candidates else None
        if best:
            idx,p=best;matched.append(idx);b=p['bbox_px'];a=truth['bbox_px']
            error=math.hypot((a[0]+a[2]-b[0]-b[2])/2,(a[1]+a[3]-b[1]-b[3])/2)
            metrics.append({'type':truth['type'],'detected':True,'iou':iou(a,b),'center_error_px':error,'bbox_px':b})
        else:metrics.append({'type':truth['type'],'detected':False,'iou':0,'center_error_px':None,'bbox_px':None})
    return {'case':gt['case'],'metrics':metrics,'valid_predictions':valid,'invalid_predictions':invalid,
            'extra_predictions':len(valid)-len(matched),'detected_count':len(matched),'expected_count':len(gt['objects']),
            'mean_iou_all_expected':sum(m['iou'] for m in metrics)/len(metrics),
            'bridge_relation_prediction':pred.get('bridge_spans_river'),
            'bridge_relation_expected':gt['bridge_spans_river'],
            'bridge_relation_correct':pred.get('bridge_spans_river') is gt['bridge_spans_river']}


def render(gt,result):
    image=Image.open(OUT/f'{gt["case"]}.png').convert('RGB');d=ImageDraw.Draw(image)
    font=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',17)
    for obj in gt['objects']:
        b=obj['bbox_px'];d.rectangle(b,outline='#148838',width=3)
        d.text((b[0],max(0,b[1]-20)),f'GT {obj["type"]}',fill='#12612c',font=font)
    for obj in result['valid_predictions']:
        b=obj['bbox_px'];d.rectangle(b,outline='#d52693',width=3)
        d.text((b[0],b[3]+3),f'Gemma {obj["type"]}',fill='#a51672',font=font)
    image.save(OUT/f'{gt["case"]}.overlay.png')


def main():
    parser=argparse.ArgumentParser();parser.add_argument('--prepare-only',action='store_true');parser.add_argument('--analyze-only',action='store_true');parser.add_argument('--model',default='gemma4:12b');args=parser.parse_args()
    OUT.mkdir(parents=True,exist_ok=True)
    if not args.analyze_only:
        fixtures=[fixture('baseline'),fixture('wide_river',wide=True),fixture('translated',dx=60,dy=70)]
        for gt in fixtures:save_json(OUT/f'{gt["case"]}.ground_truth.json',gt)
        (OUT/'prompt.txt').write_text(PROMPT,encoding='utf-8')
        print('Prepared 3 controlled diagrams, ground truth, and blind prompt.',flush=True)
        if args.prepare_only:return
    fixtures=[json.loads((OUT/f'{case}.ground_truth.json').read_text(encoding='utf-8')) for case in ['baseline','wide_river','translated']]
    if not args.analyze_only:
        tags=requests.get('http://127.0.0.1:11434/api/tags',timeout=15).json();save_json(OUT/'ollama_tags.json',tags)
        show=requests.post('http://127.0.0.1:11434/api/show',json={'model':args.model},timeout=15).json();save_json(OUT/'model_info.json',show)
        if 'vision' not in show.get('capabilities',[]):raise RuntimeError('Selected model does not report vision capability')
        for gt in tqdm(fixtures,desc='Cases',unit='case',file=sys.stdout):
            call_model(args.model,gt['case'])
    results=[]
    for gt in fixtures:
        pred=json.loads((OUT/f'{gt["case"]}.prediction.json').read_text(encoding='utf-8'))
        result=evaluate(gt,pred);results.append(result);render(gt,result)
        print(f'{gt["case"]}: detected={result["detected_count"]}/5, mean IoU={result["mean_iou_all_expected"]:.3f}, bridge prediction={result["bridge_relation_prediction"]}, expected={result["bridge_relation_expected"]}, correct={result["bridge_relation_correct"]}')
        for m in result['metrics']:print(f'  {m["type"]:8s} IoU={m["iou"]:.3f} center_error_px={m["center_error_px"]}')
    # Same entity types across revisions; this is a fixture identity assignment, not solved image identity matching.
    for gt,result in zip(fixtures,results):
        entities=[]
        for obj in result['valid_predictions']:
            b=obj['bbox_px'];entities.append({'id':obj['type']+'_1','type':obj['type'],'bbox_px':b,
                'bbox_world_xy_m':[round(v*.1,3) for v in b], 'height_m':None,
                'geometry_status':'bounding_box_only_requires_geometry_and_user_validation'})
        save_json(OUT/f'{gt["case"]}.scene_draft.json',{'schema_version':0,'units':'meters','meters_per_pixel':.1,
            'origin':'top_left','x_axis':'right','y_axis':'down','z_axis':'up',
            'scale_source':'chosen test scale, not inferred from image','entities':entities,
            'identity_source':'single-instance fixture type, not a general identity-matching algorithm',
            'ready_for_unreal':False})
    save_json(OUT/'results.json',results)
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    fig,ax=plt.subplots(figsize=(11,5))
    for j,result in enumerate(results):
        vals=[next(m['iou'] for m in result['metrics'] if m['type']==k) for k in KINDS]
        ax.bar([i+(j-1)*.25 for i in range(len(KINDS))],vals,.25,label=result['case'])
    ax.set_xticks(range(len(KINDS)),KINDS);ax.set_ylim(0,1);ax.set_ylabel('Bounding-box IoU');ax.set_title('Gemma local vision probe: 3 synthetic diagrams (not a benchmark)');ax.legend();fig.tight_layout();fig.savefig(OUT/'coordinate_accuracy.png',dpi=160);plt.close(fig)
    a={m['type']:m for m in results[0]['metrics']};b={m['type']:m for m in results[2]['metrics']}
    translation=[]
    for k in KINDS:
        if a[k]['bbox_px'] and b[k]['bbox_px']:
            ba,bb=a[k]['bbox_px'],b[k]['bbox_px'];delta=[(bb[0]+bb[2]-ba[0]-ba[2])/2,(bb[1]+bb[3]-ba[1]-ba[3])/2]
            translation.append({'type':k,'predicted_delta_px':delta,'expected_delta_px':[60,70],'error_px':math.hypot(delta[0]-60,delta[1]-70)})
    save_json(OUT/'translation_consistency.json',translation)
    rows=['# Gemma yerel görsel deneyi','',f'Model: `{args.model}`. Üç sentetik diyagram; gerçek el çizimi başarısı ölçülmedi.','',
          '| Girdi | Bulunan tür | Ortalama kutu IoU | Köprü ilişkisi | Süre (sn) |','|---|---:|---:|---|---:|']
    for result in results:
        timing=json.loads((OUT/f'{result["case"]}.timing.json').read_text(encoding='utf-8'))
        rows.append(f'| {result["case"]} | {result["detected_count"]}/5 | {result["mean_iou_all_expected"]:.3f} | {result["bridge_relation_prediction"]} (beklenen {result["bridge_relation_expected"]}) | {timing["wall_seconds"]:.2f} |')
    rows+=['','## Nesne bazında kutu örtüşmesi','', '| Nesne | İlk harita | Geniş nehir | Kaydırılmış |','|---|---:|---:|---:|']
    for k in KINDS:
        vals=[next(m['iou'] for m in r['metrics'] if m['type']==k) for r in results]
        rows.append('| '+k+' | '+' | '.join(f'{v:.3f}' for v in vals)+' |')
    rows+=['','## Kaymayı takip etme','',
           'Gerçek kayma x=60, y=70 piksel. Model merkezlerinin tahmin ettiği kayma:', '',
           '| Nesne | Tahmin dx | Tahmin dy | Kayma hatası (px) |','|---|---:|---:|---:|']
    for item in translation:
        rows.append(f'| {item["type"]} | {item["predicted_delta_px"][0]:.2f} | {item["predicted_delta_px"][1]:.2f} | {item["error_px"]:.2f} |')
    rows+=['','## Bu deneyde gözlenenler','',
           '- Üç yanıt da JSON olarak ayrıştırıldı ve bitiş nedeni stop olarak kaydedildi. Sınıfı bulmak, kutusunu doğru yerleştirmek değildir.',
           '- İlk haritada 5/5 tür listelendi. Geniş nehirde road eksik; köprü kutusu yol tarafına uzatılmış.',
           '- Kaydırılmış köprünün tahmin kutusu gerçek kutuyla örtüşmüyor (IoU=0).',
           '- Geniş nehirde köprü iki kıyıya ulaşmadığı halde model true dedi. Bu geometrik ilişki hatasıdır; fiziksel/RL test sonucu değildir.',
           '- İlk çağrının yaklaşık 20.36 saniyesi model yükleme; sonraki çağrılar yüklü modelle yapıldı. Bu süreler genel performans ölçümü değildir.',
           '- Önerilen devam: model etiket ve niyet için aday olsun; geometri CV/dijital şekillerden çıkarılsın ve kullanıcıya gösterilsin. Fiziksel geçiş motor ve RL ile sınansın.',
           '- Bu üç sentetik örnekten ince ayar veya sıfırdan eğitim gerekliliği sonucu çıkarılamaz. Önce gerçek çizimlerde ayrı değerlendirme yapılmalı.']
    rows+=['','IoU: tahmin kutusu ile gerçek kutunun kesişiminin birleşimine oranı. Eksik nesne 0 sayılır.','',
           'Yeşil kutu gerçek sınır, pembe kutu model tahmini. Model yalnızca PNG ve prompt aldı; gerçek koordinatlar verilmedi.',
           'Tek sabit seed/sıcaklık, her girdide tek deneme. Aynı temel haritanın üç varyantı; bağımsız üç sahne değildir.',
           'Kutular poligon/spline veya geçerli Unreal sahnesi değildir. Seçilen 0.1 m/piksel ölçeği görüntüden çıkarılmadı.',
           'RL, Unreal üretimi, kararlı kimlik eşleştirme ve elle düzenleme koruma bu deneyde çalıştırılmadı.',
           'Yükleme süresi ilk çağrının toplamına dahildir. JSON formatı zorlandı; belirli sınıf adları promptta verildi.',
           'Ham yanıtlar, süreler, model bilgisi, prompt, gerçek kutular ve dönüştürülmüş taslaklar artifacts klasöründedir.']
    (ROOT/'RESULTS.md').write_text('\n'.join(rows)+'\n',encoding='utf-8')


if __name__=='__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    main()
