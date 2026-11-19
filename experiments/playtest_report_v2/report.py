"""Builds RESULTS.html (Turkish, offline, images embedded) from artifacts/summary*.json and the job plots.

    python experiments/playtest_report_v2/report.py
"""
import base64
import html
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
A = HERE / "artifacts"
CASE_TR = dict(drawing_3_r1="drawing_3 r1 (çizim 3)", drawing_rev_b_r2="drawing_rev_b r2 (nehir genişledi, köprü kısa kaldı)",
               drawing_rev_b_r3="drawing_rev_b r3 (köprü 24,5 m'ye uzatıldı)", gap_bridge_r1="gap_bridge r1 (1,6 m boşluklu iki köprü)")
KIND_TR = {"ppo_jump": "öğrenilmiş BC+PPO, zıplayabilir (donmuş)", "reactive_jump": "elle yazılmış referans + zıplama kuralı (RL değil)",
           "ppo": "öğrenilmiş PPO, yalnız yürür (donmuş)", "reactive": "elle yazılmış referans (RL değil)",
           "ppo_jump_level": "ppo_jump kopyası, bu dünyada ince ayar (aynı dünyada eğitildi ve test edildi, genelleme değil)"}


def img(p):
    return f'<img src="data:image/png;base64,{base64.b64encode(Path(p).read_bytes()).decode()}">'


def times(t):
    return f"{t['median']:.3f} ({t['min']:.3f}–{t['max']:.3f})" if t else "–"


def table(cases):
    rows = ""
    for c in cases:
        for s in c["summary"]:
            t = s["success_sim_s"]
            falls = "; ".join(f"koşu {f['run']}: ({f['last_support_m'][0]:.1f}, {f['last_support_m'][1]:.1f}) {f['last_floor']} → {f['fell_into'] or '?'}"
                              for f in s["fall_points"]) or "–"
            rows += (f"<tr><td>{html.escape(CASE_TR.get(c['case'], c['case']))}</td><td><b>{s['controller']}</b><br><small>{KIND_TR[s['controller']]}</small></td>"
                     f"<td class='{'ok' if s['successes'] == s['runs'] else 'bad'}'>{s['label']}</td><td>{s['falls']}</td><td>{s['timeouts']}</td>"
                     f"<td>{times(t)}</td>"
                     f"<td>{s['jumps']}</td><td>{s['bridge_crossed_runs']}/{s['runs']}</td><td><small>{html.escape(falls)}</small></td><td>{c['wall_s']}</td></tr>")
    return ("<table><tr><th>dünya</th><th>kontrolcü</th><th>başarı</th><th>düşme</th><th>zaman aşımı</th><th>başarılı koşu oyun süresi s: medyan (min–maks)</th>"
            "<th>zıplama (toplam)</th><th>köprüden geçen koşu</th><th>düşme noktaları: son zemin (x, y) m → düşülen varlık</th><th>iş duvar süresi s</th></tr>"
            + rows + "</table>")


def main():
    s = json.loads((A / "summary.json").read_text(encoding="utf-8"))
    w = json.loads((A / "summary_walk.json").read_text(encoding="utf-8"))
    tl = A / "train_level" / "train_level.json"
    body = f"""<!doctype html><html lang="tr"><meta charset="utf-8"><title>Playtest raporu v2 (R-17)</title>
<style>body{{font:16px system-ui;max-width:1300px;margin:30px auto;padding:20px;background:#f3f5f8;color:#172b3c}}
table{{border-collapse:collapse;width:100%;margin:12px 0}}td,th{{border:1px solid #bac7d0;padding:6px;vertical-align:top}}th{{background:#e0e7ee}}
.ok{{color:#16673a;font-weight:600}}.bad{{color:#a52a2a;font-weight:600}}img{{width:100%;border:1px solid #bac7d0;margin:8px 0}}
.note{{background:#fff7e0;border-left:4px solid #e0a800;padding:10px}}code{{background:#e0e7ee;padding:1px 4px}}</style>
<h1>Playtest raporu v2: koşu başına 10 deneme, k/N, süre ve düşme noktaları</h1>
<p>Ürünün test karakteri artık her kontrolcüyü aynı dünyada <b>{s['runs_per_controller']} kez</b> yürütür. Koşular yalnız başlangıçta farklıdır:
koşu 0 çizilen rotanın başlangıcından başlar; koşu 1–9, rota başlangıcının 0,5 m çevresinde <code>numpy default_rng(seed={s['seed']})</code> ile seçilen bir noktadan başlar
(su/ev/kenar üstüne düşen çekilişler aynı üreteçten yeniden çekilir). Politikalar donmuştur, eylemler deterministiktir. Fizik gerçek Unreal 5.8 CharacterMovement
(<code>-game -NullRHI</code>, eylem başına 4 × 1/30 s kare). Her iş normal <code>apps/world_mcp</code> Playtests işidir (<code>run_playtest(runs=10, seed=0)</code> ile aynı kod).</p>
<p class="note">Oranlar yalnız <b>bu dünya ve bu rota için "k/N koşu, seed s"</b> olarak verilir; genel başarı oranı değildir. Bir düşme, o kontrolcünün o sahnedeki davranışı hakkında bulgudur; yolun imkânsız olduğunu kanıtlamaz.
Başlangıç yönü (yaw) değiştirilmedi: motorun reset komutunda yaw alanı yok ve kontrolcülerin tüm girdileri (hedef vektörleri, hız, zemin ve duvar ışınları) dünya eksenlerinde, yani yön kontrolcüye girmiyor. Bu FEAT'te C++ değişikliği yapılmadı.</p>
<h2>1. Ürün kontrolcüleri <code>both_jump</code> (ppo_jump + reactive_jump)</h2>
<p>Toplam {len(s['cases'])} iş, {s['total_wall_s']} s duvar süresi (her iş: motor açılışı + 20 bölüm).</p>
{table([c for c in s['cases'] if c['phase'] == 'completed'])}
<h2>2. Karşılaştırma: yalnız yürüyen çift <code>both</code> (ppo + reactive), aynı 10 başlangıç</h2>
<p>Toplam {len(w['cases'])} iş, {w['total_wall_s']} s.</p>
{table([c for c in w['cases'] if c['phase'] == 'completed'])}
<h2>3. Okuma</h2>
<ul>
<li><b>drawing_rev_b r2</b>: yürüyen ppo ve reactive 0/10 — hepsi batı kıyısında, köprüye çıkmadan (x ≈ 16,5–17,1 m, nehir x 16,8'de başlıyor) <code>river_1</code>'e düştü. Kısa köprü batı kıyısına ulaşmıyor; düşme noktaları hangi ucun eksik olduğunu gösteriyor.
Zıplayan çift bu boşlukları zıplayarak kısmen geçti: ppo_jump 6/10, reactive_jump 5/10; her koşuda 2 zıplama. Düşmeler doğu ucunda, kalkış noktası köprü üstünde x ≈ 30,5 m (kırmızı X), iniş x ≈ 35,1 m, doğu kıyısı x ≈ 35,5 m: zıplama kıyıya birkaç on santim kısa kalıyor.</li>
<li><b>drawing_rev_b r3</b> (köprü 24,5 m): iki zıplayan kontrolcü de 10/10. Düzeltme, ölçülen düşme noktalarıyla tutarlı.</li>
<li><b>gap_bridge</b>: zıplayan çift 10/10 (koşu başına 1 zıplama); yürüyen ppo 5/10, reactive 7/10 — 1,6 m boşluk yürüyerek bazen geçilebiliyor, bazen değil.</li>
<li><b>drawing_3 r1</b>: iki kontrolcü 10/10, süre aralıkları dar (≤ 0,15 s).</li>
<li>Belirlenimlilik kontrolü: gap_bridge'de yürüyen ppo'nun koşu 0'ı (rota başlangıcı), adım 21'in ayrı motor sürecindeki tek koşusuyla aynı: fall, 5,067 s.</li>
</ul>
"""
    for c in s["cases"] + w["cases"]:
        if c["phase"] != "completed":
            continue
        png = A / (c["case"] + ("_walk" if c in w["cases"] else "")) / c["job"] / "result.png"
        body += f"<h3>{html.escape(CASE_TR.get(c['case'], c['case']))} — {'both' if c in w['cases'] else 'both_jump'}</h3>{img(png)}"
    if tl.exists():
        t = json.loads(tl.read_text(encoding="utf-8")); m = t["meta"]
        body += f"""<h2>4. İsteğe bağlı: "bu seviyede eğit" (aynı dünyada eğitildi ve test edildi, genelleme değil)</h2>
<p>Donmuş ürün politikasının (<code>policy_bc_ppo.zip</code>) bir <b>kopyası</b>, ppo_jump'ın 6/10 kaldığı <code>drawing_rev_b r2</code>'de {m['train_steps']:,} adım PPO ile ince ayarlandı
(eğitim başlangıçları jitter seed {m['train_jitter_seed']}, PPO seed {m['ppo_seed']}, öğrenme oranı {m['learning_rate']}, eğitim duvar süresi {m.get('train_wall_s')} s).
Sonra aynı 10 koşuluk rapor (jitter seed {m['eval_seed']}) aynı süreçte önce donmuş kopya, sonra ince ayarlı politika için çalıştırıldı.
Yeni politika sha256 <code>{m.get('level_policy_sha256')}</code>; donmuş dosya değişmedi: {m['frozen_policy_unchanged']}.</p>
{table([dict(case=m['case'], wall_s=m.get('eval_after_wall_s'), summary=t['summary'])])}
<p><b>Karar:</b> {'ölçülen k/N arttı (aynı 10 başlangıç); MCP aracı <code>train_on_level</code> ve Studio işlevi <code>pipeline.train_on_level</code> olarak, "aynı dünyada eğitildi ve test edildi, genelleme değil" etiketiyle sunuldu. Tek eğitim tohumu, tek dünya, 10 koşu: küçük bir örnek' if m['ship'] else 'k/N artmadı; ürüne eklenmedi, sayılar burada kayıtlı'}.</p>"""
    lp = A / "level_product.json"
    if lp.exists():
        p = json.loads(lp.read_text(encoding="utf-8")); m = p.get("train") or {}
        body += f"""<h3>Ürün yolu: MCP <code>train_on_level</code> + <code>run_playtest(controller='both_level', runs=10)</code></h3>
<p>Ürüne eklenen iş kodu (<code>apps/world_mcp/level_train_worker.py</code>) aynı dünyada ayrı bir eğitimle çalıştırıldı: {m.get('steps')} adım, seed {m.get('seed')},
eğitim {m.get('train_wall_s')} s, iş toplamı {m.get('wall_s')} s; yeni politika <code>{m.get('level_policy_sha256')}</code>; donmuş dosya değişmedi: {m.get('frozen_policy_unchanged')}.
Bu ikinci eğitim yukarıdakinden farklı bir başlangıç rng'si kullandığı için sonuç aynı olmak zorunda değil.</p>
{table([dict(case=p['case'], wall_s=p.get('playtest_wall_s'), summary=p['summary'])]) if p.get('summary') else '<p>Oyun testi tamamlanmadı: ' + html.escape(str(p.get('playtest_phase') or p.get('train_phase'))) + '</p>'}"""
        png = next((A / "level_product").glob(f"{p.get('playtest_job', '-')}/result.png"), None)
        if png:
            body += img(png)
    body += "<p>Kaynak dosyalar: <code>artifacts/summary.json</code>, <code>artifacts/summary_walk.json</code>, iş klasörleri (request.json, result.json, result.png, terminal.log), <code>artifacts/inputs/</code>.</p></html>"
    (HERE / "RESULTS.html").write_text(body, encoding="utf-8")


if __name__ == "__main__":
    main()
