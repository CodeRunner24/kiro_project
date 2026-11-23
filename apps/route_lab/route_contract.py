"""User stroke contract. No engine or ML imports are needed for preview."""
from __future__ import annotations
import hashlib
import json
import math
import re
from pathlib import Path

ROOT=Path(__file__).resolve().parents[2]
WORLD=[100.,75.]
IMAGE=[1000,750]
SCENES={
    "off":dict(label="Engel rota dışında",obstacle=dict(x=33.3,y=44.,width=2.,depth=1.)),
    "small":dict(label="Rota üzerinde küçük engel",obstacle=dict(x=33.3,y=35.6,width=2.,depth=1.2)),
    "wide":dict(label="Rota üzerinde geniş engel",obstacle=dict(x=33.3,y=35.6,width=4.4,depth=1.)),
    "shifted":dict(label="Konumu değiştirilmiş engel",obstacle=dict(x=36.4,y=36.85,width=2.8,depth=1.)),
}


class RouteError(ValueError): pass


def points_hash(points):
    data=[[round(float(x),4),round(float(y),4)] for x,y in points]
    return hashlib.sha256(json.dumps(data,separators=(',',':')).encode()).hexdigest()


def number(value):
    if isinstance(value,bool) or not isinstance(value,(int,float)) or not math.isfinite(value):
        raise RouteError("Koordinatlar sonlu sayılar olmalı.")
    return float(value)


def distance_segment(p,a,b):
    dx,dy=b[0]-a[0],b[1]-a[1]
    t=max(0.,min(1.,((p[0]-a[0])*dx+(p[1]-a[1])*dy)/(dx*dx+dy*dy))) if dx or dy else 0.
    return math.hypot(p[0]-a[0]-t*dx,p[1]-a[1]-t*dy)


def simplify(points,tolerance=.20):
    # Iterative RDP preserves stroke order, including loops and backtracking.
    keep={0,len(points)-1}; stack=[(0,len(points)-1)]
    while stack:
        first,last=stack.pop()
        if last-first<2: continue
        index=max(range(first+1,last),key=lambda i:distance_segment(points[i],points[first],points[last]))
        if distance_segment(points[index],points[first],points[last])>tolerance:
            keep.add(index); stack.extend([(first,index),(index,last)])
    return [points[i] for i in sorted(keep)]


def checkpoints(points):
    result=[points[0]]
    for a,b in zip(points,points[1:]):
        n=max(1,math.ceil(math.dist(a,b)/4.))
        result.extend([[a[0]+(b[0]-a[0])*i/n,a[1]+(b[1]-a[1])*i/n] for i in range(1,n+1)])
    return result


def rectangle_distance(p,center,size):
    return math.hypot(max(abs(p[0]-center[0])-size[0]/2,0),max(abs(p[1]-center[1])-size[1]/2,0))


def geometry(scene):
    base=json.loads((ROOT/'unreal/SketchWorld/Content/Scenes/rl_sensor.json').read_text(encoding='utf-8'))
    spec=SCENES[scene]['obstacle']
    for e in base['entities']:
        if e['id']=='obstacle_1':
            e['center_m']=[spec['x'],spec['y'],0.]
            e['size_m']=[spec['depth'],spec['width'],2.]
    return base['entities']


def surface_problem(p,entities):
    if not (1.<=p[0]<=99. and 1.<=p[1]<=74.): return "Dünya kenarından en az 1 metre uzakta olmalı."
    river=next(e for e in entities if e['type']=='river')
    bridge=next(e for e in entities if e['type']=='bridge')
    left=river['center_m'][0]-river['size_m'][0]/2
    right=river['center_m'][0]+river['size_m'][0]/2
    on_bridge=all(abs(p[i]-bridge['center_m'][i])<=bridge['size_m'][i]/2-.4 for i in (0,1))
    if left-.4<p[0]<right+.4 and not on_bridge: return "Suyun üzerinde; bu karakter yürüyerek başlamalı."
    for e in entities:
        if e['type']=='house' and rectangle_distance(p,e['center_m'],e['size_m'])<.4:
            return "Ev veya engelin içinde ya da çok yakınında."
    return None


def preview(payload):
    if not isinstance(payload,dict): raise RouteError("Rota verisi bir JSON nesnesi olmalı.")
    if payload.get('image_size_px')!=IMAGE or payload.get('world_size_m')!=WORLD:
        raise RouteError("Bu sahne 100 × 75 metre; çizim alanı 1000 × 750 olmalı.")
    scene=payload.get('scene','off'); controller=payload.get('controller','ppo')
    if not isinstance(scene,str) or not isinstance(controller,str) or scene not in SCENES or controller not in ('ppo','reactive','both'): raise RouteError("Geçersiz sahne veya test oyuncusu.")
    prompt=payload.get('original_prompt','')
    if not isinstance(prompt,str) or len(prompt)>4000: raise RouteError("Rota notu en fazla 4000 karakter olmalı.")
    raw=payload.get('points_px')
    if not isinstance(raw,list) or not 2<=len(raw)<=2000: raise RouteError("Tek çizgide 2–2000 nokta gerekli.")
    clean=[]
    for point in raw:
        if not isinstance(point,list) or len(point)!=2: raise RouteError("Her nokta [x, y] biçiminde olmalı.")
        x,y=map(number,point)
        if not (0<=x<=1000 and 0<=y<=750): raise RouteError("Çizgi harita sınırları içinde kalmalı.")
        if not clean or math.dist(clean[-1],[x,y])>.01: clean.append([x,y])
    if len(clean)<2: raise RouteError("En az iki farklı nokta çiz.")
    meters=[[x/10,y/10] for x,y in clean]
    length=sum(math.dist(a,b) for a,b in zip(meters,meters[1:]))
    if not 2<=length<=300: raise RouteError("Rota uzunluğu 2–300 metre arasında olmalı.")
    points=simplify(meters); steps=checkpoints(points)
    if len(steps)>180: raise RouteError("Çizgi çok ayrıntılı; daha sade bir rota çiz.")
    entities=geometry(scene)
    problem=surface_problem(points[0],entities)
    if problem: raise RouteError("Başlangıç: "+problem)
    warnings=[]
    if surface_problem(points[-1],entities): warnings.append("Bitiş yürünebilir bir yüzeyde görünmüyor; test başarısız olabilir.")
    samples=[]
    for a,b in zip(points,points[1:]):
        n=max(1,math.ceil(math.dist(a,b)/.5))
        samples.extend([[a[0]+(b[0]-a[0])*i/n,a[1]+(b[1]-a[1])*i/n] for i in range(n+1)])
    if any(surface_problem(p,entities) for p in samples[1:-1]):
        warnings.append("Çizgi suya veya bir engele yaklaşıyor. Karakter saparak geçebilir, takılabilir ya da düşebilir.")
    if length>150: warnings.append("Bu uzun rota 40 oyun saniyelik test sınırına sığmayabilir.")
    definition=dict(points_px=raw,image_size_px=IMAGE,world_size_m=WORLD,scene=scene,controller=controller,original_prompt=prompt)
    photo=payload.get('photo_source')
    if photo is not None:
        if not isinstance(photo,dict) or set(photo)!={'photo_id','image_sha256','extracted_points_sha256'}:
            raise RouteError('Fotoğraf kaynak bilgisi geçersiz.')
        for key,token_length in [('photo_id',32),('image_sha256',64),('extracted_points_sha256',64)]:
            if not isinstance(photo[key],str) or not re.fullmatch('[a-f0-9]{'+str(token_length)+'}',photo[key]): raise RouteError('Fotoğraf kaynak kimliği geçersiz.')
        if photo['extracted_points_sha256'] not in (points_hash(raw),points_hash(raw[::-1])):
            raise RouteError('Fotoğraftan çıkan çizgi değişmiş; yeni çizimi fotoğraf kaynağından ayırarak önizle.')
        definition['photo_source']=photo
    digest=hashlib.sha256(json.dumps(definition,sort_keys=True,ensure_ascii=False,allow_nan=False,separators=(',',':')).encode()).hexdigest()
    return dict(preview_hash=digest,input=definition,schema_version=1,source='photo_red_line' if photo else 'user_pointer_stroke',units='meters',
        origin='top_left',image_x_to_world='X',image_y_to_world='Y',points_m=points,waypoints_m=steps,
        length_m=round(length,2),warnings=warnings,entities=entities,checkpoint_radius_m=1.25,
        max_simulation_s=40,obstacle=SCENES[scene]['obstacle'])
