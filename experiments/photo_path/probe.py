"""Known red-stroke geometry, paper-photo distortions and measured extraction."""
import base64
import hashlib
import html
import json
import sys
import timeit
from pathlib import Path
import cv2
import numpy as np
from PIL import Image,ImageDraw,ImageFont
from tqdm import tqdm

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'apps/route_lab'))
from photo_path import decode,detect_frame,extract
from route_contract import RouteError
OUT=Path(__file__).resolve().parent/'artifacts'


def paper(points):
    image=Image.new('RGB',(1120,870),'#faf8f0'); d=ImageDraw.Draw(image)
    d.rectangle((60,70,1059,819),outline='#222831',width=3)
    # Non-red diagram objects; only the route uses red.
    d.rectangle((500,72,619,817),fill='#91c2d9')
    d.rectangle((470,425,649,465),fill='#b09b75',outline='#625741',width=2)
    d.rectangle((820,190,899,249),outline='#243c4d',width=3)
    font=ImageFont.truetype('C:/Windows/Fonts/segoepr.ttf',22)
    d.text((65,20),'WORLD: 100 m x 75 m',font=font,fill='#293944')
    p=[(int(x+60),int(y+70)) for x,y in points]
    d.line(p,fill='#c22539',width=7,joint='curve')
    for x,y in p: d.ellipse((x-3,y-3,x+3,y+3),fill='#c22539')
    return image


def dense(points):
    result=[]
    for a,b in zip(points,points[1:]):
        a,b=np.array(a),np.array(b); n=max(1,int(np.ceil(np.linalg.norm(b-a))))
        result.extend(a+(b-a)*t for t in np.linspace(0,1,n))
    return np.array(result)


def errors(predicted,truth):
    a,b=dense(predicted),dense(truth)
    def nearest(x,y):
        return np.concatenate([np.linalg.norm(chunk[:,None,:]-y[None,:,:],axis=2).min(axis=1) for chunk in np.array_split(x,max(1,len(x)//100))])
    d=np.r_[nearest(a,b),nearest(b,a)]
    return dict(mean_error_px=float(d.mean()),p95_error_px=float(np.percentile(d,95)),max_error_px=float(d.max()),
        mean_error_m=float(d.mean()/10),endpoint_error_px=float(min(np.linalg.norm(np.array(predicted)[[0,-1]]-np.array(truth)[[0,-1]],axis=1).mean(),
            np.linalg.norm(np.array(predicted)[[0,-1]]-np.array(truth)[[-1,0]],axis=1).mean())))


def main():
    OUT.mkdir(parents=True,exist_ok=True); rng=np.random.default_rng(85)
    curves={
        'straight':[[180,250],[780,500]],
        'bridge':[[222,311],[380,375],[619,375],[719,438.5]],
        'backtracking':[[180,200],[650,200],[650,300],[300,300],[300,470],[780,470]],
        'smooth_curve':[[float(x),float(350+85*np.sin(t))] for x,t in zip(np.linspace(180,780,45),np.linspace(-1.1,5.2,45))],
        'perspective_shadow':[[222,311],[380,375],[619,375],[719,438.5]],
    }
    rows=[]
    for name,points in tqdm(curves.items(),desc='Photo red-path probe',file=sys.stdout):
        folder=OUT/name; folder.mkdir(exist_ok=True); image=paper(points)
        if name=='perspective_shadow':
            src=np.array([[0,0],[1119,0],[1119,869],[0,869]],np.float32)
            dst=np.array([[160,85],[1240,155],[1320,1040],[70,960]],np.float32)
            transform=cv2.getPerspectiveTransform(src,dst)
            canvas=cv2.warpPerspective(np.array(image),transform,(1400,1120),borderValue=(112,100,84))
            yy,xx=np.mgrid[:1120,:1400]
            shadow=.54+.43*xx/1400
            canvas=np.clip(canvas*shadow[:,:,None]+rng.normal(0,1.3,canvas.shape),0,255).astype(np.uint8)
            image=Image.fromarray(canvas)
        image.save(folder/'input.jpg',quality=91)
        frame=detect_frame(decode((folder/'input.jpg').read_bytes()))
        if frame is None: raise AssertionError((name,'frame not found'))
        result=extract(decode((folder/'input.jpg').read_bytes()),frame,folder)
        metrics=errors(result['points_px'],points)
        row=dict(case=name,**metrics,extraction_s=result['elapsed_s'],points=len(result['points_px']),auto_frame=True)
        assert row['mean_error_px']<4 and row['p95_error_px']<7,row
        (folder/'result.json').write_text(json.dumps(dict(extraction=result,ground_truth=points,metrics=row),indent=2))
        rows.append(row); print('MEASURED',json.dumps(row),flush=True)
    # Negative cases: never silently choose one branch or join separate paths.
    rejects=[]
    for name,branches in [('branched',[[[200,250],[500,350],[760,250]],[[500,350],[500,550]]]),
                          ('two_lines',[[[200,250],[400,300]],[[600,400],[800,450]]])]:
        folder=OUT/name; folder.mkdir(exist_ok=True)
        image=paper(branches[0]); d=ImageDraw.Draw(image)
        d.line([(x+60,y+70) for x,y in branches[1]],fill='#c22539',width=7)
        image.save(folder/'input.png'); array=np.array(image)
        try: extract(array,detect_frame(array),folder)
        except RouteError as error: rejects.append(dict(case=name,status='rejected',reason=str(error)))
        else: raise AssertionError(name+' should have rejected')
    summary=dict(positive_cases=rows,rejected_cases=rejects,real_phone_photos_tested=False,
        provenance='Programmatically drawn red pen strokes; perspective/shadow/noise fixture is synthetic, not a real camera capture.')
    (OUT/'summary.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2),encoding='utf-8')
    make_report(summary)


def make_report(summary):
    body='''<!doctype html><html lang="tr"><meta charset="utf-8"><title>Fotoğraftan kırmızı rota</title>
    <style>body{font:17px system-ui;max-width:1200px;margin:35px auto;padding:20px;background:#f6f5ef;color:#253e38}img{width:49%;vertical-align:top}table{border-collapse:collapse;width:100%}td,th{border:1px solid #bdccbf;padding:10px}pre{white-space:pre-wrap}</style>
    <h1>Görüntüden kırmızı rotayı koordinatlara çıkarma</h1><p>Koordinatlar görüntü işleme ile ölçüldü: harita çerçevesi → perspektif düzeltme → kırmızı maske → çizgi iskeleti → sıralı noktalar. LLM sonucu olarak sunulmaz.</p>
    <p>Beş sentetik çizim ve iki belirsizlik testi kullanıldı. Eğik/gölgeli örnek gerçek telefon fotoğrafı değildir. Gerçek insan çizimleri ve telefon fotoğrafları henüz değerlendirilmedi. Ölçek mevcut dünya için açıkça 100 × 75 metredir.</p>
    <table><tr><th>Çizgi</th><th>Ort. hata (piksel)</th><th>%95 hata (piksel)</th><th>Ort. hata (m)</th><th>Çıkarım (s)</th></tr>'''
    for row in summary['positive_cases']:
        body+='<tr>'+''.join('<td>'+str(v)+'</td>' for v in [row['case'],round(row['mean_error_px'],3),round(row['p95_error_px'],3),round(row['mean_error_m'],3),round(row['extraction_s'],3)])+'</tr>'
    body+='</table>'
    for row in summary['positive_cases']:
        folder=OUT/row['case']; body+='<h2>'+row['case']+'</h2>'
        for path in [folder/'input.jpg',folder/'overlay.png']:
            body+='<img src="data:image/'+('jpeg' if path.suffix=='.jpg' else 'png')+';base64,'+base64.b64encode(path.read_bytes()).decode()+'">'
    body+='<h2>Reddedilen belirsiz çizimler</h2><pre>'+html.escape(json.dumps(summary['rejected_cases'],indent=2,ensure_ascii=False))+'</pre>'
    for case in summary['rejected_cases']:
        body+='<img src="data:image/png;base64,'+base64.b64encode((OUT/case['case']/'input.png').read_bytes()).decode()+'">'
    model_path=OUT/'gemma_comparison.json'
    if model_path.exists():
        model=json.loads(model_path.read_text(encoding='utf-8'))
        body+='<h2>Gemma 12B ile ayrı karşılaştırma</h2><p>Model aynı hizalanmış görüntüleri ve koordinat sözleşmesini aldı; doğru yol noktaları verilmedi. Genel yol biçimini çıkardı, kesin koordinatları daha fazla saptı. Bu nedenle çalışan yükleme akışında CV kullanılıyor. Bu iki deneme geniş model değerlendirmesi değildir.</p>'
        body+='<table><tr><th>Örnek</th><th>Gemma ort. hata (px)</th><th>Ölçekte hata (m)</th><th>Toplam süre (s)</th><th>Model yükleme (s)</th></tr>'
        for r in model['results']:
            body+='<tr>'+''.join('<td>'+str(v)+'</td>' for v in [r['case'],round(r['mean_error_px'],3),round(r['mean_error_m'],3),round(r['wall_s'],3),round(r['load_s'],3)])+'</tr>'
        body+='</table>'
        for r in model['results']:
            body+='<h3>'+r['case']+': CV (sol) / Gemma (sağ)</h3>'
            for name in ['overlay.png','gemma.overlay.png']:
                body+='<img src="data:image/png;base64,'+base64.b64encode((OUT/r['case']/name).read_bytes()).decode()+'">'
        body+='<p>Çağrılardan sonra Gemma bellekten boşaltıldı. Ham model yanıtları, prompt ve süreler artifacts içinde saklandı.</p>'
    if (OUT/'integration.json').exists():
        integration=json.loads((OUT/'integration.json').read_text(encoding='utf-8'))
        body+='<h2>Fotoğraf yükleme → önizleme → gerçek Unreal testi</h2><p>Eğik/gölgeli örnek gerçek Chromium dosya seçicisiyle yüklendi. Koordinatlar yeniden çizilmeden mevcut PPO ve kontrolcüye gönderildi. İki oyuncu da köprüyü tamamladı. Bu tek sahne bağlantı denemesidir; genel politika başarısı değildir.</p><pre>'+html.escape(json.dumps(integration,indent=2,ensure_ascii=False))+'</pre>'
        for name in ['ui_photo_preview.png','ui_photo_result.png']:
            body+='<img style="width:100%" src="data:image/png;base64,'+base64.b64encode((OUT/name).read_bytes()).decode()+'">'
    body+='</html>'
    (OUT.parent/'RESULTS.html').write_text(body,encoding='utf-8')


if __name__=='__main__': main()
