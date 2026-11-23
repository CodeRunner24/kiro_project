"""Two built-in-imagegen inputs -> local Gemma. No Unreal or RL launched."""
import importlib.util
import argparse
import json
import sys
import timeit
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont
import requests
from tqdm import tqdm
from bridge_check import check_bridge

ROOT=Path(__file__).resolve().parent
OUT=ROOT/'artifacts'
spec=importlib.util.spec_from_file_location('revision_probe',ROOT.parent/'sketch_revision/pipeline.py')
probe=importlib.util.module_from_spec(spec);spec.loader.exec_module(probe)
probe.OUT=OUT
probe.PROMPT+='\nAlso return map_bbox: [xmin,ymin,xmax,ymax] normalized 0..1000 for the rectangular map border alone, excluding the title and paper margins. Do not silently repair a broken bridge.'


def color_diagnostic(path):
    """Exploratory hue masks; results require inspection, not production geometry."""
    image=Image.open(path).convert('RGB');hsv=np.asarray(image.convert('HSV'))
    h,s,v=[hsv[:,:,i] for i in range(3)]
    blue=(h>=125)&(h<=175)&(s>45)&(v>60)
    green=(h>=40)&(h<=105)&(s>45)&(v>60)
    ys,xs=np.where(blue|green)
    if not len(xs):return {'status':'failed: no colored map region'}
    frame=[int(xs.min()),int(ys.min()),int(xs.max()+1),int(ys.max()+1)]
    middle=np.zeros_like(blue)
    middle[int(frame[1]+.35*(frame[3]-frame[1])):int(frame[1]+.70*(frame[3]-frame[1])),frame[0]:frame[2]]=True
    tan=(h>=16)&(h<=39)&(s>45)&(v>60)&middle
    yy,xx=np.where(tan)
    if not len(xx):return {'status':'failed: no central brown candidate','map_frame_px':frame}
    bridge=[int(xx.min()),int(yy.min()),int(xx.max()+1),int(yy.max()+1)]
    if bridge[2]-bridge[0]>.8*(frame[2]-frame[0]):
        return {'status':'rejected_implausible_candidate','map_frame_px':frame,
                'rejected_bridge_bbox_px':bridge,
                'reason':'Brown mask includes almost full map width; no trusted bridge geometry produced.'}
    widths=[]
    for y in [max(frame[1],bridge[1]-10),min(frame[3]-1,bridge[3]+10)]:
        columns=np.where(blue[y,frame[0]:frame[2]])[0]
        if len(columns):widths.append(int(columns.max()-columns.min()+1))
    river_px=float(np.median(widths)) if widths else None
    bridge_px=bridge[2]-bridge[0]
    return {'status':'exploratory_requires_review','map_frame_px':frame,'bridge_candidate_bbox_px':bridge,
            'adjacent_river_width_px':river_px,'bridge_candidate_span_px':bridge_px,
            'estimated_river_width_m':river_px/(frame[2]-frame[0])*50 if river_px else None,
            'estimated_bridge_span_m':bridge_px/(frame[2]-frame[0])*50,
            'bridge_candidate_reaches_banks':bridge_px>=river_px if river_px else None,
            'scope':'Hue thresholds and central-region prior; width sampled beside occluded crossing. Approximate diagnostic only.'}


def main():
    start=timeit.default_timer();results=[]
    parser=argparse.ArgumentParser();parser.add_argument('--reuse-predictions',action='store_true');args=parser.parse_args()
    prior=json.loads((OUT/'results.json').read_text(encoding='utf-8')) if args.reuse_predictions else None
    if not args.reuse_predictions:
        show=requests.post('http://127.0.0.1:11434/api/show',json={'model':'gemma4:12b'},timeout=15).json()
        probe.dump(OUT/'model_info.json',show)
        if 'vision' not in show.get('capabilities',[]):raise RuntimeError('Model lacks vision capability')
    try:
        for case in tqdm(['sketch_a','sketch_b'],desc='Imagegen tests',file=sys.stdout):
            if not args.reuse_predictions:probe.infer('gemma4:12b',case)
            prediction=json.loads((OUT/f'{case}.prediction.json').read_text(encoding='utf-8'))
            t=json.loads((OUT/f'{case}.timing.json').read_text(encoding='utf-8'))
            stage=timeit.default_timer()
            try:
                frame,boxes=probe.extract_geometry(OUT/f'{case}.png')
                old={'status':'returned_candidates','frame':frame,'boxes':boxes,'requires_review':True}
            except ValueError as e:old={'status':'rejected','reason':str(e)}
            diagnostic=color_diagnostic(OUT/f'{case}.png')
            diagnostics_seconds=timeit.default_timer()-stage
            im=Image.open(OUT/f'{case}.png').convert('RGB');w,h=im.size;d=ImageDraw.Draw(im)
            font=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',20)
            for obj in prediction.get('objects',[]):
                box=obj.get('bbox')
                if not isinstance(box,list) or len(box)!=4:continue
                b=[box[0]*w/1000,box[1]*h/1000,box[2]*w/1000,box[3]*h/1000]
                if b[2]<b[0] or b[3]<b[1]:continue
                d.rectangle(b,outline='#d52b98',width=3);d.text((b[0],max(0,b[1]-24)),obj.get('type','?'),fill='#a61075',font=font)
            for key in ['map_frame_px','bridge_candidate_bbox_px']:
                if key in diagnostic:d.rectangle(diagnostic[key],outline='#05834b',width=3)
            im.save(OUT/f'{case}.overlay.png')
            size=prediction.get('world_size_m');valid_size=isinstance(size,list) and len(size)==2 and size==[50,30]
            load=t.get('load_duration',0)/1e9
            result={'case':case,'expected_dimensions_m':[50,30],'model_dimensions_m':size,'dimensions_correct':valid_size,
                    'expected_visible_types':['terrain','river','house','bridge'],
                    'model_types':[o.get('type') for o in prediction.get('objects',[])],
                    'model_bridge_spans_river':prediction.get('bridge_spans_river'),
                    'visually_reviewed_expected_bridge_spans_river':case=='sketch_a',
                    'model_bridge_relation_correct':prediction.get('bridge_spans_river') is (case=='sketch_a'),
                    'model_map_bbox':prediction.get('map_bbox'),
                    'request_wall_seconds':t['wall_seconds'],'reported_model_load_seconds':load,
                    'wall_excluding_reported_load_seconds':t['wall_seconds']-load,
                    'diagnostics_seconds':diagnostics_seconds,'legacy_palette':old,'color_diagnostic':diagnostic}
            check=check_bridge(prediction)
            result.update(true_bridge_spans_river=check['true_bridge_spans_river'],bridge_contact_check=check)
            probe.dump(OUT/f'{case}.checked.json',{**prediction,'true_bridge_spans_river':check['true_bridge_spans_river'],'bridge_contact_check':check})
            results.append(result);probe.dump(OUT/f'{case}.evaluation.json',result)
            print('\nEVALUATION:',json.dumps(result,ensure_ascii=False),flush=True)
    finally:
        if not args.reuse_predictions:
            response=requests.post('http://127.0.0.1:11434/api/generate',json={'model':'gemma4:12b','keep_alive':0},timeout=60)
            print('Model unload HTTP:',response.status_code)
    generation=json.loads((OUT/'generation.json').read_text(encoding='utf-8'))
    probe.dump(OUT/'results.json',{'scope':'Two related AI-generated sketches; one inference each; no human-data benchmark.',
        'generation_seconds':generation['generation_sum_seconds'],
        'analysis_wall_seconds':prior['analysis_wall_seconds'] if prior else timeit.default_timer()-start,
        'last_reanalysis_wall_seconds':timeit.default_timer()-start if prior else None,
        'cases':results,'remaining_loaded_models':requests.get('http://127.0.0.1:11434/api/ps',timeout=10).json().get('models',[])})


if __name__=='__main__':
    sys.stdout.reconfigure(encoding='utf-8');main()
