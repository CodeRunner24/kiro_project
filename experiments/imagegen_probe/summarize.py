"""Offline report from saved JSON. Never calls a model or edits original images."""
import base64
import html
import json
import timeit
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle
from PIL import Image
from bridge_check import check_bridge

root=Path(__file__).resolve().parent;out=root/'artifacts'
read=lambda p:json.loads(p.read_text(encoding='utf-8'))
def dump(p,v):p.write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
def pretty(v):return html.escape(json.dumps(v,ensure_ascii=False,indent=2))
def image_data(p):return 'data:image/png;base64,'+base64.b64encode(p.read_bytes()).decode()
def boolean(v):return 'true' if v is True else 'false' if v is False else 'unknown'
def rect(b,color,layer,fill='none'):
    x,y,x2,y2=b
    return f'<rect class="{layer}" x="{x}" y="{y}" width="{x2-x}" height="{y2-y}" fill="{fill}" stroke="{color}" stroke-width="2"/>'

result=read(out/'results.json');generation=read(out/'generation.json')
cards=[];checks=[]
fig,axes=plt.subplots(1,2,figsize=(16,6))
for i,(case,ax) in enumerate(zip(result['cases'],axes)):
    name=case['case'];prediction=read(out/f'{name}.prediction.json')
    start=timeit.default_timer();check=check_bridge(prediction)
    check['calculation_seconds']=timeit.default_timer()-start;checks.append(check)
    checked={**prediction,'true_bridge_spans_river':check['true_bridge_spans_river'],'bridge_contact_check':check}
    dump(out/f'{name}.checked.json',checked)
    case.update(true_bridge_spans_river=check['true_bridge_spans_river'],bridge_contact_check=check)
    dump(out/f'{name}.evaluation.json',case)
    shapes=[]
    for bank,color in zip(check.get('bank_boxes',[]),['#109867','#2466cb']):shapes.append((bank,color,'banks',color+'22'))
    for key,color,layer in [('river_bbox','#1788ae','river'),('bridge_bbox','#c93991','bridge')]:
        if key in check:shapes.append((check[key],color,layer,'none'))
    for endpoint in check.get('endpoint_boxes',[]):shapes.append((endpoint,'#d36a12','ends','#ef9a3055'))
    im=Image.open(out/f'{name}.png');w,h=im.size
    svg=''.join(rect(*shape) for shape in shapes)
    ax.imshow(im,extent=[0,1000,1000,0]);ax.set_aspect(h/w)
    for box,color,layer,fill in shapes:
        x,y,x2,y2=box;ax.add_patch(Rectangle((x,y),x2-x,y2-y,edgecolor=color,facecolor=fill,linewidth=2))
    ax.set_title(f"{name}: model={boolean(check['model_bridge_spans_river'])}, checked={boolean(check['true_bridge_spans_river'])}");ax.axis('off')
    areas=check.get('contact_area_normalized_units_squared',[0,0])
    cards.append(f'''<article><h2>{'A · Köprü kıyılara ulaşıyor' if i==0 else 'B · Nehir genişledi, köprü kısa kaldı'}</h2>
    <div class="picture" style="aspect-ratio:{w}/{h}"><img alt="{name}: üretilen kroki" src="{image_data(out/f'{name}.png')}"><svg viewBox="0 0 1000 1000" preserveAspectRatio="none" aria-label="Kıyı, köprü ve uç kutuları">{svg}</svg></div>
    <table><tr><th>Model bridge_spans_river</th><td>{boolean(check['model_bridge_spans_river'])}</td></tr>
    <tr><th>Birinci uç → kendi kıyısı</th><td>{boolean(check['first_end_touches_land'])} · alan {areas[0]:.2f}</td></tr>
    <tr><th>İkinci uç → karşı kıyı</th><td>{boolean(check['second_end_touches_land'])} · alan {areas[1]:.2f}</td></tr>
    <tr class="verdict"><th>true_bridge_spans_river</th><td>{boolean(check['true_bridge_spans_river'])}</td></tr></table>
    <p class="muted">Alanlar normalize koordinat biriminin karesidir; m² değildir. Sıfır alan, temas yok demektir.</p>
    <details><summary>Hesap ve tam JSON</summary><pre>{pretty(checked)}</pre></details></article>''')
fig.tight_layout();fig.savefig(out/'bridge_contacts.png',dpi=140);plt.close(fig)
dump(out/'results.json',result)
generated=[generation[k]['seconds'] for k in ['a','b']]
total=generation['generation_sum_seconds']+sum(c['request_wall_seconds'] for c in result['cases'])
time_rows=''.join(f"<tr><td>{html.escape(c['case'])}</td><td>{generated[i]:.2f}</td><td>{c['request_wall_seconds']:.2f}</td><td>{c['reported_model_load_seconds']:.2f}</td><td>{c['wall_excluding_reported_load_seconds']:.2f}</td></tr>" for i,c in enumerate(result['cases']))
css='''*{box-sizing:border-box}body{margin:0;background:#f2f5f7;color:#183139;font:16px/1.6 system-ui,Segoe UI,sans-serif}main{max-width:1500px;margin:auto;padding:32px}h1{font-size:clamp(26px,4vw,44px);line-height:1.15}h2{font-size:21px}header{max-width:1000px;margin-bottom:28px}.tag{color:#15735d;font-weight:700;letter-spacing:.08em}.grid{display:grid;grid-template-columns:1fr 1fr;gap:24px}article,section{background:white;padding:22px;border:1px solid #d8e3e6;border-radius:14px;margin-bottom:24px}.picture{position:relative;width:100%;overflow:hidden;background:#eee}.picture img,.picture svg{display:block;width:100%;height:100%;position:absolute;inset:0}.controls{display:flex;gap:22px;flex-wrap:wrap;margin:20px 0}.controls label{cursor:pointer}.muted{color:#536d75;font-size:14px}table{border-collapse:collapse;width:100%;margin:16px 0}td,th{padding:10px;text-align:left;border-bottom:1px solid #e1e9eb}th{font-weight:600}.verdict{background:#e8f4f0}code,pre{font-family:ui-monospace,Consolas,monospace}pre{overflow:auto;background:#10282f;color:#e4f2ed;padding:18px;border-radius:8px;font-size:12px;max-height:560px}details summary{cursor:pointer;color:#146652;font-weight:600}input{accent-color:#15735d}.formula{display:block;padding:16px;background:#10282f;color:#b9f0d7;border-radius:8px;overflow:auto}.wide{max-width:100%}@media(max-width:900px){.grid{grid-template-columns:1fr}main{padding:16px}td,th{padding:7px;font-size:14px}}@media print{body{background:white}main{padding:0}article,section{break-inside:avoid}.controls,details{display:none}}'''
document=f'''<!doctype html><html lang="tr"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Imagegen → Gemma · Köprü temas kontrolü</title><style>{css}</style></head><body><main>
<header><div class="tag">SKETCH WORLD · GEOMETRİ KONTROLÜ</div><h1>Model önerisi + iki uçta kara teması</h1><p>Köprünün iki ucunu ayrı kara kutularıyla karşılaştırıyoruz. Modelin ham yanıtı korunuyor; kodun sonucu <code>true_bridge_spans_river</code> alanına yazılıyor.</p></header>
<section><h2>Karar kuralı</h2><code class="formula">true_bridge_spans_river = (bridge_spans_river is true) AND first_end_touches_land AND second_end_touches_land</code>
<p>Tek büyük <code>terrain</code> kutusu bütün sahneyi kapsar. İki kara kutusu, nehir kutusunun solunda/sağında türetilir. Dikey köprüde üst/alt kullanılır. Köprünün iki ucundaki %10'luk bantların kendi kıyı kutularıyla <strong>pozitif alanlı kesişimi</strong> gerekir. Yalnız çizgi boyunca değmek onaylanmaz.</p>
<p><strong>Sınır:</strong> Bu, kutularla hesaplanan bir geometri adayıdır; alan adı fiziksel doğruluk garantisi vermez. Kıvrımlı nehirlerde tüm nehrin sınırlayıcı kutusu dar bir geçişi gereğinden geniş gösterebilir. Kesin kontrol için kıyı poligonu/maske, ardından Unreal hareket testi gerekir. Eksik/belirsiz veri <code>false</code> ve <code>needs_review</code> üretir; “kesin geçilmez” hükmü verilmez.</p>
<div class="controls"><label><input type="checkbox" checked data-layer="banks"> Kıyı kutuları</label><label><input type="checkbox" checked data-layer="ends"> Köprü uçları</label><label><input type="checkbox" checked data-layer="river"> Nehir kutusu</label><label><input type="checkbox" checked data-layer="bridge"> Köprü kutusu</label></div>
<p class="muted">Yeşil/mavi alanlar: türetilmiş karşı kıyılar. Turuncu: uç bantları. Pembe: modelin köprü kutusu. Bunlar elle doğrulanmış piksel sınırları değildir.</p></section>
<div class="grid">{''.join(cards)}</div>
<section><h2>Ölçülen süreler</h2><div style="overflow:auto"><table><tr><th>Girdi</th><th>Görsel üretimi (sn)</th><th>Gemma isteği (sn)</th><th>Model yükleme (sn)</th><th>Yükleme hariç (sn)</th></tr>{time_rows}</table></div>
<p>Üretim + iki model isteği: <strong>{total:.2f} sn</strong>. Kod hazırlama, inceleme ve raporlama hariç. İlk analiz betiği {result['analysis_wall_seconds']:.2f} sn sürdü. Süreler tek koşuya aittir. Yeni temas hesabı kayıtlı JSON üzerinde yapıldı; yeni model/görsel çağrısı yok.</p><img class="wide" alt="Süre grafiği" src="{image_data(out/'timings.png')}"></section>
<section><h2>Diğer bulgular ve kapsam</h2><p>İki görselde de 50 × 30 metre notu ve dört nesne türü okundu. Tür sözlüğü promptta verildi. B için modelin <code>bridge_spans_river=true</code> yorumu kutu kontrolüyle reddedildi. Kutularda konum hataları ve üstten fazla kâğıt alanı var. Hassas poligon doğruluğu veya IoU ölçülmedi.</p>
<p>Eski tam RGB paleti iki görselde de başarısız oldu. Basit renk tonu denemesinin köprü adayı tüm harita genişliğine yayıldığı için reddedildi. Yeni karar bu başarısız maskeyi kullanmaz; kayıtlı model kutularını kullanır.</p>
<p>Girdiler yerleşik image_gen ile üretilmiştir; B, A'nın nehir genişletilmiş düzenlemesidir. Gerçek insan çizimi/fotoğrafı veri seti değildir. Unreal ve RL bu deneyde çalıştırılmadı. Gemma önceki koşu sonunda boşaltıldı; bu HTML kayıtlı çıktılardan üretildi.</p>
<details><summary>Tam görsel üretim/düzenleme promptları</summary><pre>{pretty(generation)}</pre></details>
<details><summary>Tekrar komutları ve dosyalar</summary><pre>python -m unittest discover -s experiments/imagegen_probe -p test_bridge_check.py -v
python experiments/imagegen_probe/summarize.py

Ham yanıt: artifacts/sketch_a.prediction.json / sketch_b.prediction.json
Kontrol edilmiş: artifacts/sketch_a.checked.json / sketch_b.checked.json
Girdiler: artifacts/sketch_a.png / sketch_b.png
Kesişim hesabı: bridge_check.py
İstek/süre kayıtları: *.request.json / *.timing.json
HTML, içindeki görsellerle çevrimdışı açılır.</pre></details></section>
</main><script>document.querySelectorAll('[data-layer]').forEach(input=>input.addEventListener('change',()=>document.querySelectorAll('svg .'+input.dataset.layer).forEach(el=>el.style.display=input.checked?'':'none')));</script></body></html>'''
(root/'RESULTS.html').write_text(document,encoding='utf-8')
print(json.dumps([{'case':c['case'],'first_end':k['first_end_touches_land'],'second_end':k['second_end_touches_land'],'model':k['model_bridge_spans_river'],'true_bridge_spans_river':k['true_bridge_spans_river'],'calculation_ms':k['calculation_seconds']*1000} for c,k in zip(result['cases'],checks)],indent=2))
print('Saved RESULTS.html and bridge_contacts.png; no model calls made.')
