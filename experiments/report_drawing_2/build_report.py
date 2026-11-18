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
<div class="flow"><span>Çizim</span><b>→</b><span>Gemma 4 12B<br><small>anlam + ölçü notu</small></span><b>+</b><span>CV<br><small>kesin geometri</small></span><b>+</b><span>SAM 3.1<br><small>karşılaştırma</small></span><b>→</b><span>Doğrulanmış sahne JSON</span><b>→</b><span>Kiro MCP dünyası</span><b>→</b><span>Unreal (C++)</span><b>→</b><span>RL test karakteri</span><b>→</b><span>Kiro düzeltir</span></div>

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

<h2>6. RL test karakteri çizilen kırmızı rotayı yürüdü</h2>
<p>Rota çizimdeki kırmızı çizgiden çıkarıldı ve hiç düzeltilmedi. Testler Kiro MCP aracı <code>run_playtest</code> ile gerçek Unreal CharacterMovement üzerinde koştu. Köprü başarısı yalnız kara → köprü → karşı kara sırası görülürse sayılıyor.</p>
<table><tr><th>Çizim</th><th>Kontrolcü</th><th>Sonuç</th><th>Oyun s</th><th>Zemin sırası</th><th>Köprüden geçti</th><th>Ort. sapma m</th></tr>{results_rows(res1,'Çizim 1')}{results_rows(res2,'Çizim 2')}</table>
<div class="grid">{fig(ROOT/'experiments/drawing_to_world/artifacts/playtest/result.png','Çizim 1: kaydedilen hareket',560)}{fig(A/'playtest/result.png','Çizim 2: kaydedilen hareket',560)}</div>

<h2>7. Kiro dünyayı bozdu, test etti, düzeltti</h2>
<p>Kiro agent'ı sohbetten MCP araçlarını çağırdı: nehri genişletti → iki karakter suya düştü → köprüyü uzattı → ikisi de geçti. Evin elle değiştirilen taş malzemesi her değişiklikte korundu.</p>
<table><tr><th>Adım</th><th>Kontrolcü</th><th>Sonuç</th><th>Zemin sırası</th></tr>{loop_rows}</table>
<div class="grid">{fig(ROOT/'experiments/mcp_bridge_loop/artifacts/2_wide_river.png','Nehir 22 m: köprüye ulaşamadan düştüler',560)}{fig(ROOT/'experiments/mcp_bridge_loop/artifacts/3_longer_bridge.png','Köprü 28 m: geçtiler',560)}</div>

<h2>8. Testler ve Kiro kullanımı</h2>
<ul><li>13 sahne dosyası sözleşmeye göre doğrulanıyor; 54 Python testi + 3 Unreal otomasyon testi geçiyor (<code>python scripts/kiro_checks.py</code>, <code>mvp.ps1 Test</code>).</li>
<li>Birim testi gerçek bir hata yakaladı: kırmızı rota köprüyü 1,2 m uzun ölçtürüyordu; düzeltildi. Çizim 2 ise eğik köprünün renginin sabit renk aralığının dışında kaldığını gösterdi; aralık genişletildi, iki çizim yeniden doğrulandı.</li>
<li>Kiro: 6 steering dosyası, 3 hook, 7 spec (requirements/design/tasks), MCP sunucusu <code>sketch-world</code> (9 araç).</li></ul>

<h2>9. Sıradaki</h2>
<ul><li>Perspektif / üçüncü şahıs kamera ve <code>capture_view</code> aracı (Kiro her değişiklikte 3D görüntü göstersin).</li>
<li>Kıvrımlı nehir ve orman çokgeni; çizimdeki ağaç konumları.</li><li>İkinci çizimden revizyon: kâğıtta nehri genişlet → RL düşer → Kiro düzeltir.</li>
<li>RL: zıplama aksiyonu, çizimden üretilen dünyalarda eğitim, daha zor rotalar.</li><li>SAM 3.1 köprü/yol için kutu sorgusu; gerçek el çizimi ve telefon fotoğrafı seti.</li></ul>
</html>"""
    (HERE / "RAPOR.html").write_text(page, encoding="utf-8")
    print("ok", round((HERE / "RAPOR.html").stat().st_size / 1e6, 2), "MB")


if __name__ == "__main__":
    main()
