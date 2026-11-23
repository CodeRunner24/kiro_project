"""RESULTS.html (Turkish, offline, plot embedded) from artifacts/fresh_seed.json and the seed-0 level_product.json.

    python experiments/level_fresh_seed/report.py
"""
import base64
import html
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
A = HERE / "artifacts"
SEED0 = HERE.parent / "playtest_report_v2/artifacts/level_product.json"


def rows(summary):
    out = []
    for s in summary:
        t = s["success_sim_s"]
        falls = "; ".join(f"koşu {f['run']}: son zemin {f['last_floor']} {f['last_support_m']}, {f['fell_into']}" for f in s["fall_points"]) or "–"
        out.append(f"<tr><td><code>{s['controller']}</code></td><td>{html.escape(s['label'])}</td><td>{s['falls']}</td>"
                   f"<td>{t['median']} s ({t['min']}–{t['max']})</td><td>{html.escape(falls)}</td></tr>")
    return "".join(out)


def main():
    d = json.loads((A / "fresh_seed.json").read_text(encoding="utf-8"))
    s0 = json.loads(SEED0.read_text(encoding="utf-8"))
    png = A / "jobs" / d["playtest_job"] / "result.png"
    img = base64.b64encode(png.read_bytes()).decode()
    head = "<tr><th>Kontrolcü</th><th>k/N</th><th>Düşme</th><th>Başarılı koşu süresi medyan (min–maks)</th><th>Düşme noktası</th></tr>"
    page = f"""<!doctype html><html lang="tr"><meta charset="utf-8"><title>Bu seviyede eğit: yeni seed (R-17)</title>
<style>body{{font:16px system-ui;max-width:1100px;margin:30px auto;padding:20px;background:#f3f5f8;color:#172b3c}}
table{{border-collapse:collapse;width:100%;margin:12px 0}}td,th{{border:1px solid #bac7d0;padding:6px;vertical-align:top}}th{{background:#e0e7ee}}
img{{width:100%;border:1px solid #bac7d0;margin:8px 0}}.note{{background:#fff7e0;border-left:4px solid #e0a800;padding:10px}}code{{background:#e0e7ee;padding:1px 4px}}</style>
<h1>"Bu seviyede eğit": yeni başlangıç seed'i ile kontrol</h1>
<p>Önceki ölçüm (seed 0) donmuş <code>ppo_jump</code> için 6/10, seviyeye ince ayarlı kopya için 9/10 idi. Bu başlangıçlar eğitimden önce görülmüştü.
Aynı seviye politikası (iş <code>{d['train_job']}</code>, sha256 <code>{d['level_policy_sha256'][:12]}…</code>, salt-okunur kopya, hash eşit) aynı dünyada
(drawing_rev_b r2, sahne sha256 <code>{d['scene_sha256'][:12]}…</code>) <b>seed 1</b> ile 10 kez koşturuldu. Gerçek Unreal 5.8 CharacterMovement, <code>-NullRHI</code>,
iş <code>{d['playtest_job']}</code>, iş süresi {d['playtest_wall_s']} s, toplam {d['total_wall_s']} s.</p>
<h2>Seed 1 (yeni)</h2><table>{head}{rows(d['summary'])}</table>
<h2>Seed 0 (önceki, <code>playtest_report_v2/artifacts/level_product.json</code>)</h2><table>{head}{rows(s0['summary'])}</table>
<p class="note">Seed 1'de ince ayarlı kopya donmuş politikadan iyi değil (9/10'a 9/10). Seed 0'daki artış burada tekrarlanmadı.
Seed 1 dokuz yeni başlangıç ve kaydırılmamış rota başlangıcını verir: her seed'in 0. koşusu rota başlangıcının kendisidir (<code>jitter_m</code> [0, 0]), bu başlangıç seed 0'da da görülmüştü. Hepsi eğitimin kullandığı aynı 0,5 m'lik başlangıç diskinden gelir: aynı dünyada dağılım içi kontrol; ayrı tutulmuş dünya değil, genelleme değil.
İki seed birlikte 20 koşu, 19 farklı başlangıç (0. koşu ikisinde aynı rota başlangıcı): donmuş 15/20, kopya 18/20 koşu; yine tek dünya, tek rota. Donmuş politika seed 0'da 6/10, seed 1'de 9/10: 10 koşuluk k/N bu dünyada seed'e çok bağlı.</p>
<h2>Motor çizimi (seed 1, tüm koşular; kırmızı X düşme noktası)</h2><img src="data:image/png;base64,{img}" alt="result.png">
"""
    (HERE / "RESULTS.html").write_text(page, encoding="utf-8")


if __name__ == "__main__":
    main()
