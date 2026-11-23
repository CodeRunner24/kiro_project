"""Builds RESULTS.html (Turkish, offline, images embedded) from artifacts/ of the Kiro agent MCP session.

Run: python experiments/kiro_mcp_session/make_report.py
Reads only files in artifacts/ (copied engine results and the session log); writes RESULTS.html.
"""
import base64
import html
import json
from pathlib import Path

import cv2

HERE = Path(__file__).resolve().parent
ART = HERE / "artifacts"


def img(path, width=900):
    """Embed as JPEG (quality 85) to keep the offline page small; the PNG stays in artifacts/."""
    ok, buf = cv2.imencode(".jpg", cv2.imread(str(path)), [cv2.IMWRITE_JPEG_QUALITY, 85])
    data = base64.b64encode(buf.tobytes()).decode()
    return f'<img src="data:image/jpeg;base64,{data}" style="max-width:{width}px;width:100%">'


def rows(result):
    out = []
    for s in result["summary"]:
        run = next(r for r in result["results"] if r["controller"] == s["controller"])
        crossed = all(b["crossed"] for b in run["bridge_crossings"]) and bool(run["bridge_crossings"])
        out.append("<tr>" + "".join(f"<td>{html.escape(str(v))}</td>" for v in (
            s["controller"], s["controller_kind"], s["label"], run["result"], run["simulation_s"],
            " → ".join(run["floor_sequence"]), "evet" if crossed else "hayır", s["jumps"])) + "</tr>")
    return "".join(out)


def main():
    session = [json.loads(l) for l in (ART / "session.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
    sync = next(s for s in session if s.get("tool") == "sync_to_editor")["result"]
    jobs = {s["copied_to"].split("/")[1]: s["args"]["job_id"] for s in session if s.get("tool") == "get_playtest"}
    runs = []
    for folder, title in (("playtest_drawn_route", "Çizilen rota (drawing_v3_a route_m), both_jump"),
                          ("playtest_guess_route", "Ajanın kendi seçtiği düz rota (y=31), both")):
        res = json.loads((ART / folder / "result.json").read_text(encoding="utf-8"))
        st = json.loads((ART / folder / "status.json").read_text(encoding="utf-8"))
        runs.append(f"<h3>{title}</h3><p>job <code>{jobs[folder]}</code>, rota {res['route']['length_m']} m, "
                    f"worker süresi {res['metadata']['wall_s']} s, 1 koşu, seed {res['metadata']['seed']}.</p>"
                    "<table><tr><th>kontrolcü</th><th>tür</th><th>k/N</th><th>sonuç</th><th>sim s</th><th>zeminler</th>"
                    f"<th>köprü geçildi</th><th>zıplama</th></tr>{rows(res)}</table>{img(ART / folder / 'result.png', 700)}")
    calls = "".join(f"<li><code>{html.escape(s['tool'])}</code> {html.escape(json.dumps(s.get('args', {}), ensure_ascii=False))}</li>"
                    for s in session if s.get("tool"))
    page = f"""<!doctype html><html lang="tr"><head><meta charset="utf-8"><title>Kiro ajanı MCP oturumu</title>
<style>body{{font-family:Segoe UI,Arial,sans-serif;max-width:1000px;margin:24px auto;line-height:1.45}}table{{border-collapse:collapse;margin:8px 0}}
td,th{{border:1px solid #bbb;padding:4px 8px;font-size:14px}}th{{background:#eee}}code{{background:#f4f4f4}}</style></head><body>
<h1>Kiro ajanı sketch-world MCP araçlarını IDE bağlantısıyla kullandı (19 Kasım 2026)</h1>
<p>Bu oturumda araçları <b>Kiro workflow ajanı</b> (entegrasyon adımı) IDE'nin MCP bağlantısıyla çağırdı; betikli bir istemci değil.
Level Doctor özel ajanı bu oturumda çalışmadı; o hâlâ açık iş. Girdi kodla çizilmiş sentetik kroki v3-A'dır, gerçek el çizimi değildir.</p>
<p>IDE'nin araç listesinde 12 araç vardı: <code>train_on_level</code> yoktu ve <code>run_playtest</code> şemasında <code>runs</code>/<code>seed</code> yoktu.
Yani IDE'deki sunucu araç listesi bc274ab/a221ca0 öncesine ait; tüm araçlar için kullanıcının MCP sunucusunu IDE'de yeniden başlatması gerekiyor.</p>
<h2>Çağrı sırası</h2><ol>{calls}</ol>
<h2>Editöre senkron</h2><p>created {sync['applied']['created']}, updated {sync['applied']['updated']}, unchanged {sync['applied']['unchanged']},
removed {sync['applied']['removed']}; verified = {sync['verified']} (etiketler = varlık kimlikleri), {sync['wall_s']} s. Editör sahnesinde aynı çizimin
Stüdyo doğrulama dünyası zaten vardı; bu yüzden 6 aktör aynı kaldı, 2'si yerinde güncellendi. Senkron bir oyun testi değildir.</p>
<h2>Motor görüntüsü (Unreal Editor viewport)</h2>{img(ART / 'editor_perspective_r1.png')}
<h2>Oyun testleri (gerçek Unreal, NullRHI)</h2>
<p><code>ppo_jump</code> öğrenilmiş BC+PPO politikasıdır (dondurulmuş); <code>reactive</code> ve <code>reactive_jump</code> elle yazılmış referanstır, RL değildir.
Oranlar yalnız bu dünya ve rota için "k/N koşu, seed s" biçimindedir; tek koşu genelleme değildir.</p>
{''.join(runs)}
<h2>Sınırlar</h2><ul><li>Her test 1 koşu (seed 0); IDE şeması <code>runs</code> sunmadığı için 10 koşulu rapor bu oturumda alınmadı.</li>
<li>İlk rota ajanın tahminiydi; asıl sonuç çizilen rotadır.</li><li>Ham araç yanıtları ajan sohbetinden <code>artifacts/session.jsonl</code> içine aktarıldı;
motor dosyaları <code>apps/world_mcp/runs/&lt;job&gt;/</code> klasöründen değiştirilmeden kopyalandı.</li></ul>
</body></html>"""
    (HERE / "RESULTS.html").write_text(page, encoding="utf-8")
    print("wrote", HERE / "RESULTS.html")


if __name__ == "__main__":
    main()
