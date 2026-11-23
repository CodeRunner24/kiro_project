"""Builds RESULTS.html (Turkish, offline, images embedded) from artifacts/results.json and the captures."""
import base64
import html
import json
import pathlib

import cv2

HERE = pathlib.Path(__file__).resolve().parent
ART = HERE / "artifacts"


def img(name, width=900):
    """Downscaled JPEG copy for embedding; the raw PNG stays in artifacts/ with its sha256 in results.json."""
    im = cv2.imread(str(ART / name))
    h, w = im.shape[:2]
    im = cv2.resize(im, (width, round(h * width / w)), interpolation=cv2.INTER_AREA)
    ok, buf = cv2.imencode(".jpg", im, [cv2.IMWRITE_JPEG_QUALITY, 85])
    return f'<img src="data:image/jpeg;base64,{base64.b64encode(buf).decode()}" alt="{name}">'


def main():
    r = json.loads((ART / "results.json").read_text(encoding="utf-8"))
    r1, r2, pie = r["r1"], r["r2"], r["pie"]
    rows = "".join(f"<tr><td>{i}</td><td>{r2['actor_names_r1'][i]}</td><td>{r2['actor_names_r2'][i]}</td>"
                   f"<td>{'güncellendi' if i in r2['expected_updated'] else 'değişmedi'}</td></tr>"
                   for i in sorted(r2["actor_names_r1"]))
    sess = [json.loads(l) for l in (ART / "mcp_session.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
    srows = "".join(f"<tr><td>{html.escape(s['client'])}</td><td>{html.escape(s['tool'])}</td><td>{'hata' if s['is_error'] else 'tamam'}</td>"
                    f"<td>{s.get('wall_s', '')}</td></tr>" for s in sess)
    cap = lambda k: r[k]["sha256"][:16]
    log = "<br>".join(html.escape(l) for l in pie["log"])
    page = f"""<!doctype html><html lang="tr"><head><meta charset="utf-8"><title>R-15 Canlı Unreal Editor senkronu</title>
<style>body{{font-family:Segoe UI,Arial,sans-serif;max-width:980px;margin:24px auto;color:#222;line-height:1.5}}
table{{border-collapse:collapse;margin:8px 0}}td,th{{border:1px solid #bbb;padding:4px 8px;font-size:14px}}
img{{max-width:100%;border:1px solid #999;margin:6px 0}}code{{background:#f2f2f2;padding:1px 4px}}.note{{background:#fff6dd;padding:8px;border-left:4px solid #e0a800}}</style></head><body>
<h1>R-15: Dünya açık Unreal Editor'e canlı aktarılıyor</h1>
<p>Bir çalıştırma, {r['started_utc']}, toplam {r['total_s']} s. Seviye <code>{r['level']}</code>. Girdi: kodla çizilmiş <code>drawing_v3_a</code> sahnesi
(gerçek el çizimi değil) ve <code>experiments/drawing_v3</code> deneyinin a → b revizyon işlemleri (nehir 6 → 9 m genişledi, house_1 1,5 m kaydı).</p>
<h2>Nasıl çalışıyor</h2>
<p>Bizim MCP sunucumuz (<code>sync_to_editor</code>) Unreal Editor'ün kendi MCP sunucusunu (127.0.0.1:8001) çağırır. UE 5.8'in hazır araçlarında aktör
UFUNCTION'ı çağıran bir araç yok (keşif kayıtları: <code>artifacts/toolsets/</code>). Bu yüzden proje kendi araç setini kaydediyor
(<code>SketchWorldTools</code>, Epic'in kendi araç setleriyle aynı mekanizma). Araç C++ <code>ApplySceneJsonText</code> fonksiyonunu çağırır: aynı id aynı aktör,
yalnızca değişen imzalar yeniden kurulur. Editör seviyesindeki üretilmiş aktörler <code>RF_Transient</code>, harita kaydedilse bile içine yazılmaz.
Doğrulama oluşturucudan bağımsızdır: <code>find_actors</code> + <code>get_label</code> ile editördeki etiketler sahne id'leriyle karşılaştırılır.</p>
<h2>Sonuçlar</h2>
<table><tr><th>Adım</th><th>Sonuç</th><th>Süre</th></tr>
<tr><td>r1 senkron</td><td>oluşturuldu {r1['applied']['created']}, doğrulandı={r1['verified']}, eksik {len(r1['missing'])}, fazla {len(r1['extra'])}</td><td>{r1['wall_s']} s</td></tr>
<tr><td>Revizyon (WorldStore patch)</td><td>r{r['patch']['new_revision']}: güncellenen {', '.join(r['patch']['updated'])}</td><td>{r['patch']['wall_s']} s</td></tr>
<tr><td>r2 senkron</td><td>oluşturuldu {r2['applied']['created']}, güncellendi {r2['applied']['updated']}, değişmedi {r2['applied']['unchanged']}, silindi {r2['applied']['removed']}; doğrulandı={r2['verified']}; sayılar beklenenle aynı={r2['counts_match']}</td><td>{r2['wall_s']} s</td></tr>
<tr><td>Play In Editor (5 s)</td><td>başladı={pie['start']['running']}, senkron dünyayı oynadı={pie['played_synced_world']}, durdu={not pie['stop']['running']}</td><td>-</td></tr></table>
<p>Beklenen güncelleme 3'tür: değişen river_1 ve house_1, ayrıca nehre bağlı kıyıları olan terrain_1 (arazinin imzası nehri içerir).</p>
<h3>Kimlik: aktör adları r1 ve r2'de</h3>
<table><tr><th>id</th><th>aktör r1</th><th>aktör r2</th><th>r2'de</th></tr>{rows}</table>
<p>Değişmeyen id'lerin aktör adları aynı: {r2['unchanged_actor_names_identical']}. Güncellenenler de aynı aktörü korudu: {r2['all_actor_names_identical']}.</p>
<h2>Motor görüntüleri (editör görünüm penceresi, CaptureViewport)</h2>
<p>r1 üstten (sha256 {cap('capture_r1_overview')}…)</p>{img('r1_overview.png')}
<p>r2 üstten: nehir genişledi, house_1 kaydı (sha256 {cap('capture_r2_overview')}…)</p>{img('r2_overview.png')}
<p>r2 perspektif (sha256 {cap('capture_r2_perspective')}…)</p>{img('r2_perspective.png')}
<p>Play In Editor sırasında perspektif (sha256 {r['pie']['capture_during_pie']['sha256'][:16]}…)</p>{img('pie_perspective.png')}
<p>Motor günlüğü (LogTemp, SketchWorld):<br><code>{log}</code></p>
<div class="note">İlk deneme (<code>artifacts/attempt1_pie_played_baseline/</code>) bir hata buldu: PIE dünyası senkron sahneyi değil <code>baseline.json</code>'u yüklüyordu
(günlük: "baseline input", "100x75 m ... removed 4"). Belge Transient UPROPERTY olarak PIE kopyasına geçmiyordu. Düzeltme: belge, PIE önekinden arındırılmış
oluşturucu yoluna göre süreç belleğinde tutuluyor. -game ve RL koşuları eskisi gibi baseline yükler. Bu ikinci çalıştırma düzeltmeden sonradır.</div>
<h2>MCP oturumu</h2>
<table><tr><th>İstemci</th><th>Araç</th><th>Durum</th><th>Süre (s)</th></tr>{srows}</table>
<p>Yeni araçlar Kiro ajanının bu oturumunda görünmedi (IDE eski sunucu sürecini çalıştırıyor ve bağlantı "Not connected" döndü). Bu yüzden
<code>sync_to_editor</code> ve <code>capture_editor_view</code> betikli bir stdio MCP istemcisiyle çağrıldı; bu Kiro ajanı değildir.</p>
<h2>Sınırlar</h2><ul>
<li>Bir çalıştırma, tek dünya. Senkron bir oyun testi değildir; fiziksel sonuçlar yalnızca <code>run_playtest</code>'ten gelir.</li>
<li>Senkron yalnızca editör açıkken çalışır; kapalıysa araçlar <code>editor_unavailable</code> döndürür.</li>
<li>Editörde yapılan değişikliklerden yalnızca katalog gövde malzemeleri <code>pull_editor_edits</code> ile depoya çekilir. Taşıma, ölçek ve katalog dışı malzemeler
kaydedilmez; o varlık yeniden kurulunca ya da editör kapanınca kaybolur (aktörler geçicidir).</li>
<li>Görüntüler 1534x843 editör penceresinden; JPEG kopyaları bu sayfaya gömülü, ham PNG'ler <code>artifacts/</code> içinde.</li></ul>
</body></html>"""
    pull_path = ART / "pull" / "results.json"
    if pull_path.exists():
        p = json.loads(pull_path.read_text(encoding="utf-8"))
        prop = p["pull"]["proposals"]
        page = page.replace("<h2>Sınırlar</h2>", f"""<h2>Ek: editördeki malzeme düzenlemesini geri çekme (R-04 + R-15)</h2>
<p>Bir çalıştırma, dünya <code>{p['world']}</code>, {p['total_s']} s. "Kullanıcı" düzenlemesi Unreal'ın kendi MCP aracıyla yapıldı
(<code>ObjectTools.set_properties</code>, house_1 gövdesi → M_Stone). <code>pull_editor_edits</code> önizleme: {len(prop)} öneri
({', '.join(f"{x['entity_id']}: {x['scene_value']} → {x['value']}" for x in prop)}), atlanan {len(p['pull']['skipped'])}. Uygula ile
<code>record_manual_edit</code> kaydedildi. Ardından drawing_v3 a → b revizyonu (nehir genişledi, house_1 kaydı) uygulandı ve senkronlandı:
güncellenen {p['sync_r2']['applied']['updated']}, değişmeyen {p['sync_r2']['applied']['unchanged']}, aynı aktör={p['house_actor_same']}.
Editörden geri okunan house_1 gövde malzemesi: <code>{p['house_after_r2_sync']}</code>; düzenleme korundu={p['edit_survived']}.
Kanıt bu motor okumasıdır; üstten görüntüde yalnız çatılar görünür.</p>{img('pull/r2_overview.png')}
<h2>Sınırlar</h2>""")
    (HERE / "RESULTS.html").write_text(page, encoding="utf-8")
    print("wrote RESULTS.html", len(page) // 1024, "KB")


if __name__ == "__main__":
    main()
