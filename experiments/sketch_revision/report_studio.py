"""Write the static Turkish comparison report from saved Studio and Unreal evidence."""

import argparse
from html import escape
import json
from pathlib import Path
from statistics import median


LABELS = {
    "01_duz_kopru": "Düz nehir",
    "02_kivrimli_nehir": "Kıvrımlı nehir",
    "03_kisa_kopru": "Kısa köprü",
    "04_pazar": "Köy pazarı",
    "05_gece_kampi": "Gece kampı",
    "06_pazar_v1": "Pazar, ilk çizim",
    "07_pazar_v2": "Pazar, ikinci çizim",
    "08_kesif": "Keşif, kesik rota",
    "09_kesif_rota": "Keşif, tamamlanan rota",
}
CASES = [
    ("01_duz_kopru", "Mavi su maskesi ile çizimdeki tabliye", "Otomatik"),
    ("02_kivrimli_nehir", "Tabliyenin çizimdeki açısı ve uçları", "Otomatik"),
    ("03_kisa_kopru:align", "Tabliyeyi uzat ve kırmızı rotaya hizala", "Onaylı geometri"),
    ("04_pazar", "Nehir yok seçimi ve çatallanan yol", "Su onayı"),
    ("05_gece_kampi:add", "Kırmızı rotanın geçtiği yere köprü ekle", "Onaylı geometri"),
    ("05_gece_kampi:reroute", "Yumuşak yaklaşım ile mevcut köprüye bağla", "Onaylı rota"),
]


def read(path, default=None):
    return json.loads(path.read_text(encoding="utf-8-sig")) if path.is_file() else default


def link(path, text):
    return f'<a href="{escape(str(path).replace(chr(92), "/"), quote=True)}">{escape(text)}</a>'


def photo(base, path, label):
    if not (base / path).is_file():
        return ""
    f = str(path).replace(chr(92), "/")
    return f'<figure><a href="{escape(f, quote=True)}"><img src="{escape(f, quote=True)}" alt="{escape(label)}" loading="lazy"></a><figcaption>{escape(label)}</figcaption></figure>'


def make_table(base, upstream):
    original = {r["id"]: r for r in read(upstream / "live.json", [])}
    records = read(upstream / "physics_cached.json", {}) | read(upstream / "physics_live.json", {})
    current = read(base / "final-physics/results.json", {})
    rows = []
    for key, action, stage in CASES:
        case = key.split(":")[0]
        before = records.get(case, {}).get("summary", [])
        old = " / ".join(f"{s['successes']}/{s['runs']}" for s in before) if before else "Sahne kurulmadı"
        result = current.get(key, {})
        summaries = result.get("summary", [])
        values = "".join(f'<td class="metric">{s["successes"]}/{s["runs"]}</td>' for s in summaries)
        values = values or '<td>—</td><td>—</td>'
        plot = link(Path("final-physics") / result["plot"], "İz grafiği") if result.get("plot") else ""
        evidence = link(Path("final-physics") / result["result_path"], "JSON") if result.get("result_path") else ""
        historical = "3B sahne kuruldu" if original.get(case, {}).get("scene") else ""
        if before and historical:
            old = f'<span>{old}</span><small>{historical}</small>'
        rows.append(f"<tr><th>{LABELS[case]}</th><td>{action}<small>{stage}</small></td><td>{old}</td>"
                    f"{values}<td>{plot} {evidence}</td></tr>")
    return ("<div class='table-wrap'><table><thead><tr><th>Dünya</th><th>Uygulanan adım</th><th>Önceki PPO / referans</th>"
            "<th>PPO</th><th>Referans</th><th>Ölçüm</th></tr></thead><tbody>" + "".join(rows) + "</tbody></table></div>")


def build(base, upstream):
    live = read(base / "live/results.json", [])
    final = read(base / "final-five-check/results.json", read(base / "final-five/results.json", []))
    physics = read(base / "final-physics/results.json", {})
    ui = read(base / "studio-market/result.json", {})
    smoke = read(base / "automation-release/index.json", read(base / "automation-final/index.json", {}))
    healthy = sum(all(row["supported"] for row in r["crossings"]) for r in final)
    finished = [r for r in physics.values() if r["phase"] == "completed"]
    complete = sum(bool(r.get("summary")) and all(a["successes"] == a["runs"] for a in r["summary"]) for r in finished)
    seconds = [float(r["wall_s"]) for r in live]
    speed = f"{min(seconds):.0f}–{max(seconds):.0f} sn, medyan {median(seconds):.0f} sn" if seconds else "—"
    worlds = []
    for key, title, details in [
        ("market", "Köy pazarı", "Nehirsiz arazi, evler, iki tezgâh, kuyu, yel değirmeni, tarla ve üç yol kolu."),
        ("camp", "Gece kampı", "Çadır ve kamp ateşinin konumu sulardan ve rotadan ayrı çıkarıldı. Ateş ışığı ve kütükler Unreal sahnesine eklendi."),
        ("explore", "Nehirli keşif", "Kıvrımlı su, açılı köprü, kıyı bitkileri, kaya ve orman varyantları."),
    ]:
        images = photo(base, f"renders/{key}-overview/baseline_unreal.png", "Unreal, sahnenin geneli")
        images += photo(base, f"renders/{key}-player/baseline_unreal.png", "Unreal, oyuncu yüksekliği")
        worlds.append(f'<article><h3>{title}</h3><p>{details}</p><div class="pair">{images}</div></article>')
    comparisons = []
    for row in final:
        case = row["id"]
        original = photo(base, f"../../../imagegen-e2e-20261123/inputs/{case}.png", "ImageGen çizimi")
        overlay = photo(base, f"final-five/sessions/{case}/overlay.png", "Studio’nun çıkardığı nesneler ve rota")
        comparisons.append(f'<details><summary>{LABELS[case]}</summary><div class="pair">{original}{overlay}</div></details>')
    short = "final-physics/sessions/03_kisa_kopru_align"
    repairs = photo(base, f"{short}/crossing_r1_before.png", "Kısa köprü, çizimdeki geometri")
    repairs += photo(base, f"{short}/crossing_r1_align.png", "Onaydan önce hizalama önizlemesi")

    extras = read(base / "final-extra/results.json", []) + read(base / "extra-connected-verified/results.json", [])
    corrected = read(base / "physics-extra-verified/results.json", {}).get("09_kesif_rota", {})
    extraslist = []
    for row in extras:
        case = row["id"]
        detail = "Rota kesik. Studio başlangıçtan hedefe tek çizgi istiyor." if row["route_status"] == "invalid" else f"{row['route_points']} rota noktası."
        if case == "09_kesif_rota" and corrected.get("summary"):
            detail += " Mavi su maskesiyle karışan aday elendi ve tek köprü kuruldu. Unreal " + " / ".join(f"{a['successes']}/{a['runs']}" for a in corrected["summary"]) + " (PPO / referans)."
        img = photo(base, f"generated/inputs/{case}.png", LABELS[case])
        extraslist.append(f'<article>{img}<p>{detail}</p></article>')
    edits = ""
    if ui:
        rev = ui["revisions"]
        green_before, green_after = ui["green_stall_before"], ui["green_stall_after"]
        edits = (f'<p>Chromium’da yüklenen iki çizimden <code>stall_2</code> ve <code>road_3</code> güncellendi. Yeşil tezgâh '
                 f'({green_before[0]:.2f}, {green_before[1]:.2f}) m konumundan ({green_after[0]:.2f}, {green_after[1]:.2f}) m konumuna '
                 f'taşındı. Elle taşınan, döndürülen ve boyutlandırılan ev korundu. r{rev[1]} üzerindeki geri al işlemi, tezgâhı ve '
                 f'yolu eski konumlarına r{rev[2]} olarak getirdi. <strong>{len(ui["page_errors"])} tarayıcı hatası.</strong></p>')
        edits += '<div class="pair">' + photo(base, "studio-market/01-transform.png", "Çizim üzerinde nesne düzenleme")
        edits += photo(base, "studio-market/02-preview.png", "İkinci çizim için değişiklik önizlemesi") + "</div>"
        market_play = read(base / "studio-market/playtest/result.json", {})
        if market_play.get("summary"):
            scores = " / ".join(f"{s['successes']}/{s['runs']}" for s in market_play["summary"])
            edits += f'<p>Tarayıcıdan başlatılan r{rev[1]} Unreal koşusu {scores} (PPO / referans). {link("studio-market/playtest/result.png", "İz grafiği")}</p>'
        edits += "<p>" + link("studio-market/result.json", "Tarayıcı test sonucu") + " · " + link("terminal-studio-market.log", "Terminal") + "</p>"

    tests = smoke.get("succeeded", 0) + smoke.get("succeededWithWarnings", 0)
    scene_counts = sum(r["scene"] for r in final)
    failures = smoke.get("failed", 0)
    external = read(base / "editor-sync-release.json", {})
    editor_detail = ""
    if external.get("sync", {}).get("verified"):
        count = external["sync"]["applied"]["entity_count"]
        editor_detail = (f" Ayrı editöre pazarın r4 sürümü aktarıldı, {count} aktör etiketi ve sahne belgesi eşleşti. "
                         + link("editor-sync-release.json", "Aktarım JSON’u"))
    editor_capture = photo(base, "editor-viewport.png", "Studio’nun MCP ile aldığı Unreal Editor görüntüsü")
    return f"""<!doctype html>
<html lang="tr"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Sketch World | Çizimden Unreal’a test raporu</title>
<style>
:root{{--paper:#f5f4ef;--ink:#172b2e;--muted:#405457;--line:#cbd8d2;--panel:#fff;--green:#14634f;--hero:#132f30}}
*{{box-sizing:border-box}} body{{margin:0;background:var(--paper);color:var(--ink);font:16px/1.6 "Segoe UI",sans-serif}}
a{{color:var(--green);text-underline-offset:.18em}} a:focus-visible{{outline:2px solid currentColor;outline-offset:3px}}
h1,h2,h3,p,figure{{margin:0}} h1{{font-size:clamp(2rem,5vw,4.2rem);line-height:1.08;max-width:18ch}}
h2{{font-size:clamp(1.4rem,3vw,2.2rem);line-height:1.16;margin-bottom:12px}} h3{{font-size:1.23rem;margin-bottom:4px}}
.wrap{{max-width:1250px;margin:auto;padding:0 25px}} header{{background:var(--hero);color:#f3fff7;padding:57px 0 46px}}
.eyebrow{{color:#bcddd0;letter-spacing:.08em;font-size:.86rem;margin-bottom:18px}}
header p{{margin-top:20px;max-width:75ch;color:#e0efe8}} nav{{display:flex;flex-wrap:wrap;gap:18px;margin-top:24px}} nav a{{color:#d3f1e4}}
main{{padding-block:28px 55px}} section{{margin:35px 0}} section>p{{max-width:86ch;margin-bottom:12px}}
.cards,.pair,.extra{{display:grid;gap:14px}} .cards{{grid-template-columns:repeat(4,1fr)}} .pair{{grid-template-columns:repeat(2,minmax(0,1fr))}}
.extra{{grid-template-columns:repeat(2,minmax(0,1fr))}} article,.tile{{background:var(--panel);border:1px solid var(--line);border-radius:12px;padding:17px}}
.worlds{{display:grid;gap:14px}} .worlds article p{{margin-bottom:13px}} .tile strong{{display:block;font-size:2rem;color:var(--green);line-height:1.12}}
.tile span,small,figcaption{{font-size:.88rem;color:var(--muted)}} small{{display:block}} .table-wrap{{overflow-x:auto}}
details{{border-block-end:1px solid var(--line);padding:10px 0}} summary{{cursor:pointer;font-weight:650}} details .pair{{margin-top:10px}}
table{{border-collapse:collapse;background:#fff;width:100%;min-width:730px}} th,td{{padding:12px;text-align:left;vertical-align:top;border-bottom:1px solid var(--line)}}
thead th{{background:#deede5}} .metric{{color:var(--green);font-weight:750;font-variant-numeric:tabular-nums;white-space:nowrap}}
img{{display:block;width:100%;height:auto;border:1px solid var(--line);border-radius:8px}}
figcaption{{margin-top:4px}} .note{{padding:12px 15px;background:#e6f0e9;border-left:4px solid var(--green);margin-top:14px}}
li{{margin-block:5px}} code{{overflow-wrap:anywhere}} footer{{border-top:1px solid var(--line);padding:20px 0 40px;color:var(--muted)}}
@media(max-width:750px){{.cards{{grid-template-columns:repeat(2,1fr)}}.pair,.extra{{grid-template-columns:1fr}} .wrap{{padding-inline:16px}}}}
</style>
<header><div class="wrap">
<div class="eyebrow">SKETCH WORLD STUDIO · 23 KASIM 2026</div>
<h1>Çizimden oynanabilir dünyaya</h1>
<p>Pazar, kamp ve keşif haritaları aynı çizim, sahne üretimi ve Unreal playtest akışından geçirildi.
Düz ve kıvrımlı nehir otomatik kuruldu. Kısa köprü ve gece kampında öneriler Studio’da seçilerek uygulandı.</p>
<nav><a href="#test">Oynanış</a><a href="#dunyalar">Unreal görselleri</a><a href="#duzenleme">Düzenleme</a><a href="#ek">Ek çizimler</a><a href="#kanit">Kayıtlar</a></nav>
</div></header>
<main class="wrap">
<div class="cards">
<div class="tile"><strong>{scene_counts}/5</strong><span>Sahne üretildi. Önceki sürüm 3/5.</span></div>
<div class="tile"><strong>{sum(r["route_status"] == "extracted" for r in final)}/5</strong><span>İlk beş kırmızı rota çıkarıldı.</span></div>
<div class="tile"><strong>{complete}/{len(finished)}</strong><span>İki kontrolcünün de 10/10 geçtiği sahne seçenekleri.</span></div>
<div class="tile"><strong>{tests}</strong><span>Başarılı Unreal otomasyon testi, {failures} başarısız.</span></div>
</div>
<section id="test"><h2>Aynı başlangıçlarda Unreal</h2>
<p>Her seçenek için 10 başlangıç, seed 0 ve aynı dondurulmuş PPO ile elle yazılmış referans kontrolcüsü kullanıldı.
Önceki sütun, bir önceki sürümün saklanan Unreal koşularından geliyor. Kampın iki yeni seçeneği aynı önceki koşuyu paylaşıyor.
Önce ve sonra koşusu olan dört karşılaştırmada 80 başlangıç koordinatı ve politika SHA-256 değeri birebir eşleşti.</p>
{make_table(base, upstream)}
<p class="note">İlk beş çizimin SAM 3.1 ve Gemma 4 canlı çıkarımı {speed} sürdü. Son geometrik kontrol ve Unreal koşusu bu maskelerin kaydedilen çıktılarıyla tekrarlandı.
2B ön kontrole göre {healthy}/5 sahnenin su üzerindeki rotası destekleniyordu veya rotasında nehir geçişi yoktu. Pazar kazara bir nehir oluşturmadan önce su onayı isteyebiliyor.</p>
<div class="pair">{repairs}</div>
</section>
<section id="dunyalar"><h2>Üç farklı Unreal dünyası</h2><div class="worlds">{"".join(worlds)}</div></section>
<section><h2>İlk beş çizim ve Studio çıktıları</h2>{"".join(comparisons)}</section>
<section id="duzenleme"><h2>İkinci çizim ve geri alma</h2>{edits}</section>
<section id="ek"><h2>ImageGen ile yeni çizimler</h2>
<p>Tüm çizimler yapay test girdisi. Pazarın ikinci çiziminde bir tezgâh ve yolun bir kolu yer değiştirdi.
Keşif çiziminin iki hâli, mor tabliyenin kırmızı çizgiyi örttüğü durum ile çizginin görünür olduğu durumu sınar.</p>
<div class="extra">{"".join(extraslist)}</div></section>
<section id="kanit"><h2>Kayıtlar</h2>
<ul>
<li>{link('terminal-main-preservation.log', 'Ana çalışma kopyasının SHA-256 kontrolü')} · {link('../../../backups/studio-world-release-20261123/verification.log', 'Yedek doğrulaması')}</li>
<li>{link('terminal-live.log', 'Canlı model koşuları')} · {link('terminal-final-five.log', 'Son sahne üretimi')} · {link('terminal-final-physics.log', 'Unreal playtest terminali')} · {link('terminal-same-starts.log', 'Başlangıç ve politika eşleşmesi')}</li>
<li>{link('terminal-python-release.log', 'Python kontrolleri')} · {link('terminal-studio-backend.log', 'Studio senaryo kontrolleri')} · {link('engine-automation-release.log', 'Unreal otomasyon terminali')} · {link('import-world-dressing.json', '12 CC0 modelin kaynak ve Unreal yolları')}</li>
<li>{link('terminal-renders.log', 'Unreal genel görüntü kayıtları')} · {link('terminal-renders-player.log', 'Oyuncu kamerası kayıtları')} · {link('terminal-camp-reframe.log', 'Son kamp görüntüsü')} · {link('../../../route-crossing-20261123/KARSILASTIRMA.html', 'Önceki rapor')}</li>
<li>{link('terminal-studio-crossing.log', 'Tarayıcıdan köprü önizlemesi ve geri alma')} · {link('terminal-extra-connected.log', 'Keşif çiziminin canlı model koşusu')} · {link('terminal-physics-extra-verified.log', 'Keşif çiziminin son Unreal koşusu')}</li>
<li>{link('terminal-route-warning.log', 'Tarayıcıda kesik rota uyarısı')} · {link('terminal-scene-fingerprints.log', 'Son doğrulamada aynı kalan beş sahne')}</li>
</ul>
<p>Codex, bağlı Unreal MCP üzerinden salt okunur <code>get_current_level</code> çağrısında <code>/Game/SketchWorld/Maps/Demo</code> yanıtını aldı.{editor_detail}</p>
{editor_capture}
</section>
</main><footer><div class="wrap">Bu sonuçlar gösterilen çizimler ve kaydedilen başlangıçlar için geçerlidir.</div></footer></html>"""


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("evidence", type=Path)
    parser.add_argument("previous", type=Path)
    args = parser.parse_args()
    out = args.evidence / "SONUC.html"
    out.write_text(build(args.evidence, args.previous), encoding="utf-8")
    print(out.resolve(), flush=True)


if __name__ == "__main__":
    main()
