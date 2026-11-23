"""Photo -> calibrated, ordered red stroke. Explicitly CV, not LLM inference."""
import hashlib
import io
import json
import re
import timeit
import warnings
from pathlib import Path

import cv2
import numpy as np
from PIL import Image,ImageOps
from route_contract import RouteError


def points_hash(points):
    data=[[round(float(x),4),round(float(y),4)] for x,y in points]
    return hashlib.sha256(json.dumps(data,separators=(',',':')).encode()).hexdigest()


def decode(data):
    if not data or len(data)>10*1024*1024: raise RouteError('Fotoğraf en fazla 10 MB olmalı.')
    try:
        with warnings.catch_warnings():
            warnings.simplefilter('error',Image.DecompressionBombWarning)
            with Image.open(io.BytesIO(data)) as source:
                if source.format not in ('PNG','JPEG','WEBP'): raise RouteError('JPG, PNG veya WebP fotoğraf yükle.')
                if source.width*source.height>20_000_000: raise RouteError('Fotoğraf en fazla 20 megapiksel olmalı.')
                image=ImageOps.exif_transpose(source).convert('RGB')
                image.thumbnail((1800,1800))
                return np.array(image)
    except RouteError: raise
    except Exception as error: raise RouteError('Görüntü okunamadı; geçerli bir JPG, PNG veya WebP yükle.') from error


def order_quad(points):
    p=np.array(points,dtype=np.float32); center=p.mean(axis=0)
    p=p[np.argsort(np.arctan2(p[:,1]-center[1],p[:,0]-center[0]))]
    return np.roll(p,-int(np.argmin(p.sum(axis=1))),axis=0)


def detect_frame(image):
    gray=cv2.cvtColor(image,cv2.COLOR_RGB2GRAY)
    _,binary=cv2.threshold(gray,90,255,cv2.THRESH_BINARY_INV)
    contours,_=cv2.findContours(binary,cv2.RETR_LIST,cv2.CHAIN_APPROX_SIMPLE)
    candidates=[]; size=image.shape[0]*image.shape[1]
    for contour in contours:
        area=cv2.contourArea(contour)
        if not .18*size<area<.94*size: continue
        polygon=cv2.approxPolyDP(contour,.015*cv2.arcLength(contour,True),True)
        if len(polygon)==4 and cv2.isContourConvex(polygon): candidates.append((area,order_quad(polygon[:,0,:])))
    candidates.sort(key=lambda x:x[0],reverse=True)
    if not candidates: return None
    best=candidates[0]
    for area,quad in candidates[1:]:
        if area<.75*best[0]: break
        overlap,_=cv2.intersectConvexConvex(best[1],quad)
        if overlap/min(area,best[0])<.6: return None
    return best[1].round(2).tolist()


def thin(mask):
    # Vectorized Zhang-Suen thinning, no optional contrib package required.
    image=(mask>0).astype(np.uint8)
    image=np.pad(image,1)
    for _ in range(100):
        changed=False
        for phase in (0,1):
            c=image[1:-1,1:-1]
            p=[image[:-2,1:-1],image[:-2,2:],image[1:-1,2:],image[2:,2:],image[2:,1:-1],image[2:,:-2],image[1:-1,:-2],image[:-2,:-2]]
            total=sum(p)
            transitions=sum(((p[i]==0)&(p[(i+1)%8]==1)).astype(np.uint8) for i in range(8))
            if phase==0: keep=(p[0]*p[2]*p[4]==0)&(p[2]*p[4]*p[6]==0)
            else: keep=(p[0]*p[2]*p[6]==0)&(p[0]*p[4]*p[6]==0)
            remove=(c==1)&(total>=2)&(total<=6)&(transitions==1)&keep
            if remove.any(): c[remove]=0; changed=True
        if not changed: break
    return image[1:-1,1:-1]


def ordered_line(skeleton):
    ys,xs=np.where(skeleton); pixels=set(zip(xs.tolist(),ys.tolist()))
    def graph():
        result={}
        for x,y in pixels:
            adjacent=[]
            for dx,dy in [(-1,0),(1,0),(0,-1),(0,1),(-1,-1),(-1,1),(1,-1),(1,1)]:
                q=(x+dx,y+dy)
                if q not in pixels: continue
                if dx and dy and ((x+dx,y) in pixels or (x,y+dy) in pixels): continue
                adjacent.append(q)
            result[x,y]=adjacent
        return result
    # Remove only short rasterization spurs, never choose a long branch.
    for _ in range(8):
        neighbors=graph(); cut=set()
        for endpoint in [p for p,n in neighbors.items() if len(n)==1]:
            chain=[endpoint]; previous=None; current=endpoint
            while len(chain)<=8:
                onward=[p for p in neighbors[current] if p!=previous]
                if len(onward)!=1: break
                nxt=onward[0]
                if len(neighbors[nxt])>2: cut.update(chain); break
                previous,current=current,nxt; chain.append(current)
        if not cut: break
        pixels-=cut
    neighbors=graph(); endpoints=[p for p,n in neighbors.items() if len(n)==1]
    if len(endpoints)!=2 or any(len(n)>2 for n in neighbors.values()):
        raise RouteError('Kırmızı çizgi dallanıyor, kesişiyor veya kapalı bir halka. Tek, açık bir rota kullan; başlangıcı sonra yönünü çevirerek seçebilirsin.')
    path=[]; previous=None; current=min(endpoints)
    while True:
        path.append(current)
        onward=[p for p in neighbors[current] if p!=previous]
        if not onward: break
        previous,current=current,onward[0]
        if len(path)>len(pixels): raise RouteError('Çizgi sırası belirsiz; rotayı sadeleştir.')
    if len(path)<.99*len(pixels): raise RouteError('Çizginin tamamı tek rotaya bağlanamadı.')
    if len(path)<25: raise RouteError('Kırmızı rota çok kısa veya seçilemiyor.')
    reduced=cv2.approxPolyDP(np.array(path,dtype=np.float32).reshape(-1,1,2),1.3,False)[:,0,:]
    return reduced.round(3).tolist(),path


def extract(image,corners,folder=None):
    start=timeit.default_timer(); h,w=image.shape[:2]
    try: quad=np.array(corners,dtype=np.float32)
    except Exception as error: raise RouteError('Dört harita köşesini seç.') from error
    if quad.shape!=(4,2) or not np.isfinite(quad).all() or not cv2.isContourConvex(quad): raise RouteError('Köşeler sol üst, sağ üst, sağ alt, sol alt sırasıyla olmalı.')
    if np.any(quad<0) or np.any(quad[:,0]>=w) or np.any(quad[:,1]>=h) or cv2.contourArea(quad,oriented=True)<.05*w*h:
        raise RouteError('Harita köşeleri fotoğrafın içinde, yeterince büyük bir alanı çevrelemeli.')
    matrix=cv2.getPerspectiveTransform(quad,np.array([[0,0],[999,0],[999,749],[0,749]],np.float32))
    rectified=cv2.warpPerspective(image,matrix,(1000,750))
    hsv=cv2.cvtColor(rectified,cv2.COLOR_RGB2HSV)
    mask=(cv2.inRange(hsv,(0,95,45),(12,255,255))|cv2.inRange(hsv,(168,95,45),(179,255,255)))
    red=rectified[:,:,0].astype(float); green=rectified[:,:,1].astype(float); blue=rectified[:,:,2].astype(float)
    mask[((red<green*1.25)|(red<blue*1.2))]=0
    mask=cv2.morphologyEx(mask,cv2.MORPH_CLOSE,np.ones((3,3),np.uint8))
    n,labels,stats,_=cv2.connectedComponentsWithStats(mask)
    areas=stats[1:,cv2.CC_STAT_AREA]
    if len(areas)==0 or areas.max()<60: raise RouteError('Kırmızı rota bulunamadı. Kırmızı kalemle belirgin, tek bir çizgi kullan.')
    parts=[i for i in range(1,n) if stats[i,cv2.CC_STAT_AREA]>=max(25,float(areas.max())*.01)]
    if len(parts)!=1: raise RouteError('Birden fazla ayrı kırmızı çizgi/nesne bulundu. Kırmızıyı yalnızca tek, kesintisiz rota için kullan; harita köşelerini değiştirmek başka kırmızı nesneleri rota yapmaz.')
    mask=(labels==parts[0]).astype(np.uint8)*255
    distance=cv2.distanceTransform(mask,cv2.DIST_L2,3)
    if distance.max()>18: raise RouteError('Kırmızı alan çizgiden çok dolu bir şekle benziyor. Yalnız ince rotayı kırmızı kullan.')
    skeleton=thin(mask); points,path=ordered_line(skeleton)
    overlay=rectified.copy()
    cv2.polylines(overlay,[np.array(points,np.int32)],False,(20,70,210),2,cv2.LINE_AA)
    for i,p in enumerate([points[0],points[-1]]):
        cv2.circle(overlay,tuple(map(int,p)),8,(25,125,65) if i==0 else (30,70,180),-1)
        cv2.putText(overlay,'A' if i==0 else 'B',(int(p[0])+10,int(p[1])-8),cv2.FONT_HERSHEY_SIMPLEX,.7,(15,35,45),2)
    if folder:
        folder=Path(folder)
        for name,data in [('rectified.png',rectified),('overlay.png',overlay),('mask.png',mask),('skeleton.png',skeleton*255)]:
            Image.fromarray(data).save(folder/name)
    return dict(points_px=points,image_size_px=[1000,750],world_size_m=[100,75],corners_px=quad.tolist(),
        homography=matrix.tolist(),method='red_hsv_zhang_suen_ordered_graph',llm_used=False,
        extracted_points_sha256=points_hash(points),skeleton_pixels=len(path),elapsed_s=timeit.default_timer()-start,
        direction_note='A: soldaki uç otomatik seçildi. Gerekirse Yönü çevir; yön fotoğraftan tahmin edilmedi.')
