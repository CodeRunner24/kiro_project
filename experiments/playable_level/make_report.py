"""Build RESULTS.html (Turkish, offline, images embedded) from the artifacts. Numbers are read from the JSON files."""
import base64
import html
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
A = HERE / "artifacts"


def img(path, caption):
    p = Path(path)
    if not p.is_file():
        return f"<p><i>{html.escape(caption)}: dosya yok ({html.escape(str(p.relative_to(ROOT)))})</i></p>"
    import cv2  # embed as a 960 px JPEG so the offline report stays small; the full PNGs stay in artifacts/
    im = cv2.imread(str(p)); im = cv2.resize(im, (960, round(im.shape[0] * 960 / im.shape[1])))
    data = base64.b64encode(cv2.imencode(".jpg", im, [cv2.IMWRITE_JPEG_QUALITY, 85])[1].tobytes()).decode()
    return (f"<figure><img src='data:image/jpeg;base64,{data}'><figcaption>{html.escape(caption)}<br><code>"
            f"{html.escape(str(p.relative_to(ROOT)))}</code></figcaption></figure>")


def section_character():
    """Step 13 evidence, if it exists (experiments/rl_video_character)."""
    out = []
    base = ROOT / "experiments/rl_video_character/artifacts"
    for rec in sorted(base.glob("*/record.json")) if base.is_dir() else []:
        r = json.loads(rec.read_text(encoding="utf-8"))
        out.append(f"<li><code>{html.escape(rec.parent.name)}</code>: sonuç <b>{html.escape(str(r.get('result')))}</b>, "
                   f"{r.get('simulation_s')} s simülasyon, {r.get('frames')} kare</li>")
        sheet = rec.parent / "contact_sheet.png"
        if sheet.is_file():
            out.append(img(sheet, f"{rec.parent.name} kare özeti"))
    return "".join(out)


pt = json.loads((A / "playtest_after/summary.json").read_text(encoding="utf-8"))
pt2 = json.loads((A / "playtest_after2/summary.json").read_text(encoding="utf-8"))
rows = "".join(
    f"<tr><td>{html.escape(n['controller'])}</td><td>{html.escape(o['result'])}, {o['simulation_s']} s, {' → '.join(o['floor_sequence'])}</td>"
    f"<td>{html.escape(n['result'])}, {n['simulation_s']} s, {' → '.join(n['floor_sequence'])}</td></tr>"
    for o, n in zip(pt["earlier"], pt["results"]))
goal = "<br>".join(html.escape(l) for l in pt["sketch_goal_lines"]) or "(satır yok)"
walls = {d.name: json.loads((d / "render.json").read_text(encoding="utf-8"))["wall_s"] for d in A.iterdir() if (d / "render.json").is_file()}
char = section_character()

page = f"""<!doctype html><html lang="tr"><head><meta charset="utf-8"><title>Oynanabilir seviye ve dünya görünümü (R-16)</title>
<style>body{{font-family:Segoe UI,Arial,sans-serif;max-width:1100px;margin:24px auto;line-height:1.5;color:#222}}
figure{{display:inline-block;width:48%;margin:0.5%;vertical-align:top}}img{{width:100%;border:1px solid #ccc}}
figcaption{{font-size:13px;color:#555}}table{{border-collapse:collapse}}td,th{{border:1px solid #bbb;padding:4px 8px}}
code{{background:#f3f3f3}}</style></head><body>
<h1>Oynanabilir seviye ve dünya görünümü (R-16)</h1>
<p>Bütün görüntüler ve test sonuçları gerçek Unreal Engine 5.8.4 çalıştırmalarından gelir (<code>-game</code> görüntüleri, NullRHI oyun testleri).
Eklenen tüm görsel parçalar çarpışmasızdır (NoCollision); RL sensörleri ve yürüme fiziği aynı dünyayı görür.</p>
<h2>Ne değişti</h2>
<ul>
<li><b>Oyun katmanı:</b> çizilen kırmızı rota (<code>route_m</code>) taş başlangıç pedi, her 8 m'de ahşap kontrol direği ve sondaki hedef işaretine dönüşür. Karakter rotanın ilk noktasında doğar. Hedefe 1,5 m yaklaşınca motor <code>SketchGoal reached</code> satırını bir kez yazar.</li>
<li><b>Su gövdesi:</b> nehir boşluğu −0,5 m'den −6 m'ye kadar su ile dolu; düşüş artık boşluğa değil suya düşmek gibi görünür. Işın testleri boşluğu hâlâ bulur.</li>
<li><b>Dış zemin:</b> haritanın çevresinde 200 m genişliğinde çim halka; harita mavi boşlukta yüzmüyor. Sis değiştirilmedi (bu görüntülerde gerek kalmadı).</li>
<li><b>Malzemeler:</b> daha derin mavi, parlak su; dünya konumuna bağlı gürültüyle iki tonlu çim (<code>setup_visuals.py</code>).</li>
<li><b>Kule beyazdı, nedeni:</b> glTF içe aktarımı Castle Kit malzemelerini Interchange'in beyaz dokusunda (<code>T_White_srgb</code>) bırakmıştı; ayrıca C++ kule gövdesini açık gri <code>M_Stone</code> ile değiştiriyordu. Şimdi kitin renk haritası bağlandı ve taş kule onu kullanıyor.</li>
<li><b>Süsleme:</b> CC0 Kenney çalı, çiçek ve küçük kayalar boş arazide; nesnelere 1,5 m, nehre 1,5 m, rotaya 2 m mesafe kuralıyla. Ev: kapı, iki pencere, baca.</li>
</ul>
<h2>Önce / sonra</h2>
{img(ROOT / 'experiments/drawing_3/artifacts/unreal/baseline_unreal.png', 'Önce: kroki 3 (önceki commit 188f9cb, aynı komut satırı)')}
{img(A / 'after_drawing_3/baseline_unreal.png', f"Sonra: kroki 3 ({walls.get('after_drawing_3')} s)")}
{img(ROOT / 'experiments/drawing_v3/artifacts/render_r1/baseline_unreal.png', 'Önce: drawing_v3_a (aynı varlık geometrisi, kodla karşılaştırıldı)')}
{img(A / 'after_drawing_v3_a/baseline_unreal.png', f"Sonra: drawing_v3_a ({walls.get('after_drawing_v3_a')} s)")}
<h3>İnceleme sonrası düzeltmeler (yalnızca görsel)</h3>
<p>Nehir kıyılarında ve göl kenarında 0,8 m kum şeritleri (eğri nehrin basamaklı kenarlarını da örter), daha koyu su, daha büyük çim lekeleri,
orta gri taş (kule gövdesi artık beyaz görünmüyor). Başlangıç pedindeki karakter oyun modundaki animasyonlu Kenney karakteridir.
Çim deseni bu mesafede hâlâ fark ediliyor.</p>
{img(A / 'after2_drawing_3/baseline_unreal.png', f"Düzeltme sonrası: kroki 3 ({walls.get('after2_drawing_3')} s)")}
{img(A / 'after2_drawing_v3_a/baseline_unreal.png', f"Düzeltme sonrası: drawing_v3_a ({walls.get('after2_drawing_v3_a')} s)")}
<p>Düzeltme sonrası oyun testi (iş <code>{html.escape(pt2['job_id'])}</code>): {html.escape(', '.join(r['controller'] + ' ' + r['result'] + ' ' + str(r['simulation_s']) + ' s' for r in pt2['results']))}; aynı sonuç.</p>
<p>drawing_v3_a kodla çizilmiş sentetik bir girdidir; gerçek el çizimi veya telefon fotoğrafı değildir.</p>
<h2>Kroki 3 oyun testi: sonuç değişmedi</h2>
<p>Bir çalıştırma, iki denetleyici (ppo = dondurulmuş RL politikası, deterministik; reactive = elle yazılmış referans, RL değil), iş <code>{html.escape(pt['job_id'])}</code>, {pt['wall_s']} s duvar saati.</p>
<table><tr><th>Denetleyici</th><th>Önce (188f9cb)</th><th>Sonra (R-16 görünüm)</th></tr>{rows}</table>
{img(A / 'playtest_after/result.png', 'Oyun testi grafiği (sonra)')}
<h2>Hedef mantığı gerçek motorda</h2>
<p>Aynı oyun testinin <code>engine.log</code> dosyasından:</p><pre>{goal}</pre>
<p>Süre, kurucunun sahne uygulandıktan sonraki ilk karesinden ölçülür; açılış süresini içerir, denetleyicinin bölüm süresi değildir. Satır bir kez görünür, çünkü ikinci denetleyici aynı sahnede yeniden uygulama olmadan koştu.</p>
{('<h2>Görünür test karakteri (R-16)</h2><ul>' + char + '</ul>') if char else ''}
<h2>Sınırlar</h2>
<ul><li>Dünya başına bir görüntü ve bir oyun testi; bir insan oyun oturumu burada kaydedilmedi.</li>
<li>Dış halka arazi ile aynı çim malzemesini kullanır; oyun alanının kenarı yalnızca nesnelerden anlaşılır.</li>
<li>Yerleştirilen süs sayısı ölçülmedi (hedef: alan/40, en az 10, en çok 150).</li></ul>
</body></html>"""
(HERE / "RESULTS.html").write_text(page, encoding="utf-8")
print("RESULTS.html", len(page) // 1024, "KiB")
