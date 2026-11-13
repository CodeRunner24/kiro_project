"""Standalone HTML evidence from actual browser/Unreal integration checks."""
import base64
import html
import json
from pathlib import Path
from playwright.sync_api import sync_playwright,expect

HERE=Path(__file__).resolve().parent
OUT=HERE/'validation'
data=json.loads((OUT/'ui_validation.json').read_text(encoding='utf-8'))
preserved=json.loads((OUT/'preservation.json').read_text(encoding='utf-8'))
with sync_playwright() as p:
    browser=p.chromium.launch(headless=True)
    for trial in data['tests'][:2]:
        page=browser.new_page(viewport={'width':1500,'height':1300})
        page.add_init_script("sessionStorage.setItem('routeLabJob',"+json.dumps(trial['job_id'])+");")
        page.goto('http://127.0.0.1:17841/')
        expect(page.locator('#outcomes article')).to_have_count(2)
        page.select_option('#trial','0')
        page.locator('#scrub').evaluate("el=>{el.value=el.max;el.dispatchEvent(new Event('input',{bubbles:true}));}")
        page.screenshot(path=str(OUT/f"{trial['route']}_result.png"),full_page=True)
        page.close()
    browser.close()

page='''<!doctype html><html lang="tr"><meta charset="utf-8"><title>Rota Atölyesi · Doğrulama</title>
<style>body{font:17px system-ui;max-width:1150px;margin:30px auto;padding:20px;background:#f5f5ef;color:#25423b}img{width:100%;border:1px solid #cad7c3;margin:15px 0}table{border-collapse:collapse;width:100%}td,th{padding:12px;border:1px solid #c7d2c0}pre{white-space:pre-wrap;background:#e6ecdf;padding:18px}.mobile{max-width:390px}</style>
<h1>Kullanıcı çizimi → gerçek Unreal testi</h1><p><a href="http://127.0.0.1:17841/">Yerel Rota Atölyesi'ni aç</a></p>
<p>Rotalar gerçek Chromium'da fareyle çizildi. Önizleme onayından sonra mevcut PPO ve sensörlü kontrolcü,
aynı kullanıcı başlangıcından Unreal CharacterMovement ile yürüdü. Her testin dosyaları ayrı klasöre kaydedildi; eğitim yapılmadı.</p>
<table><tr><th>Çizim</th><th>PPO</th><th>Sensörlü kontrolcü</th><th>Koşu süresi</th></tr>'''
for trial in data['tests'][:2]:
    page+='<tr>'+''.join('<td>'+html.escape(str(v))+'</td>' for v in [trial['route'],trial['results'][0]['result'],trial['results'][1]['result'],str(trial['worker_wall_s'])+' s'])+'</tr>'
page+='</table><p>Ters rotadaki PPO süre aşımı kullanıcıya açıkça gösterildi. Başarısızlık yolun imkânsızlığını kanıtlamaz. Bu iki rota arayüz bağlantısını sınar; genel politika başarısı değildir.</p>'
for name,label in [('forward_preview.png','Çizim ve kontrol noktası önizlemesi'),('forward_result.png','İleri rota: iki kontrolcü tamamladı'),('reverse_result.png','Ters rota: PPO süre aşımı, kontrolcü başarılı'),('ui_mobile.png','Mobil yerleşim')]:
    page+='<h2>'+label+'</h2><img '+('class="mobile" ' if name=='ui_mobile.png' else '')+'src="data:image/png;base64,'+base64.b64encode((OUT/name).read_bytes()).decode()+'">'
page+='<h2>Koruma ve kontrol kayıtları</h2><pre>'+html.escape(json.dumps(dict(preservation=preserved,browser=data,edge_cases=json.loads((OUT/'ui_edge_validation.json').read_text())),indent=2,ensure_ascii=False))+'</pre>'
page+='<p>17 Python testi ve üç Unreal otomasyon testi geçti. Test başında/sonunda sayfa yenileme, tek iş kilidi, iptal, oynatım, dosya içe/dışa aktarımı ve gecikmiş önizleme sınandı. Model ve eski deneyler korunur. Arayüz 100 × 75 metre mevcut sahneyle çalışır; görüntü kuşbakışı, fizik 3D Unreal üzerindedir.</p></html>'
(HERE/'VALIDATION.html').write_text(page,encoding='utf-8')
print(HERE/'VALIDATION.html')
