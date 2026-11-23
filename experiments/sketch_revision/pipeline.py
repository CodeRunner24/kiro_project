"""Controlled scale + two-drawing revision experiment. Synthetic diagrams, local inference.

Geometry is extracted from a declared color palette, not from model bounding boxes.
The model receives neither expected coordinates nor expected dimensions in its prompt.
"""
import argparse
import base64
import hashlib
import json
import math
import sys
import timeit
from pathlib import Path

import numpy as np
import requests
from PIL import Image, ImageDraw, ImageFont
from tqdm import tqdm

ROOT = Path(__file__).resolve().parent
OUT = ROOT / 'artifacts'
PROJECT = ROOT.parents[1] / 'unreal' / 'SketchWorld'
PALETTE = {'terrain': '#a8cb83', 'river': '#70bce3', 'house': '#cf815c', 'bridge': '#d9b66c'}
PROMPT = '''Read this outdoor game layout drawing, including handwritten-looking notes.
Return JSON only: {"world_size_m":[width,height],"dimension_text":"verbatim dimension note",
"description":"short scene description","objects":[{"type":"river","drawing_color":"blue",
"material_type":"water","description":"short object description","bbox":[0,0,1,1]}],
"bridge_spans_river":true}.
For world_size_m, transcribe explicitly written world width and height in METERS;
use null if missing or unreadable. Never guess world dimensions from the object shapes.
Object types allowed: terrain, river, house, bridge. Describe each visible entity once.
Bounding boxes use normalized full-image coordinates 0..1000, origin top-left.
The bbox above is a format example only. The green background is terrain.
Material types allowed: grass, water, brick, wood, mud, stone, unknown. Distinguish
observed color from inferred material; do not return file paths. Bridge spans river
means its deck reaches dry land at both ends; use null if uncertain.'''


def dump(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')


def draw(case, wide):
    im = Image.new('RGB', (1160, 820), '#fffdf5')
    d = ImageDraw.Draw(im)
    note_font = ImageFont.truetype('C:/Windows/Fonts/segoepr.ttf', 34)
    small = ImageFont.truetype('C:/Windows/Fonts/arial.ttf', 19)
    d.text((90, 26), 'WORLD: 50 m x 30 m', font=note_font, fill='#243a48')
    # Fixed map frame; only the PNG is passed to geometry extraction and model inference.
    frame = (80, 120, 1080, 720)
    d.rectangle((80,120,1079,719), fill=PALETTE['terrain'])
    left,right = (440,720) if wide else (520,640)
    d.rectangle((left,120,right-1,719), fill=PALETTE['river'])
    d.rectangle((840,210,919,269), fill=PALETTE['house'])
    d.line((840,210,919,269), fill='#874c31', width=3)
    d.line((919,210,840,269), fill='#874c31', width=3)
    d.rectangle((490,400,669,439), fill=PALETTE['bridge'])
    for x in range(500,670,16):
        d.line((x,403,x,436), fill='#8a693a', width=2)
    d.rectangle((78,118,1081,721), outline='#273f43', width=2)
    d.text((80,760), 'Top-down layout / dimension note is world width x height',font=small,fill='#465659')
    im.save(OUT/f'{case}.png')
    truth = {'world_size_m':[50,30], 'map_frame_px':list(frame),
             'river_width_m':14 if wide else 6, 'bridge_length_m':9,
             'bridge_spans_river':not wide,
             'scope':'Code-drawn synthetic sketch with handwriting font; not a human paper photograph.'}
    dump(OUT/f'{case}.ground_truth.json',truth)


def infer(model, case):
    png = (OUT/f'{case}.png').read_bytes()
    body = {'model':model,'messages':[{'role':'user','content':PROMPT,'images':[base64.b64encode(png).decode()]}],
            'format':'json','think':False,'stream':True,'keep_alive':'5m',
            'options':{'temperature':0,'seed':42,'num_ctx':8192,'num_predict':1800}}
    dump(OUT/f'{case}.request.json',{'model':model,'prompt':PROMPT,'image_sha256':hashlib.sha256(png).hexdigest(),
                                  'options':body['options'],'format':'json','think':False})
    text='';final=None;start=timeit.default_timer()
    print(f'\n{case}: calling local {model}; load/first-token ETA unknown',flush=True)
    with requests.post('http://127.0.0.1:11434/api/chat',json=body,stream=True,timeout=(15,600)) as r:
        r.raise_for_status()
        with (OUT/f'{case}.stream.jsonl').open('w',encoding='utf-8') as raw:
            for line in r.iter_lines():
                if not line:continue
                part=json.loads(line);raw.write(json.dumps(part,ensure_ascii=False)+'\n');raw.flush()
                if part.get('error'):raise RuntimeError(part['error'])
                delta=part.get('message',{}).get('content','');text+=delta
                if delta:print(delta,end='',flush=True)
                if part.get('done'):final=part
    if not final:raise RuntimeError('Incomplete model stream')
    elapsed=timeit.default_timer()-start
    (OUT/f'{case}.content.txt').write_text(text,encoding='utf-8')
    parsed=json.loads(text);dump(OUT/f'{case}.prediction.json',parsed)
    dump(OUT/f'{case}.timing.json',{'wall_seconds':elapsed,**{k:final.get(k) for k in ['done_reason','load_duration','eval_count','eval_duration']}})
    print(f'\n{case}: completed in {elapsed:.2f}s',flush=True)


def rgb(hex_color):
    return tuple(int(hex_color[i:i+2],16) for i in (1,3,5))


def extract_geometry(image):
    """Tight boxes of supported palette pixels; no ground-truth file or generation coordinates read."""
    pixels=np.asarray(Image.open(image).convert('RGB'))
    masks={k:np.all(pixels==rgb(color),axis=-1) for k,color in PALETTE.items()}
    union=np.logical_or.reduce(list(masks.values()))
    yy,xx=np.where(union)
    if len(xx)==0:raise ValueError('No supported map palette pixels')
    frame=[int(xx.min()),int(yy.min()),int(xx.max()+1),int(yy.max()+1)]
    boxes={}
    for k,mask in masks.items():
        ys,xs=np.where(mask)
        if not len(xs):raise ValueError(f'Missing supported color: {k}')
        boxes[k]=[int(xs.min()),int(ys.min()),int(xs.max()+1),int(ys.max()+1)]
    boxes['terrain']=frame
    return frame,boxes


def resolve_size(predicted, source='auto', typed=None):
    def valid(v):
        return isinstance(v,list) and len(v)==2 and all(isinstance(x,(int,float)) and not isinstance(x,bool) and math.isfinite(x) and 10<=x<=1000 for x in v)
    if typed is not None and not valid(typed):raise ValueError('Typed dimensions must both be 10..1000 meters')
    paper=predicted if valid(predicted) else None
    if source=='user':
        if typed is None:raise ValueError('user scale source requires width and height')
        return list(typed),'user_input'
    if source=='paper':
        if paper is None:raise ValueError('Paper dimensions unreadable; enter dimensions explicitly')
        return list(paper),'image_dimension_note'
    if paper and typed and not all(math.isclose(a,b,abs_tol=.01) for a,b in zip(paper,typed)):
        raise ValueError('Dimension conflict: explicitly choose --scale-source user or paper')
    if typed:return list(typed),'user_input'
    if paper:return list(paper),'image_dimension_note'
    raise ValueError('World dimensions missing; no implicit default scale')


def to_scene(case, size, source, prediction, frame, boxes, revision, original_prompt):
    fw,fh=frame[2]-frame[0],frame[3]-frame[1]
    def mapped(b):
        return [(b[0]-frame[0])/fw*size[0],(b[1]-frame[1])/fh*size[1],
                (b[2]-frame[0])/fw*size[0],(b[3]-frame[1])/fh*size[1]]
    materials={'terrain':'grass','river':'water','house':'brick','bridge':'wood'}
    descriptions={o.get('type'):o.get('description','') for o in prediction.get('objects',[]) if isinstance(o,dict)}
    entities=[]
    for kind,b in boxes.items():
        x1,y1,x2,y2=mapped(b)
        z={'terrain':1.0,'river':.2,'house':3.0,'bridge':.4}[kind]
        entities.append({'id':kind+'_1','type':kind,'center_m':[(x1+x2)/2,(y1+y2)/2,0],
                         'size_m':[x2-x1,y2-y1,z],'material_type':materials[kind],
                         'drawing_color':PALETTE[kind],'description':descriptions.get(kind,''),
                         'geometry_source':'declared_palette_pixel_segmentation',
                         'material_source':'application_palette_catalog'})
    return {'schema_version':1,'scene_revision':revision,'base_revision':revision-1,'units':'meters',
            'world_size_m':size,'scale_source':source,'original_prompt':original_prompt,
            'description':prediction.get('description',''),'source_image':f'{case}.png',
            'image_mapping':{'map_frame_px':frame,'meters_per_pixel':[size[0]/fw,size[1]/fh],
                             'fit_policy':'explicit axis-wise dimension mapping; arbitrary aspect ratio requires user choice'},
            'entities':entities}


def diff_scenes(a,b):
    old={e['id']:e for e in a['entities']};new={e['id']:e for e in b['entities']}
    fields=['type','center_m','size_m','material_type']
    changed=[k for k in old.keys()&new.keys() if any(old[k][f]!=new[k][f] for f in fields)]
    added=sorted(new.keys()-old.keys());removed=sorted(old.keys()-new.keys())
    invalidated=sorted(set(changed+(['terrain_1'] if 'river_1' in changed else [])))
    return {'added':added,'removed':removed,'changed_source_entities':sorted(changed),
            'dependent_geometry_updates':invalidated,
            'preserved_entities':sorted(old.keys()&new.keys()-set(invalidated)),
            'tests_to_rerun':['bridge_1 crossing'] if 'river_1' in changed or 'bridge_1' in changed else [],
            'identity_method':'one supported instance per entity type in this controlled fixture; not general ID matching'}


def render(scene, path, diff=None):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    from matplotlib.patches import Rectangle
    fig,ax=plt.subplots(figsize=(10,7))
    for e in scene['entities']:
        x,y,z=e['center_m'];w,h,d=e['size_m']
        ax.add_patch(Rectangle((x-w/2,y-h/2),w,h,facecolor=PALETTE[e['type']],edgecolor='#263d48',linewidth=1.3))
        if e['type']!='terrain':
            offset=-5 if e['type']=='river' else 0
            ax.text(x,y+offset,f"{e['id']}\n{w:g} x {h:g} m",ha='center',va='center',fontsize=9)
    w,h=scene['world_size_m'];ax.set(xlim=(-1,w+1),ylim=(h+1,-1),xlabel='World X (meters)',ylabel='World Y (meters)',
                                   title=f"Drawing r{scene['scene_revision']} -> {w:g} x {h:g} m ({scene['scale_source']})")
    ax.set_aspect('equal');ax.grid(alpha=.15);fig.tight_layout();fig.savefig(path,dpi=150);plt.close(fig)


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--model',default='gemma4:12b')
    parser.add_argument('--prepare-only',action='store_true');parser.add_argument('--reuse-predictions',action='store_true')
    parser.add_argument('--scale-source',choices=['auto','paper','user'],default='auto')
    parser.add_argument('--width-m',type=float);parser.add_argument('--height-m',type=float)
    parser.add_argument('--original-prompt',default='')
    args=parser.parse_args();OUT.mkdir(parents=True,exist_ok=True)
    if not args.reuse_predictions:
        draw('drawing_a',False);draw('drawing_b',True)
    if args.prepare_only:return
    if not args.reuse_predictions:
        show=requests.post('http://127.0.0.1:11434/api/show',json={'model':args.model},timeout=15).json()
        dump(OUT/'model_info.json',show)
        if 'vision' not in show.get('capabilities',[]):raise ValueError('Model lacks vision capability')
        for case in tqdm(['drawing_a','drawing_b'],desc='Two drawings',file=sys.stdout):infer(args.model,case)
    if (args.width_m is None)!=(args.height_m is None):raise ValueError('Enter both width and height')
    typed=[args.width_m,args.height_m] if args.width_m is not None else None
    scenes=[];details=[]
    for revision,case in enumerate(['drawing_a','drawing_b'],1):
        pred=json.loads((OUT/f'{case}.prediction.json').read_text(encoding='utf-8'))
        size,source=resolve_size(pred.get('world_size_m'),args.scale_source,typed)
        frame,boxes=extract_geometry(OUT/f'{case}.png')
        scene=to_scene(case,size,source,pred,frame,boxes,revision,args.original_prompt)
        scenes.append(scene)
        details.append({'case':case,'model_world_size_m':pred.get('world_size_m'),'dimension_text':pred.get('dimension_text'),
                        'selected_world_size_m':size,'scale_source':source,'map_frame_px':frame,'extracted_boxes_px':boxes,
                        'model_objects':pred.get('objects'),'model_bridge_spans_river':pred.get('bridge_spans_river')})
    if scenes[0]['world_size_m']!=scenes[1]['world_size_m']:raise ValueError('Different page scale notes: confirm scale before revision matching')
    output=OUT/('user_scale' if args.scale_source=='user' else 'paper_scale');output.mkdir(exist_ok=True)
    for case,scene in zip(['drawing_a','drawing_b'],scenes):
        dump(output/f'{case}.json',scene);render(scene,output/f'{case}.world.png')
    delta=diff_scenes(*scenes);dump(output/'revision_diff.json',delta);dump(output/'scale_details.json',details)
    # A scene graph check is separate from model opinion and real engine collision/movement.
    relation=[]
    for scene in scenes:
        river=next(e for e in scene['entities'] if e['type']=='river');bridge=next(e for e in scene['entities'] if e['type']=='bridge')
        r1=river['center_m'][0]-river['size_m'][0]/2;r2=river['center_m'][0]+river['size_m'][0]/2
        b1=bridge['center_m'][0]-bridge['size_m'][0]/2;b2=bridge['center_m'][0]+bridge['size_m'][0]/2
        relation.append({'revision':scene['scene_revision'],'bridge_spans_river':b1<=r1 and b2>=r2,
                         'bank_gap_each_side_m':max(0,(river['size_m'][0]-bridge['size_m'][0])/2)})
    dump(output/'geometry_relations.json',relation)
    print('\nScale and image-derived revision:',json.dumps(details,ensure_ascii=False,indent=2))
    print('Diff:',json.dumps(delta,ensure_ascii=False))
    print('Computed bridge relation:',relation)
    names=['drawing_user_a','drawing_user_b'] if args.scale_source=='user' else ['drawing_a','drawing_b']
    for name,scene in zip(names,scenes):
        dump(PROJECT/'Content/Scenes'/f'{name}.json',scene)
    print('Saved image-derived JSON fixtures into Unreal Content/Scenes:',names)


if __name__=='__main__':
    sys.stdout.reconfigure(encoding='utf-8');main()
