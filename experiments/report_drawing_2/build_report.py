"""Offline Turkish status report with embedded images: python experiments/report_drawing_2/build_report.py"""
import base64
import html
import json
import math
from pathlib import Path

import cv2
import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
A = HERE / "artifacts"
J = lambda p: json.loads(Path(p).read_text(encoding="utf-8"))


def img64(path, max_w=None):
    path = Path(path)
    data = path.read_bytes()
    if max_w:
        im = cv2.imread(str(path))
        if im.shape[1] > max_w:
            im = cv2.resize(im, (max_w, int(im.shape[0] * max_w / im.shape[1])), interpolation=cv2.INTER_AREA)
        data = cv2.imencode(".jpg", im, [cv2.IMWRITE_JPEG_QUALITY, 86])[1].tobytes()
        return "data:image/jpeg;base64," + base64.b64encode(data).decode()
    return "data:image/png;base64," + base64.b64encode(data).decode()


def fig(path, cap, w=900):
    return f"<figure><img src='{img64(path, w)}'><figcaption>{cap}</figcaption></figure>"


def cv_overlay(scene, src, out):
    img = cv2.imread(str(src)); W, H = scene["world_size_m"]
    px = lambda p: (int(p[0] / W * img.shape[1]), int(p[1] / H * img.shape[0]))
    for e in scene["entities"]:
        if e["type"] == "terrain":
            continue
        if e["type"] == "road":
            cv2.polylines(img, [np.array([px(p) for p in e["path_m"]])], False, (0, 60, 140), 4); continue
        c = px(e["center_m"]); s = (e["size_m"][0] / W * img.shape[1], e["size_m"][1] / H * img.shape[0])
        cv2.polylines(img, [cv2.boxPoints(((c[0], c[1]), s, e.get("yaw_deg", 0))).astype(int)], True, (20, 20, 20), 3)
        cv2.putText(img, e["id"], (c[0] - 45, c[1] - 6), cv2.FONT_HERSHEY_SIMPLEX, .6, (0, 0, 0), 2)
    cv2.polylines(img, [np.array([px(p) for p in scene["route_m"]])], False, (255, 0, 255), 3)
    cv2.imwrite(str(out), img)


def gemma_overlay(parsed, src, out):
    img = cv2.imread(str(src)); h, w = img.shape[:2]
    for o in parsed.get("objects", []):
        b = o.get("bbox")
        if not b or len(b) != 4:
            continue
        x0, y0, x1, y1 = [int(v / 1000 * (w if i % 2 == 0 else h)) for i, v in enumerate(b)]
        cv2.rectangle(img, (x0, y0), (x1, y1), (0, 140, 255), 3)
        cv2.putText(img, o.get("type", "?"), (x0 + 4, y0 + 22), cv2.FONT_HERSHEY_SIMPLEX, .7, (0, 90, 200), 2)
    cv2.imwrite(str(out), img)


def results_rows(res, label):
    out = ""
    for r in res["results"]:
        kind = "PPO (öğrenilmiş politika)" if r["controller"] == "ppo" else "Referans kontrolcü (elle yazılmış)"
        cross = "evet" if any(c["crossed"] for c in r["bridge_crossings"]) else "hayır"
        out += (f"<tr><td>{label}</td><td>{kind}</td><td class='{r['result']}'>{r['result']}</td><td>{r['simulation_s']:.1f}</td>"
                f"<td>{' → '.join(r['floor_sequence'])}</td><td>{cross}</td><td>{r['mean_deviation_m']:.2f}</td></tr>")
    return out


def main():
    scene2, rep2, truth = J(A / "scene.json"), J(A / "report.json"), J(A / "truth.json")
    parsed = J(A / "gemma.parsed.json"); sam = J(A / "sam.raw.json")
    cv_overlay(scene2, A / "drawing.png", A / "cv_overlay.png")
    gemma_overlay(parsed, A / "drawing.png", A / "gemma_overlay.png")
    W, H = scene2["world_size_m"]; sx, sy = W / 1000, H / 750
    e = {x["id"]: x for x in scene2["entities"]}
    b = e["bridge_1"]; tb = truth["bridge"]
    rows = [
        ("Ölçü notu", "WORLD: 60 m x 40 m", html.escape(parsed.get("dimension_text", "")), "Gemma okudu"),
        ("Köprü merkezi (m)", f"{tb['center_px'][0]*sx:.2f}, {tb['center_px'][1]*sy:.2f}", f"{b['center_m'][0]:.2f}, {b['center_m'][1]:.2f}", "CV"),
        ("Köprü uzunluğu (m)", f"{tb['length_px']*sx:.2f}", f"{b['size_m'][0]:.2f}", "CV"),
        ("Köprü açısı (°)", f"{tb['yaw_deg']}", f"{b.get('yaw_deg', 0):.2f}", "CV"),
        ("Nehir genişliği (m)", f"{truth['river']['width_px']*sx:.2f}", f"{e['river_1']['size_m'][0]:.2f}", "CV, düz yaklaşım"),
        ("Rota uzunluğu (m)", f"{sum(math.dist((a[0]*sx,a[1]*sy),(c[0]*sx,c[1]*sy)) for a,c in zip(truth['route_px'],truth['route_px'][1:])):.2f}", f"{rep2['route']['length_m']:.2f}", "CV"),
        ("Nesne türleri", "nehir, köprü, 2 ev, orman, yol", ", ".join(parsed and [o.get('type') for o in parsed['objects']]), "Gemma"),
    ]
    truth_table = "".join(f"<tr><td>{a}</td><td>{b_}</td><td>{c}</td><td>{d}</td></tr>" for a, b_, c, d in rows)
    sam_rows = "".join(f"<tr><td><code>{p}</code></td><td>{v['count']}</td><td>{', '.join(map(str, v['scores'])) or '–'}</td></tr>" for p, v in sam["results"].items())
    res1, res2 = J(ROOT / "experiments/drawing_to_world/artifacts/playtest/result.json"), J(A / "playtest/result.json")
    mcp = J(ROOT / "experiments/mcp_bridge_loop/artifacts/summary.json")
    loop_rows = ""
    labels = {"1_baseline": "Başlangıç: nehir 12 m, köprü 18 m", "2_wide_river": "Kiro nehri 22 m yaptı", "3_longer_bridge": "Kiro köprüyü 28 m yaptı"}
    for k, rs in mcp["playtests"].items():
        for r in rs:
            loop_rows += f"<tr><td>{labels[k]}</td><td>{'PPO' if r['controller']=='ppo' else 'Referans'}</td><td class='{r['result']}'>{r['result']}</td><td>{' → '.join(r['floor_sequence'])}</td></tr>"
    V = ROOT / "experiments/rl_video/artifacts"
    vids = [("drawing3_ppo", "Çizim 3 (lejantlı): rota boyunca köprüden geçiş"), ("revb_r2_wide_river", "Çizim B: nehir genişledi, köprü kısa kaldı → düştü"),
            ("revb_r3_bridge_fixed", "Kiro köprüyü 24,5 m'ye uzattı → geçti")]
    video_rows, video_figs = "", ""
    for lab, cap in vids:
        r = J(V / lab / "record.json")
        video_rows += (f"<tr><td>{cap}</td><td><code>{r['world']}</code> r{r['revision']}</td><td class='{r['result']}'>{r['result']}</td>"
                       f"<td>{r['simulation_s']} s, {r['frames']} kare</td></tr>")
        mp4 = base64.b64encode((V / lab / f"{lab}.mp4").read_bytes()).decode()
        video_figs += (f"<figure><video controls muted loop playsinline style='width:100%;border-radius:6px' poster='{img64(V / lab / f'{lab}_sheet.jpg', 560)}' "
                       f"src='data:video/mp4;base64,{mp4}'></video><figcaption>{cap} ({r['result']})</figcaption></figure>")
    gemma_json = json.dumps({k: parsed[k] for k in ("world_size_m", "dimension_text", "description") if k in parsed} |
                            {"objects": [{k: o.get(k) for k in ("type", "bbox", "material_key", "description")} for o in parsed["objects"]]}, indent=1, ensure_ascii=False)
    scene_json = json.dumps(scene2, indent=1, ensure_ascii=False)
    css = """body{font:16px/1.5 system-ui,Segoe UI;max-width:1150px;margin:28px auto;padding:0 18px;color:#1c2a31}
h1{margin-bottom:4px}h2{margin-top:38px;border-bottom:2px solid #d9e3e8;padding-bottom:4px}
.flow{display:flex;flex-wrap:wrap;gap:6px;align-items:center;margin:14px 0}.flow span{background:#eef4f7;border:1px solid #c9d7de;border-radius:8px;padding:6px 10px}
.flow b{color:#7a8b93}.grid{display:grid;grid-template-columns:1fr 1fr;gap:14px}figure{margin:0}img{width:100%;border:1px solid #cfd8dc;border-radius:6px}
figcaption{font-size:14px;color:#52646c;margin-top:4px}table{border-collapse:collapse;width:100%;margin:10px 0}td,th{border:1px solid #cfd8dc;padding:6px 8px;text-align:left;vertical-align:top}
th{background:#eef4f7}.success{color:#1b7a3a;font-weight:600}.fall{color:#b3261e;font-weight:600}.timeout{color:#a86400;font-weight:600}
details{margin:8px 0}pre{background:#f6f8f9;border:1px solid #dfe6e9;padding:10px;max-height:380px;overflow:auto;font-size:12.5px}
.note{background:#fff8e1;border-left:4px solid #e0a800;padding:8px 12px}"""
    page = f"""<!doctype html><html lang="tr"><meta charset="utf-8"><title>Sketch World — çizimden oynanabilir dünya</title><style>{css}</style>
<h1>Sketch World: çizimden oynanabilir Unreal dünyası</h1><p>18 Kasım 2026 · Her şey bu rapor için gerçekten çalıştırıldı. İki örnek çizim, yerel modeller, gerçek Unreal fiziği.</p>
{fig(A/"frankenstein.png","Her organ projenin gerçek bir parçası: beyin görsel modeller, gözler CV, kalp Unreal, gövde RL, kollar Kiro MCP, cıvatalar Kiro steering/hook/spec, bacaklar sahne sözleşmesi.",1100)}
<div class="flow"><span>Çizim</span><b>→</b><span>Gemma 4 12B<br><small>anlam + ölçü notu</small></span><b>+</b><span>CV<br><small>kesin geometri</small></span><b>+</b><span>SAM 3.1<br><small>karşılaştırma</small></span><b>→</b><span>Doğrulanmış sahne JSON</span><b>→</b><span>Kiro MCP dünyası</span><b>→</b><span>Unreal (C++)</span><b>→</b><span>RL test karakteri</span><b>→</b><span>Kiro düzeltir</span></div>

<div style="background:#eef8f1;border:2px solid #3fa66a;border-radius:10px;padding:14px 18px;margin:18px 0">
<h2 style="margin-top:0;border:0">En önemli sonuç: çizimden geometri doğruluğu 0,53 → 0,95</h2>
{fig(ROOT/"experiments/hybrid_geometry/artifacts/iou_chart.png","Çizim 2'de gerçek kutulara göre ortalama IoU (1 = tam örtüşme). Her yöntem 1 koşu.",1000)}
<table><tr><th>Yöntem</th><th>Ortalama IoU</th></tr>
<tr><td>Gemma, eski prompt</td><td>0,53</td></tr>
<tr><td>Gemma + koordinat ızgarası + yapılandırılmış çıktı (köprü uçları, yol orta çizgisi)</td><td>0,67</td></tr>
<tr><td>Yalnız renk tabanlı CV</td><td>0,83</td></tr>
<tr><td><b>Hibrit: SAM 3.1 taslak → Gemma denetler → eksikte SAM kutu sorgusu</b></td><td><b>0,95</b></td></tr></table>
<p>Fikir: Gemma koordinat yazmakta orta, anlamakta çok iyi. SAM sınır çizmekte çok iyi, ama bazı nesneleri (köprü, yol) adıyla bulamıyor. Hibritte SAM ve CV aday maskeleri çıkarır, Gemma her maskeyi onaylar/reddeder ve eksik nesneyi gösterir, SAM o bölgeyi kesin maskeye çevirir. Geometri her zaman maskeden gelir.</p></div>
<h2>1. Girdi çizimleri</h2>
<div class="grid">{fig(ROOT/'experiments/combined_scene_route/artifacts/rectified.png','Çizim 1: image generation ile üretilmiş kroki (50 × 30 m). Harita köşeleri elle işaretlendi.',560)}
{fig(A/'drawing.png','Çizim 2: bu rapor için kodla çizdim (60 × 40 m). Eğik köprü, kıvrımlı yol, 2 ev. Gerçek konumlar ayrı dosyada saklı, modele verilmedi.',560)}</div>

<h2>2. Gemma 4 12B ne döndü? (çizim 2)</h2>
<p>Modele yalnız görsel ve talimat verildi. Ölçü notunu doğru okudu, 6 nesne türünü doğru adlandırdı. Kutuları ise kaba: geometri için kullanılmıyor. {rep2['gemma']['wall_s']} s (model yükleme {rep2['gemma']['load_s']} s dahil), sonra bellekten boşaltıldı. İlk iki denemede model düşünmeye fazla token harcayıp cevabı yarıda kesti; ayarlar önceki deneyle eşitlenince düzeldi (ham kayıtlar saklı).</p>
<div class="grid">{fig(A/'gemma_overlay.png','Gemma kutuları (turuncu)',560)}<details open><summary>Gemma JSON (kısaltılmış; tam ham kayıt artifacts/gemma.raw.json)</summary><pre>{html.escape(gemma_json)}</pre></details></div>

<h2>3. SAM 3.1 nerede kullanıldı?</h2>
<p>SAM 3.1 yerelde (D:, RTX 5070 Ti) metin sorgusuyla maske çıkarıyor. Şu an <b>karşılaştırma için</b> kullanılıyor; Unreal'a giden geometri CV'den geliyor. Çizim 2'de 2 evi çatısıyla, 4 ağacı tek tek ve orman alanını, nehri ise köprünün kestiği yerden ayrı olarak buldu. Köprü ve yolu hiçbir kelimeyle bulamadı; bu yüzden geometri CV'den geliyor. Model yükleme {sam['model_load_s']} s, sorgu başına ~0,2 s.</p>
<div class="grid">{fig(A/'sam_overlay.png','SAM 3.1 maskeleri: mor = 2 ev (çatı dahil), kırmızı = 4 ağaç + bütün orman alanı, siyah kontur = nehir (köprünün altını ayrı bıraktı)',560)}<div><table><tr><th>Sorgu</th><th>Bulunan</th><th>Skorlar (≥ 0,5)</th></tr>{sam_rows}</table></div></div>

<h2>4. CV ile çıkarılan geometri ve doğruluk (çizim 2)</h2>
<div class="grid">{fig(A/'cv_overlay.png','CV sonucu çizimin üzerinde: kutular, yol orta çizgisi (kahverengi), rota (pembe)',560)}
<div><table><tr><th>Ölçüm</th><th>Gerçek</th><th>Sistem</th><th>Kaynak</th></tr>{truth_table}</table>
<p class="note">Evin konumu ön görünüş simgesinden (çatı dahil kutu) alınıyor; yükseklik uygulamanın varsayılanı 3 m. Dalgalı nehir düz kutuyla temsil ediliyor. CV süresi {rep2['cv_seconds']} s.</p></div></div>
<details><summary>Unreal'a giden sahne JSON'u (çizim 2)</summary><pre>{html.escape(scene_json)}</pre></details>

<h2>5. Unreal'da üretilen dünya</h2>
<p>Aynı JSON gerçek Unreal C++ actor'larına dönüştü: iki kıyı, çarpışmasız su, ahşap köprü (eğik), çatılı evler, ağaçları tohumla dikilmiş orman ve yol. Görüntüler motorun kendi ekran görüntüsü.</p>
<div class="grid">{fig(ROOT/'experiments/drawing_to_world/artifacts/unreal/baseline_unreal.png','Çizim 1 → Unreal',560)}{fig(A/'unreal/baseline_unreal.png','Çizim 2 → Unreal (köprü 10° eğik)',560)}</div>

<p>Yeni: perspektif kamera, gökyüzü ışığı, koyu yeşil yapraklar ve köprü korkulukları (korkuluklar yalnız görsel; yürüme fiziği aynı).</p>
{fig(ROOT/"experiments/hybrid_geometry/artifacts/unreal_perspective/baseline_unreal.png","Hibrit sahne → Unreal, perspektif görünüm (motorun kendi görüntüsü)",1000)}
<h2>6. RL test karakteri çizilen kırmızı rotayı yürüdü</h2>
<p>Rota çizimdeki kırmızı çizgiden çıkarıldı ve hiç düzeltilmedi. Testler Kiro MCP aracı <code>run_playtest</code> ile gerçek Unreal CharacterMovement üzerinde koştu. Köprü başarısı yalnız kara → köprü → karşı kara sırası görülürse sayılıyor.</p>
<table><tr><th>Çizim</th><th>Kontrolcü</th><th>Sonuç</th><th>Oyun s</th><th>Zemin sırası</th><th>Köprüden geçti</th><th>Ort. sapma m</th></tr>{results_rows(res1,'Çizim 1')}{results_rows(res2,'Çizim 2')}</table>
<div class="grid">{fig(ROOT/'experiments/drawing_to_world/artifacts/playtest/result.png','Çizim 1: kaydedilen hareket',560)}{fig(A/'playtest/result.png','Çizim 2: kaydedilen hareket',560)}</div>

<h2>7. Kiro dünyayı bozdu, test etti, düzeltti</h2>
<p>Kiro agent'ı sohbetten MCP araçlarını çağırdı: nehri genişletti → iki karakter suya düştü → köprüyü uzattı → ikisi de geçti. Evin elle değiştirilen taş malzemesi her değişiklikte korundu.</p>
<table><tr><th>Adım</th><th>Kontrolcü</th><th>Sonuç</th><th>Zemin sırası</th></tr>{loop_rows}</table>
<div class="grid">{fig(ROOT/'experiments/mcp_bridge_loop/artifacts/2_wide_river.png','Nehir 22 m: köprüye ulaşamadan düştüler',560)}{fig(ROOT/'experiments/mcp_bridge_loop/artifacts/3_longer_bridge.png','Köprü 28 m: geçtiler',560)}</div>

<h2>7b. Kâğıtta değiştir → dünya güncellensin → RL bulsun → Kiro düzeltsin</h2>
<p>Aynı çizimin ikinci sürümünde nehri kâğıtta genişlettim (köprü aynı). Sistem iki çizimi karşılaştırdı: nesneler ada göre değil tür + en yakın merkezle eşlendi, eski kimlikler korundu, 0,35 m altı kaymalar değişiklik sayılmadı. Sonuç tek bir yama: <b>yalnız nehir 6,78 → 18,72 m</b>; köprü, 2 ev, orman, yol değişmedi. Evin elle verilen taş malzemesi tüm adımlarda korundu.</p>
<table><tr><th>Adım</th><th>PPO</th><th>Referans</th></tr>
<tr><td>Çizim A (nehir 6,78 m, köprü 13,54 m)</td><td class="success">geçti</td><td class="success">geçti</td></tr>
<tr><td>Çizim B yaması (nehir 18,72 m)</td><td class="fall">düştü (x = 18,7 m)</td><td class="fall">düştü</td></tr>
<tr><td>Köprü 24,5 m'ye uzatıldı</td><td class="success">geçti</td><td class="success">geçti</td></tr></table>
<div class="grid">{fig(A/"drawing_b.png","Çizim B: nehir kâğıtta genişletildi",560)}{fig(A/"revision_b/2_drawing_b_wide_river.png","Çizim B → gerçek Unreal: iki karakter de köprüye ulaşamadan düştü",560)}</div>
<p class="note">Ara deneme: nehir 13,98 m iken (köprü 13,54 m, 2D ön kontrol "ulaşmıyor" dedi) iki karakter de yine geçti; kenarda kalan ~0,2 m'lik boşluğu kapsül fiziği aştı. 2D ön kontrolün neden yetmediğini, fizik testinin neden gerektiğini gösteriyor. Kayıtlar <code>artifacts/revision_b_river_13_98m/</code>. Revizyon çalışması ayrıca gerçek bir hata buldu: kısa kalan köprü "köprü değil" sayılıp siliniyordu; düzeltildi ve test eklendi.</p>
<h2>7c. RL test karakteri zıplamayı öğrendi</h2>
<p>Unreal'a zıplama aksiyonu eklendi; köprüleri ortasından boşluklu dünyalar üretildi. Her deney için 30 dünyalık yeni test seti eğitimden önce kilitlendi (her dünya/kontrolcü bir koşu).</p>
<table><tr><th>Kilitli 30 dünya</th><th>Yürüyen PPO</th><th>PPO + zıplama (gösterimsiz)</th><th>Taklit (BC)</th><th>BC + PPO</th><th>Referans (yürür)</th><th>Referans (zıplar, elle yazılmış)</th></tr>
<tr><td>10 normal köprü</td><td>9/10</td><td>10/10</td><td>10/10</td><td>10/10</td><td>10/10</td><td>10/10</td></tr>
<tr><td>15 boşluk 1,0–2,4 m</td><td>3/15</td><td>5/15</td><td class="success">15/15</td><td class="success">15/15</td><td>5/15</td><td>15/15</td></tr>
<tr><td>5 geniş boşluk 3,6–5,0 m</td><td>0/5</td><td>0/5</td><td>0/5</td><td>0/5</td><td>0/5</td><td>0/5</td></tr></table>
<p>Yalnız PPO, 393.216 adımda bile hiç zıplamadı (ödül seyrek, zıplama tam kenarda olmalı). Elle yazılmış zıplayan kontrolcünün 240 gösteriminden taklitle öğrenen politika boşlukların 15/15'ini zıplayarak geçti. Ardından PPO ince ayarı test sonucunu değiştirmedi; öğrenilmiş politika referansla aynı, onu geçmiyor. Geniş boşlukları hiçbir karakter geçemedi: tasarımcıya raporlanması gereken durum tam olarak bu.</p>
<h2>7d. RL test karakteri videoda: gerçek Unreal, takip kamerası</h2>
<p>Playtest'lerdeki aynı donmuş PPO politikası ve aynı 1/30 s fizik adımı; yalnız render açık ve kamera karakterin arkasında. Her video tek koşu (seed 0); sonuçlar aynı revizyonların headless playtest sonuçlarıyla aynı.</p>
<table><tr><th>Video</th><th>Dünya / revizyon</th><th>Sonuç</th><th>Simülasyon</th></tr>{video_rows}</table>
<div class="grid">{video_figs}</div>
<p class="note">Render açıkken UE 5.8.4 19 Kasım'daki 10 render koşusunun 2'sinde RenderGraph assertion (<code>RenderGraphDefinitions.h:360</code>) ile çöktü; nedeni bilinmiyor, headless koşularda görülmedi. Kayıt aracı çökmeyi saklayıp aynı koşuyu tekrarlıyor. Ayrıntı: <code>experiments/rl_video/README.md</code>.</p>
<h2>8. Testler ve Kiro kullanımı</h2>
<ul><li>Repo'daki 16 sahne dosyası sözleşmeye göre doğrulanıyor; 67 Python testi + 3 Unreal otomasyon testi geçiyor (<code>python scripts/kiro_checks.py</code>, <code>mvp.ps1 Test</code>).</li>
<li>Birim testi gerçek bir hata yakaladı: kırmızı rota köprüyü 1,2 m uzun ölçtürüyordu; düzeltildi. Çizim 2 ise eğik köprünün renginin sabit renk aralığının dışında kaldığını gösterdi; aralık genişletildi, iki çizim yeniden doğrulandı.</li>
<li>Kiro: 6 steering dosyası, 3 hook, 7 spec (requirements/design/tasks), MCP sunucusu <code>sketch-world</code> (9 araç).</li></ul>

<h2>8b. Gemma daha doğru nasıl olur? Ölçtük, hibrit yöntemi kurduk</h2>
<p>Çizim 2'de gerçek kutularla karşılaştırma (IoU, 1 = tam örtüşme; her yöntem bir kez çalıştı):</p>
<table><tr><th>Yöntem</th><th>Ortalama IoU</th><th>Köprü</th><th>Yol</th><th>Evler</th><th>Orman</th><th>Nehir</th></tr>
<tr><td>Gemma, eski prompt</td><td>0,53</td><td>0,35</td><td>0,00</td><td>0,81 / 0,48</td><td>0,57</td><td>0,93</td></tr>
<tr><td>Gemma + koordinat ızgarası + yapılandırılmış çıktı</td><td>0,67</td><td>0,62</td><td>0,68</td><td>0,63 / 0,52</td><td>0,73</td><td>0,86</td></tr>
<tr><td>Yalnız CV (renk)</td><td>0,83</td><td>0,91</td><td>0,88</td><td>0,74 / 0,74</td><td>0,95</td><td>0,77</td></tr>
<tr><td><b>Hibrit: SAM 3.1 taslak → Gemma denetler → eksikte SAM kutu sorgusu</b></td><td><b>0,95</b></td><td>0,88</td><td>0,99</td><td>0,97 / 0,98</td><td>0,92</td><td>0,98</td></tr></table>
<p>Gemma koordinat yazmıyor; numaralı maskeleri onaylıyor/reddediyor ve eksik nesneyi gösteriyor (bu çizimde orman alanını eksik buldu, SAM kutu sorgusuyla 0,945 skorla tamamladı). Ağaçlar artık çizildikleri yerde: 4 ağaç maskesinin merkezleri Unreal'a gitti. Hibrit sahne gerçek Unreal'da yüklendi; PPO ve referans kontrolcü kırmızı rotada köprüden geçti (birer koşu).</p>
<div class="grid">{fig(ROOT/"experiments/hybrid_geometry/artifacts/hybrid_overlay.png","Hibrit maskeler (+ = çizilen ağacın Unreal'daki yeri)",560)}{fig(ROOT/"experiments/hybrid_geometry/artifacts/unreal/baseline_unreal.png","Hibrit sahne → Unreal: 4 ağaç çizildiği yerde",560)}</div>
<p class="note">SAM 3.1 yüklenirken görülen "4 eksik ağırlık" uyarısı zararsız: görsel model 4 seviyeli bir boyun kuruyor (ölçek 4, 2, 1, 0,5) ve son seviyeyi (<code>convs.3</code>, 0,5×) <code>scalp=1</code> ile hiç kullanmıyor; SAM 3.1 checkpoint'inde bu seviye zaten yok. Doğrulama: bu ağırlıkları rastgele bozup aynı sorguları çalıştırdık; ev, ağaç ve nehir maskelerinde 0 piksel ve 0 skor farkı çıktı (<code>experiments/hybrid_geometry/artifacts/missing_keys_check.json</code>). Tek kodla çizilmiş görselde ölçüldü; gerçek el çizimlerinde ayrıca ölçülecek.</p>

<h2>9. Hâlâ kötü olanlar ve nasıl düzelteceğiz</h2>
<table><tr><th>#</th><th>Sorun</th><th>Neden önemli</th><th>Düzeltme</th></tr>
<tr><td>1 ◐</td><td>Unreal görüntüsü — perspektif kamera, gökyüzü, yaprak rengi, korkuluk eklendi; hazır modeller hâlâ yok</td><td>Videoda ilk izlenim; jüri "oyun dünyası" görmeli</td><td>Ücretsiz/kullanım hakkı açık ağaç, ev, köprü modelleri ve materyaller; perspektif + üçüncü şahıs kamera; <code>capture_view</code> MCP aracı</td></tr>
<tr><td>2</td><td>Dalgalı nehir düz kutu (en fazla 1,43 m sapma)</td><td>Kıvrımlı nehirde köprü/kıyı yanlış yere düşer</td><td>Şema v3: nehir orta çizgisi + satır satır genişlik; Unreal'da parçalı su ve kıyı kesimi</td></tr>
<tr><td>3 ✓</td><td>Ağaçlar çizildikleri yerde değildi — <b>hibritle düzeldi</b></td><td>"Çizdiğim gibi" hissi zayıflar</td><td>SAM'in tek tek bulduğu ağaç maskelerinden <code>tree_points_m</code></td></tr>
<tr><td>4 ◐</td><td>Renk tabanlı CV kırılgan — hibrit eklendi, köprü/yol adayı hâlâ CV (çizim 2'de köprü rengi aralık dışındaydı)</td><td>Farklı kalem/kâğıt/ışıkta nesne kaybolur</td><td>Ev, ağaç, nehir için SAM maskesi; köprü/yol için CV; renk aralığını Gemma'nın verdiği renk + k-means ile çizime göre ayarlamak; kullanıcı düzeltme ekranı</td></tr>
<tr><td>5</td><td>Gerçek el çizimi ve telefon fotoğrafı yok; çizim 1'de köşeler elle işaretlendi</td><td>Ürünün asıl vaadi kâğıttan dünya</td><td>Senin çizeceğin 5–10 kâğıt + telefon fotoğrafı; otomatik çerçeve bulmayı bu sette düzeltmek</td></tr>
<tr><td>6 ◐</td><td>RL: zıplama + boşluklu köprü eklendi, taklitle 15/15 (bölüm 7c); RL katkısı henüz taklitin üstüne çıkmadı. Rastgele çizim dünyalarında eğitim yapıldı (131.072 adım); kilitli 33 dünyada eski PPO = yeni PPO = referans (25/25 çözülebilir) → dünyalar fazla kolay. Sıradaki: zıplama + boşluklu köprü. Önceki durum: rotalar kolay; saklı engellerde 20/50, referans kontrolcü 50/50; zıplama yok</td><td>RL'nin değerini göstermemiz lazım</td><td>Rastgele üretilen çizim dünyalarında eğitim (müfredat), zıplama aksiyonu ve boşluklu köprüler; yeni saklı test seti; RL'yi "dünyayı gerçek fizikte deneyen test oyuncusu" olarak öne çıkarmak</td></tr>
<tr><td>7 ✓</td><td>İkinci çizimden revizyon — <b>bağlandı</b> (bölüm 7b)</td><td>"Çizerek geliştir" döngüsünün kalbi</td><td>İki çizimde nesne eşleştirme (tür + konum + şekil) → <code>apply_scene_patch</code>; nehir genişlerse RL düşer, Kiro düzeltir</td></tr>
<tr><td>8</td><td>Köprü ön kontrolü açıyı yok sayıyor; ev yüksekliği varsayılan</td><td>Eğik köprüde yanlış uyarı</td><td>Döndürülmüş geometriyle kontrol; yükseklik notu varsa okumak</td></tr>
<tr><td>9</td><td>Tek bir kullanıcı ekranı yok (Route Lab ayrı)</td><td>Demo ve jüri denemesi</td><td>Yükle → yorumu onayla → dünya → Kiro sohbeti → test tek akışta; Windows kurulum ve video</td></tr>
<tr><td>10 ✓</td><td>Property-based testler eklendi: 4 özellik × 60 rastgele örnek (idempotent yama, elle düzenleme korunur, reddedilen yama atomik, undo)</td><td>Kiro'nun doğruluk özelliğini göstermek</td><td>Rastgele sahnelerle "tekrar yama kopya üretmez" ve "elle düzenleme kaybolmaz" özellik testleri</td></tr></table>
<p><b>Önerilen sıra:</b> 1 → 7 → 6 → 4 → 2/3 → 5 → 9 → 10. Önce videoda görünen kalite ve revizyon döngüsü, sonra RL ve sağlamlık.</p></html>"""
    (HERE / "RAPOR.html").write_text(page, encoding="utf-8")
    print("ok", round((HERE / "RAPOR.html").stat().st_size / 1e6, 2), "MB")


if __name__ == "__main__":
    main()
