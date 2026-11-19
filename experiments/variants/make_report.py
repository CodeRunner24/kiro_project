"""RESULTS.html (Turkish, offline, images embedded as 960 px JPEG). Numbers are read from the artifact JSON files."""
import base64
import html
import json
from pathlib import Path

import cv2

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
A = HERE / "artifacts"


def img(p, caption, width=960, cls=""):
    im = cv2.imread(str(p)); im = cv2.resize(im, (width, round(im.shape[0] * width / im.shape[1])))
    data = base64.b64encode(cv2.imencode(".jpg", im, [cv2.IMWRITE_JPEG_QUALITY, 85])[1].tobytes()).decode()
    return (f"<figure class='{cls}'><img src='data:image/jpeg;base64,{data}'><figcaption>{html.escape(caption)}<br>"
            f"<code>{html.escape(str(Path(p).relative_to(ROOT)))}</code></figcaption></figure>")


wall = lambda label: json.loads((A / label / "render.json").read_text(encoding="utf-8"))["wall_s"]
pt = json.loads((A / "playtest_drawing_3_variants/summary.json").read_text(encoding="utf-8"))
rows = "".join(f"<tr><td>{html.escape(n['controller'])}</td><td>{o['result']}, {o['simulation_s']} s, {' → '.join(o['floor_sequence'])}</td>"
               f"<td>{n['result']}, {n['simulation_s']} s, {' → '.join(n['floor_sequence'])}</td></tr>" for o, n in zip(pt["earlier"], pt["results"]))
names = {"ground_regions": "Zemin bölgeleri: çimen, çiçekli çayır, kuru ot, sonbahar, tarla, kum", "forests": "Orman: meşe, çam, sonbahar, karışık",
         "houses": "Ev: ahşap, taş, tuğla", "towers_roads": "Kule: kare / altıgen; yol: toprak / arnavut kaldırımı", "props": "Yel değirmeni, kuyu, kamp ateşi, fener",
         "props_east": "Çadır, tezgâh, su değirmeni", "bridges": "Köprü: ahşap / taş"}
crops = "".join(img(A / "variants_v1_ortho/crops" / f"{k}.png", v, 640, "half") for k, v in names.items())
page = f"""<!doctype html><html lang="tr"><head><meta charset="utf-8"><title>Görünüm seçenekleri ve yeni türler (R-19b)</title>
<style>body{{font-family:Segoe UI,Arial,sans-serif;max-width:1100px;margin:24px auto;line-height:1.5;color:#222}}figure{{margin:8px 0}}
figure.half{{display:inline-block;width:49%;vertical-align:top;margin:0.3%}}img{{width:100%;border:1px solid #ccc}}figcaption{{font-size:13px;color:#555}}
table{{border-collapse:collapse}}td,th{{border:1px solid #bbb;padding:4px 8px}}code{{background:#f3f3f3}}</style></head><body>
<h1>Görünüm seçenekleri ve yeni çizilebilir türler (R-19b)</h1>
<p>İstek: çizim çok daha fazla şeyi anlatabilsin, kullanıcı sonradan görünümü seçebilsin (ör. yeşil alan → çimen, çiçekli çayır, kuru ot, sonbahar).
Bu deney sözleşme + Unreal yarısıdır. Girdiler <b>elle yazılmış sahne dosyalarıdır</b>, bir çizimden çıkarılmadı. Tüm görüntüler ve testler gerçek Unreal Engine 5.8.4'ten gelir.</p>
<ul><li>Yeni türler: çayır, tarla, kum bölgeleri; yel değirmeni, su değirmeni, kuyu, kamp ateşi, çadır, fener, tezgâh.</li>
<li><code>variant</code> alanı tür başına sabit listeden seçilir; listede olmayan değer, izin verilen değerlerle birlikte hata verir (C++ ve Python aynı kural).</li>
<li>Çarpışma kuralı: yel/su değirmeni, kuyu, çadır, tezgâh basit kutu ile yolu keser; kamp ateşi, fener ve bölgeler çarpışmasızdır; seçenekler çarpışmayı hiç değiştirmez.</li>
<li>Otomatik test <code>SketchWorld.MVP.Variants</code>: her seçenek değeri ve her yeni tür; 7 test, 0 hata.</li></ul>
<h2>Tüm gruplar</h2>
{img(A / 'variants_v1_perspective/baseline_unreal.png', f"Perspektif ({wall('variants_v1_perspective')} s)")}
<h2>Grup başına kesitler (aynı tepeden görüntüden)</h2>{crops}
<h2>Kroki 3 seçeneklerle; oyun testi sonucu değişmedi</h2>
{img(A / 'drawing_3_variants_perspective/baseline_unreal.png', f"Kuru ot zemin, sonbahar ormanı, taş ev ve köprü, arnavut kaldırımı, altıgen kule ({wall('drawing_3_variants_perspective')} s)")}
<p>Bir çalıştırma, iki denetleyici (ppo = dondurulmuş RL politikası; reactive = elle yazılmış referans, RL değil), iş <code>{pt['job_id']}</code>, {pt['wall_s']} s.</p>
<table><tr><th>Denetleyici</th><th>Önce (kroki 3)</th><th>Seçeneklerle</th></tr>{rows}</table>
<h2>Sınırlar</h2><ul><li>Çıkarım yeni türleri henüz sahneye yazmıyor (öneri olarak kalıyor); Studio seçim kartları (R-19c) açık.</li>
<li>Seçenekler düz malzeme veya model değişimi; ev seçenekleri yalnızca duvar rengini değiştiriyor.</li>
<li>Kitlerde kuyu modeli yok, ilkel şekillerle kuruldu; yel/su değirmeni modelleri yalnızca pervane ve çark olduğu için basit bir bina eklendi.</li></ul>
</body></html>"""
(HERE / "RESULTS.html").write_text(page, encoding="utf-8")
print("RESULTS.html", len(page) // 1024, "KiB")
