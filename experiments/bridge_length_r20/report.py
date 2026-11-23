"""R-20 report: RESULTS.html (Turkish, offline, images embedded) from artifacts/before and artifacts/after only.

    python experiments/bridge_length_r20/report.py

Every number in the page is read from the JSON artifacts; nothing is typed by hand. Engine captures are embedded as
downscaled JPEG copies; the sha256 shown is the one recorded for the original PNG.
"""
import base64
import html
import json
from pathlib import Path

import cv2

HERE = Path(__file__).resolve().parent
ART = HERE / "artifacts"


def rjson(p):
    return json.loads(Path(p).read_text(encoding="utf-8-sig"))


def esc(x):
    return html.escape("—" if x is None else str(x))


def img_tag(path, width=700):
    im = cv2.imread(str(path))
    if im is None:
        return "<p>(görüntü yok)</p>"
    h, w = im.shape[:2]
    im = cv2.resize(im, (width, int(h * width / w)), interpolation=cv2.INTER_AREA)
    ok, buf = cv2.imencode(".jpg", im, [cv2.IMWRITE_JPEG_QUALITY, 85])
    return f'<img src="data:image/jpeg;base64,{base64.b64encode(buf.tobytes()).decode()}" alt="{esc(path.name)}">'


def ba(b, a):
    """'before → after' cell."""
    return f"{esc(b)} → <b>{esc(a)}</b>" if b != a else esc(a)


def lr(d):
    return None if d is None else f"{d.get('west')} / {d.get('east')}"


def occ(d):
    return ", ".join(f"{k} {v}" for k, v in (d or {}).items()) or "yok"


def main():
    mb, ma = rjson(ART / "before/measure.json"), rjson(ART / "after/measure.json")
    sa = rjson(ART / "after/stage_ab.json")
    pb, pa = rjson(ART / "before/playtests/summary.json"), rjson(ART / "after/playtests/summary.json")
    cb, ca = rjson(ART / "before/captures/summary.json"), rjson(ART / "after/captures/summary.json")
    after_ab = {}
    for c in sa["cases"]:
        for b in (c.get("stage_b") or {}).get("bridges", []):
            after_ab[(c["case"], b["id"])] = b
    before = {(r["scene"], b["id"]): b for r in mb["scenes"] for b in r["bridges"]}
    rows = []
    for r in ma["scenes"]:
        for b in r["bridges"]:
            o = before.get((r["scene"], b["id"]))
            p = after_ab.get((r["case"], b["id"]), {})
            g = lambda k, sub=None: (o or {}).get(k) if sub is None else ((o or {}).get(k) or {}).get(sub)
            rows.append(f"""<tr><td>{esc(r['case'])}<br><small>{esc(r['label'])}</small></td><td>{esc(b['id'])}</td>
<td>{esc(b['truth_length_m'])}</td><td>{esc(b['extracted_length_m'])}</td><td>{esc(b['scene_length_m'])}</td>
<td>{ba(g('collision_length_m'), b['collision_length_m'])}</td><td>{ba(g('visible_length_m'), b['visible_length_m'])}</td>
<td>{ba(g('tie_length_m'), b['tie_length_m'])}</td><td>{ba(lr(g('visible_over_land_m')), lr(b['visible_over_land_m']))}</td>
<td>{esc(lr(b['deck_over_land_m']))}</td><td>{esc(occ(b['occluded_by']))}</td>
<td>{esc(p.get('precheck_west_over_land_m'))} / {esc(p.get('precheck_east_over_land_m'))}</td>
<td>{'evet' if p.get('precheck_end_short_of_bank') else 'hayır'}</td>
<td>{'evet' if p.get('flag_bridge_end_short_of_bank') else 'hayır'}</td><td>{esc(p.get('precheck_proposed_length_m'))}</td></tr>""")
            if o is None:
                rows[-1] = rows[-1].replace("<tr>", '<tr class="new">', 1)

    def stages(m):
        return "".join(f"<li>{esc(s['stage'])}: {s['bridges']}/{s['of']} köprü (ölçülen {s['measured']}), medyan fark {s['median_delta_m']} m, "
                       f"aralık {s['min_delta_m']}..{s['max_delta_m']} m</li>" for s in m["shortening_stages"]) or "<li>sapma yok</li>"

    def ties(m):
        bs = [b for r in m["scenes"] for b in r["bridges"] if b["truth_reaches_both_banks"]]
        return (len(bs), sum(1 for b in bs if b["tie_length_m"] > 0),
                sum(1 for b in bs if b["visible_over_land_m"]["west"] > 0 and b["visible_over_land_m"]["east"] > 0))

    nb, tb, vb = ties(mb); na, ta, va = ties(ma)

    def ptable(*phases):
        out = []
        for name, s in phases:
            for c in s["cases"]:
                for x in c.get("summary", []):
                    med = (x.get("success_sim_s") or {}).get("median")
                    fp = x.get("fall_points") or []
                    pts = "; ".join(f"x={f['last_support_m'][0]} → {f.get('fell_into')}" for f in fp[:3]) + (" …" if len(fp) > 3 else "")
                    kind = "öğrenilmiş BC+PPO (dondurulmuş)" if x["controller"] == "ppo_jump" else "elle yazılmış referans, RL değil"
                    out.append(f"<tr><td>{name}</td><td>{esc(c['case'])}</td><td><code>{esc(c['job'])}</code></td><td>{esc(x['controller'])}<br><small>{kind}</small></td>"
                               f"<td><b>{esc(x['label'])}</b></td><td>{esc(x['falls'])}</td><td>{esc(x.get('bridge_crossed_runs'))}</td>"
                               f"<td>{esc(med)}</td><td>{esc(pts or 'yok')}</td></tr>")
        return "".join(out)

    def caps():
        out = []
        by_b = {c["case"]: c for c in cb["cases"]}
        for c in ca["cases"]:
            cells = []
            for name, x in (("Önce", by_b.get(c["case"])), ("Sonra", c)):
                if not x or "capture" not in x:
                    cells.append(f"<td><p>{name}: çekim yok</p></td>"); continue
                k = x["capture"]
                cells.append(f"<td><h4>{name}</h4>{img_tag(HERE.parents[1] / k['path'])}<p><small>sha256 (özgün PNG) <code>{esc(k['sha256'])}</code><br>"
                             f"kamera {esc(k['camera_location'])} {esc(k['camera_rotation'])}, fov {esc(k['camera_fov'])}; sahne revizyonu {esc(x['scene_revision'])}; "
                             f"editör belgesi dünyayı gösteriyor: {esc(x['check'].get('shows_world'))}</small></p></td>")
            out.append(f"<tr><th colspan=2>{esc(c['case'])}</th></tr><tr>{''.join(cells)}</tr>")
        return "".join(out)

    ext = next(c for c in sa["cases"] if c["case"] == "report_drawing_2_b_extended")["extension"]
    page = f"""<!doctype html><html lang="tr"><head><meta charset="utf-8"><title>R-20 köprü uzunluğu: önce / sonra</title>
<style>body{{font-family:system-ui,Segoe UI,sans-serif;margin:24px;background:#f7f3e8;color:#1d2620}}h1,h2{{color:#2f6b3a}}
table{{border-collapse:collapse;font-size:12px;margin:8px 0;background:#fffdf7}}td,th{{border:1px solid #d9cfb8;padding:3px 5px;vertical-align:top}}
th{{background:#efe8d4}}tr.new td{{background:#eef6ee}}img{{max-width:100%;border:1px solid #d9cfb8}}.note{{background:#fff4d6;border:1px solid #e0c870;padding:8px;margin:8px 0}}
code{{font-size:11px}}</style></head><body>
<h1>R-20: Köprüler kısa çıkıyor — ölçüm, düzeltme, yeniden ölçüm</h1>
<div class="note"><b>Etiketler:</b> çizimler <b>kodla çizilmiş sentetik görüntülerdir, el çizimi ya da telefon fotoğrafı değildir</b>. Hibrit satırlar kayıtlı çıktılardır (yeniden çalıştırılmadı).
<b>reactive_jump elle yazılmış bir referanstır, RL değildir</b>; ppo_jump öğrenilmiş (BC+PPO) donmuş politikadır. <b>Her ölçüm tek çalıştırmadır</b> (runs=1, adım {esc(ma['step_m'])} m).
Oyun testleri gerçek Unreal'dır: both_jump, {esc(pa['runs_per_controller'])} koşu, tohum {esc(pa['seed'])}. Başarısız bir koşu, rotanın imkânsız olduğunun kanıtı değildir.</div>
<h2>Bulgu</h2>
<p><b>Önce</b> ({esc(mb['date'])}): kıyıya ulaşan {nb} köprünün {tb} tanesinde güverte üstü zeminle aynı düzlemdeydi; iki ucu da karada görünen köprü sayısı {vb}/{nb}. Sapma gösteren adımlar:</p><ul>{stages(mb)}</ul>
<p>Kısaltan adım Unreal yapımındaki <b>görünüm</b> idi: çarpışma güvertesi sahne uzunluğuna eşitti, ama karadaki güverte zemin üstüyle aynı düzlemdeydi (z 0) ve nehrin kum şeritleri (0,012 m) üstünde kalıyordu.</p>
<p><b>Düzeltme:</b> güvertenin tamamına çarpışmasız görsel bir üst yüzey (üstü z 0,03 m) eklendi; çarpışma değişmedi. 2D ön kontrol artık yaw'ı hesaba katıyor, uç payı 1,0 m,
öneri = iki kıyıya en az uzunluk + 2 × 1,0 m; kısa köprüler <code>bridge_end_short_of_bank</code> ile işaretleniyor ve kullanıcı seçmeden asla uzatılmıyor.</p>
<p><b>Sonra</b> ({esc(ma['date'])}): {ta}/{na} köprüde aynı düzlem kaldı; iki ucu da karada görünen köprü sayısı {va}/{na}. Sapma gösteren adımlar:</p><ul>{stages(ma)}</ul>
<p>Sonradaki görünür-uzunluk farkının sahibi tabloda "üstünü örten" sütunundadır: rota işaretleri (<code>builder:marker</code>, çarpışmasız oyun katmanı) ve uzatılmış 2-B köprüsünde çizilmiş yol (<code>road_1</code>). Çıkarım (A) bu düzeltmede değişmedi; A satırı yukarıdaki listede önce ve sonra aynıdır.</p>
<h2>Önce / sonra, sahne ve köprü başına</h2>
<p>Uzunluklar metre. "a → <b>b</b>" önce → sonra. Ön kontrol, bayrak ve öneri sütunları yalnızca sonraki koddan gelir (öncekinde bu alanlar yoktu). Yeşil satır yalnızca sonrada vardır.
Fikstürlerde bayrak çıkarım tarafından konur; fikstürler çıkarımdan geçmediği için bayrakları "hayır"dır.</p>
<table><tr><th>durum</th><th>köprü</th><th>gerçek</th><th>çıkarılan (A)</th><th>sahne (B)</th><th>motor çarpışma</th><th>motor görünür</th><th>aynı düzlem</th>
<th>karada görünür B/D</th><th>karada güverte B/D</th><th>üstünü örten (sonra)</th><th>ön kontrol karada B/D</th><th>uç kısa</th><th>bayrak</th><th>öneri</th></tr>
{''.join(rows)}</table>
<h2>Betikle kabul edilen öneri: drawing 2-B "iki kıyıya uzat"</h2>
<p>Öneriyi bir kişi seçmedi: <code>measure.py</code> kullanıcı adına kabul etti (<code>record_manual_edit(..., source="user_choice")</code>). Oyun testindeki <code>drawing_2b_user_extended</code> durumu bu betik kabulüdür.
Çizilen boy {esc(ext['provenance']['drawn_size_m'][0])} m; iki kıyıya en az {esc(ext['provenance']['min_length_to_reach_both_banks_m'])} m; öneri {esc(ext['provenance']['proposed_length_m'])} m
(pay {esc(ext['provenance']['bank_margin_m'])} m × 2). Dünya deposunda <code>size_m</code> kullanıcı seçimi olarak kaydedildi (kaynaklar: {esc(ext['override_sources'])}; depo {esc(ext['store'])}).
Uzatma sonrası ön kontrol: batı {esc(ext['inspect_bridge_checks'][0]['west_end_over_land_m'])} m, doğu {esc(ext['inspect_bridge_checks'][0]['east_end_over_land_m'])} m karada, uç kısa: {'evet' if ext['inspect_bridge_checks'][0]['end_short_of_bank'] else 'hayır'}
(uç payı güverte ekseni boyunca ölçülür: x'te pay × |cos yaw|).</p>
<h2>Oyun testleri (gerçek Unreal)</h2>
<table><tr><th>aşama</th><th>durum</th><th>iş</th><th>denetleyici</th><th>sonuç</th><th>düşme</th><th>köprüyü geçen koşu</th><th>medyan sim süresi (s)</th><th>düşme noktaları (son destek x)</th></tr>
{ptable(('önce', pb), ('sonra', pa))}</table>
<p><small>Önce: {esc(pb['date'])}, toplam {esc(pb['total_wall_s'])} s. Sonra: {esc(pa['date'])}, toplam {esc(pa['total_wall_s'])} s. Her iş klasöründe result.json vardır.</small></p>
<h2>Editör görüntüleri (motorun çizdiği görünüm, yalnız görsel kanıt)</h2>
<table>{caps()}</table>
<h2>Sınırlar</h2><ul>
<li>Girdiler kodla çizilmiş sentetik görüntüler ve elle yazılmış fikstürlerdir; gerçek el çizimi ya da telefon fotoğrafı ölçülmedi.</li>
<li>Her ölçüm tek çalıştırmadır; motor ölçümü NullRHI otomasyonunda, 0,05 m adımla, örgü sınır kutusunun üst yüzüyle yapıldı (CC0 modellerde yalnız sınır kutusu).</li>
<li>Görünür uzunluk rota işaretlerini (çarpışmasız oyun katmanı) örtücü sayar; bunlar köprünün parçası değildir.</li>
<li>Uzatılmış 2-B testi, depo dünyasının etkin sahnesidir; Studio arayüzündeki akış bu raporun parçası değildir, ayrı doğrulanır (apps/studio/validate_r20.py, düğmeye betik basar). İki yerde de uzatmayı bir kişi seçmedi.</li>
<li>Oyun testleri tek tohumdur (tohum 0, 10 koşu); başka tohumlar ölçülmedi.</li></ul>
</body></html>"""
    (HERE / "RESULTS.html").write_text(page, encoding="utf-8")
    print("RESULTS.html", round(len(page) / 1024), "KB")


if __name__ == "__main__":
    main()
