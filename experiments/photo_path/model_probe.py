"""Independent Gemma path coordinate probe; never supplies expected points."""
import base64,json,sys,timeit
from pathlib import Path
import requests
import numpy as np
from PIL import Image,ImageDraw
from probe import OUT,errors

PROMPT='''Find ONLY the thin red route in this top-down sketch. Return JSON only:
{"points":[[x,y],...],"description":"brief description","uncertain":false}.
Trace the red line in its actual connected order from one endpoint to the other,
including every turn, even if it doubles back toward the left. Do not follow the
river, bridge or map border. Use 2-20 points. Each x and y is normalized 0..1000
relative to the full supplied image (origin top-left, x right, y down).
Do not produce bounding boxes or infer a straight shortcut.'''
rows=[]
try:
    for case in ['bridge','backtracking']:
        folder=OUT/case; data=base64.b64encode((folder/'rectified.png').read_bytes()).decode()
        body=dict(model='gemma4:12b',messages=[dict(role='user',content=PROMPT,images=[data])],think=False,
            stream=False,format='json',keep_alive='2m',options=dict(temperature=0,seed=42,num_ctx=8192,num_predict=1000))
        start=timeit.default_timer(); response=requests.post('http://127.0.0.1:11434/api/chat',json=body,timeout=(10,180)); response.raise_for_status()
        elapsed=timeit.default_timer()-start; raw=response.json()
        (folder/'gemma.raw.json').write_text(json.dumps(raw,ensure_ascii=False,indent=2),encoding='utf-8')
        parsed=json.loads(raw['message']['content']); points=np.asarray(parsed['points'],float)*[1,.75]
        truth=json.loads((folder/'result.json').read_text())['ground_truth']
        metrics=errors(points.tolist(),truth)
        image=Image.open(folder/'rectified.png').convert('RGB'); d=ImageDraw.Draw(image)
        d.line([tuple(p) for p in points],fill='#2422b9',width=3); image.save(folder/'gemma.overlay.png')
        row=dict(case=case,wall_s=elapsed,load_s=raw.get('load_duration',0)/1e9,points=points.tolist(),**metrics)
        rows.append(row); print(json.dumps(row),flush=True)
finally:
    requests.post('http://127.0.0.1:11434/api/generate',json=dict(model='gemma4:12b',keep_alive=0),timeout=30).raise_for_status()
    (OUT/'gemma_comparison.json').write_text(json.dumps(dict(prompt=PROMPT,results=rows,ps_after=requests.get('http://127.0.0.1:11434/api/ps').json()),indent=2),encoding='utf-8')
