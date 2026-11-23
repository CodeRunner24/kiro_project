"""Aggregate overnight report (R-07, R-08): experiments/report_v3/RAPOR.html (Turkish, offline, images embedded) + hash_check.json.

Every number is read from the experiments' committed JSON artifacts; nothing is typed in by hand. The hash check proves the
experiments that existed at the base commit 87f53db are untouched:
  1. `git diff --name-status 87f53db HEAD -- experiments/`: every entry must be 'A' inside a folder that did not exist at 87f53db.
  2. sha256 of every file tracked under experiments/ at 87f53db (`git ls-tree -r 87f53db experiments/`) vs the working tree
     (git blob content, so Windows line-ending conversion does not count as a change).

    python experiments/report_v3/make_report.py
"""
import base64
import hashlib
import html
import json
import subprocess
from pathlib import Path

import cv2

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
E = ROOT / "experiments"
BASE = "87f53db"


def git(*args, binary=False):
    out = subprocess.run(["git", *args], cwd=ROOT, capture_output=True, check=True).stdout
    return out if binary else out.decode("utf-8")


def hash_check():
    base_dirs = {p.split("/")[1] for p in git("ls-tree", "-d", "--name-only", BASE, "experiments/").split()}
    diff = [l.split("\t") for l in git("diff", "--name-status", BASE, "HEAD", "--", "experiments/").splitlines() if l.strip()]
    bad_diff = [d for d in diff if d[0] != "A" or d[1].split("/")[1] in base_dirs]
    tracked = [l.split(None, 3) for l in git("ls-tree", "-r", BASE, "experiments/").splitlines()]
    mismatches, missing = [], []
    for mode, kind, blob, path in tracked:
        f = ROOT / path
        if not f.is_file():
            missing.append(path); continue
        base_sha = hashlib.sha256(git("cat-file", "blob", blob, binary=True)).hexdigest()
        # Compare what git would store for the working-tree file (applies the same line-ending filter as checkout).
        work_blob = git("hash-object", "--path", path, str(f)).strip()
        work_sha = hashlib.sha256(git("cat-file", "blob", work_blob, binary=True)).hexdigest() if work_blob == blob else \
            hashlib.sha256(f.read_bytes()).hexdigest()
        if work_blob != blob or work_sha != base_sha:
            mismatches.append(dict(path=path, base_sha256=base_sha, work_sha256=work_sha))
    new_dirs = sorted({d[1].split("/")[1] for d in diff})
    res = dict(base=BASE, head=git("rev-parse", "--short", "HEAD").strip(),
               diff_entries=len(diff), diff_all_added_in_new_folders=not bad_diff, diff_violations=bad_diff,
               new_folders={d: sum(1 for x in diff if x[1].split("/")[1] == d) for d in new_dirs},
               base_folders=sorted(base_dirs), files_checked=len(tracked), mismatches=len(mismatches) + len(missing),
               mismatch_list=mismatches, missing_list=missing,
               method="sha256 of the git blob at 87f53db vs sha256 of the working-tree file as git would store it (hash-object --path)")
    (HERE / "hash_check.json").write_text(json.dumps(res, indent=2), encoding="utf-8")
    return res


def J(rel):
    return json.loads((E / rel).read_text(encoding="utf-8"))


def img(rel, caption, width=900):
    p = ROOT / rel; im = cv2.imread(str(p))
    if im is None:
        raise SystemExit(f"missing image {rel}")
    if im.shape[1] > width:
        im = cv2.resize(im, (width, round(im.shape[0] * width / im.shape[1])), interpolation=cv2.INTER_AREA)
    data = base64.b64encode(cv2.imencode(".jpg", im, [cv2.IMWRITE_JPEG_QUALITY, 82])[1].tobytes()).decode()
    return (f"<figure><img src='data:image/jpeg;base64,{data}'><figcaption>{html.escape(caption)}<br><code>{html.escape(rel)}</code>"
            f"</figcaption></figure>")


def link(folder):
    f = E / folder / "RESULTS.html"
    target = f"../{folder}/RESULTS.html" if f.exists() else f"../{folder}/README.md"
    return f"<a href='{target}'>{html.escape(folder)}/{'RESULTS.html' if f.exists() else 'README.md'}</a>"


def main():
    hc = hash_check()
    m = J("drawing_v3/artifacts/measure.json"); a, b, h, idn = m["cv_a"], m["cv_b"], m["hybrid_a"], m["identity_a_to_b"]
    voc = J("drawing_vocab/artifacts/measure.json")["summary"]
    ed = J("editor_live/artifacts/results.json")
    pr = J("playtest_report_v2/artifacts/summary.json")
    pw = J("playtest_report_v2/artifacts/summary_walk.json")
    lv = J("playtest_report_v2/artifacts/level_product.json")
    rj = J("rl_product_jump/artifacts/summary.json")
    vr = J("rl_video_character/artifacts/revb_r2_wide_river/record.json")
    vs = J("rl_video_character/artifacts/revb_r3_bridge_fixed/record.json")
    ui = json.loads((ROOT / "apps/studio/validation/ui4_result.json").read_text(encoding="utf-8"))
    var = J("variants/artifacts/playtest_drawing_3_variants/summary.json")

    def cases(s):
        rows = ""
        for c in s["cases"]:
            for x in c["summary"]:
                t = x.get("success_sim_s") or {}
                rows += (f"<tr><td>{html.escape(c['case'])}</td><td>{html.escape(x['controller'])}</td><td>{html.escape(x['label'])}</td>"
                         f"<td>{x['falls']}</td><td>{t.get('median', '–')}</td><td>{x.get('bridge_crossed_runs', '–')}/{x['runs']}</td></tr>")
        return rows
    level_rows = "".join(f"<tr><td>{html.escape(x['controller'])}</td><td>{html.escape(x['label'])}</td></tr>"
                         for x in (lv.get("summary") or lv.get("result", {}).get("summary") or []))
    jump_rows = "".join(f"<tr><td>{html.escape(r['world'])}</td><td>{html.escape(r['controller'])}</td><td>{r['result']}</td><td>{r['sim_s']}</td>"
                        f"<td>{r['jumps']}</td><td>{'evet' if r['bridge_crossed'] else 'hayır'}</td></tr>" for r in rj["rows"])
    var_rows = "".join(f"<tr><td>{html.escape(n['controller'])}</td><td>{o['result']}, {o['simulation_s']} s</td><td>{n['result']}, {n['simulation_s']} s</td></tr>"
                       for o, n in zip(var["earlier"], var["results"]))
    hc_rows = "".join(f"<tr><td>{html.escape(k)}</td><td>{v}</td></tr>" for k, v in hc["new_folders"].items())
    exps = ["drawing_v3", "drawing_vocab", "variants", "playable_level", "rl_video_character", "editor_live", "rl_product_jump", "playtest_report_v2"]

    page = f"""<!doctype html><html lang="tr"><head><meta charset="utf-8"><title>Sketch World — gece çalışması toplu rapor (v3)</title>
<style>body{{font-family:Segoe UI,Arial,sans-serif;max-width:1000px;margin:24px auto;line-height:1.5;color:#222;padding:0 12px}}
figure{{margin:10px 0}}img{{max-width:100%;border:1px solid #ccc}}figcaption{{font-size:13px;color:#555}}table{{border-collapse:collapse;margin:8px 0}}
td,th{{border:1px solid #bbb;padding:3px 8px;font-size:14px}}code{{background:#f3f3f3}}.note{{background:#fff7e0;border-left:4px solid #e0a800;padding:6px 10px}}</style></head><body>
<h1>Sketch World — gece çalışması toplu rapor (19 Kasım 2026)</h1>
<p class="note">Bütün girdiler <b>kodla çizilmiş ya da elle yazılmış test haritalarıdır</b>; gerçek el çizimi ya da telefon fotoğrafı değildir. Tablolardaki her sayı
ilgili deneyin JSON dosyasından okunur; aksi yazmadıkça her ölçüm tek koşudur. Elle yazılmış referans kontrolcü RL değildir.</p>
<h2>Deneyler</h2><ul>{''.join(f'<li>{link(x)}</li>' for x in exps)}</ul>

<h2>1. Çizim zekâsı v3: kıvrımlı nehir, sınır çokgenleri, kimlik (R-12, R-13, R-14)</h2>
<table><tr><th>Ölçü</th><th>CV ({a['wall_s']} s)</th><th>Hibrit SAM 3.1 + Gemma ({h['wall_s']} s)</th></tr>
<tr><td>Nehir orta çizgisi ort./maks. hata</td><td>{a['river']['centerline_mean_error_m']} / {a['river']['centerline_max_error_m']} m</td><td>{h['river']['centerline_mean_error_m']} / {h['river']['centerline_max_error_m']} m</td></tr>
<tr><td>Nehir genişliği (gerçek {a['river']['true_width_m']} m)</td><td>{a['river']['width_m']} m</td><td>{h['river']['width_m']} m</td></tr>
<tr><td>Orman çokgeni IoU</td><td>{a['forest']['iou_vs_truth']}</td><td>{h['forest']['iou_vs_truth']}</td></tr>
<tr><td>Göl çokgeni IoU</td><td>{a['lake']['iou_vs_truth']}</td><td>{h['lake']['iou_vs_truth']}</td></tr>
<tr><td>Çizim b nehir genişliği (gerçek {b['river']['true_width_m']} m)</td><td>{b['river']['width_m']} m</td><td>–</td></tr></table>
<p>Revizyon a → b kimlik eşleştirmesi: {idn['matches_correct']}/{idn['matches_total']} doğru.</p>
{img('experiments/drawing_v3/artifacts/cv_a/overlay.png', 'CV yorumu: kıvrımlı nehir bandı, orman ve göl çokgenleri, kırmızı rota')}
{img('experiments/drawing_v3/artifacts/render_r2/baseline_unreal.png', 'Unreal Engine 5.8 render, r2 (nehir 9 m)')}

<h2>2. Zengin çizim sözlüğü ve onay bayrakları (R-19a)</h2>
<p>Koşu 2 (aynı görüntü, koşu 1'e bakıldıktan sonra yapılan açıklanmış değişiklikle; bağımsız test değil): {voc['found_same_type']}/{voc['truth_objects']} nesne doğru türle,
yeni türlerde {voc['new_type_found']}/{voc['new_type_objects']}, ortalama kutu IoU {voc['mean_box_iou_found']}, merkez hatası {voc['mean_center_error_m_found']} m;
{voc['unmatched_predictions']} tahmin eşleşmedi, {voc['flagged']} öğe onay istedi, {voc['questions']} soru.</p>

<h2>3. Görünüm seçenekleri ve yeni türler (R-19b)</h2>
{img('experiments/variants/artifacts/variants_v1_perspective/baseline_unreal.png', 'Tüm seçenek grupları (elle yazılmış sahne), Unreal render')}
<p>Kroki 3, yalnız görünüm seçenekleriyle (iş <code>{var['job_id']}</code>, {var['wall_s']} s): sonuç değişmedi.</p>
<table><tr><th>Kontrolcü</th><th>Önce</th><th>Seçeneklerle</th></tr>{var_rows}</table>

<h2>4. Oynanabilir seviye, dünya görünümü, görünür karakter (R-16)</h2>
{img('experiments/playable_level/artifacts/after2_drawing_3/baseline_unreal.png', 'Kroki 3: su gövdesi, ufuk zemini, CC0 süsler, başlangıç/hedef işaretleri')}
{img('experiments/rl_video_character/artifacts/revb_r2_wide_river/contact_sheet.png', f"Animasyonlu Kenney karakteri, geniş nehir r2: {vr['result']} ({vr['simulation_s']} s oyun, {vr['frames']} kare)")}
<p>Köprü düzeltilmiş r3: {vs['result']} ({vs['simulation_s']} s oyun, {vs['frames']} kare). Videolar başsız koşularla aynı sonucu verdi.</p>

<h2>5. Canlı Unreal Editor senkronu (R-15)</h2>
<p>r1: {ed['r1']['applied']['created']} aktör oluşturuldu, doğrulandı={ed['r1']['verified']} ({ed['r1']['wall_s']} s).
r2: {ed['r2']['applied']['updated']} güncellendi, {ed['r2']['applied']['unchanged']} değişmedi, doğrulandı={ed['r2']['verified']} ({ed['r2']['wall_s']} s).
Senkron bir oyun testi değildir.</p>
{img('experiments/editor_live/artifacts/r2_perspective.png', 'Unreal Editor görüntü yakalama, r2 (motorun kendi görüntüsü)')}

<h2>6. Ürün test karakteri: zıplama ve çok koşulu rapor (R-17)</h2>
<p>Tek deterministik koşu, seed 0 ({rj['wall_s']} s):</p>
<table><tr><th>Dünya</th><th>Kontrolcü</th><th>Sonuç</th><th>Oyun s</th><th>Zıplama</th><th>Köprü</th></tr>{jump_rows}</table>
<p>both_jump, kontrolcü başına {pr['runs_per_controller']} koşu, seed {pr['seed']} ({pr['total_wall_s']} s):</p>
<table><tr><th>Durum</th><th>Kontrolcü</th><th>k/N</th><th>Düşme</th><th>Medyan oyun s</th><th>Köprü</th></tr>{cases(pr)}</table>
<p>Yürüyen kontrolcüler (both), {pw['runs_per_controller']} koşu, seed {pw['seed']}:</p>
<table><tr><th>Durum</th><th>Kontrolcü</th><th>k/N</th><th>Düşme</th><th>Medyan oyun s</th><th>Köprü</th></tr>{cases(pw)}</table>
<p>"Bu seviyede eğit" (aynı dünyada eğitildi ve test edildi, genelleme değil):</p><table><tr><th>Kontrolcü</th><th>k/N</th></tr>{level_rows}</table>
{img('experiments/playtest_report_v2/artifacts/drawing_rev_b_r2/db7f9b5deb644d6290c5066ee3e1e69c/result.png', 'Kısa köprü r2: 10 koşu, kırmızı X = düşmeden önceki son zemin')}

<h2>7. Tek ekran Studio (R-18, R-19c)</h2>
<p>Chromium doğrulaması <code>validate_ui4.py</code> (tek koşu, oturum <code>{ui['session']}</code>): {sum(ui['checks'].values())}/{len(ui['checks'])} kontrol geçti,
sayfa hatası {len(ui['page_errors'])}, toplam {ui['total_s']} s. Kullanıcı seçimleri render sahnesinde: {html.escape(json.dumps(ui['render_scene_looks']))};
revizyonda korunanlar: {html.escape(ui['kept'])}. Zaman çizelgesi: {html.escape(' | '.join(ui['timeline']))}.</p>
{img('apps/studio/validation/ui4_1_choices.png', 'Senin seçimlerin: görünüm kartları (küçük resimler gerçek Unreal görüntüleri)')}
{img('apps/studio/validation/ui4_5_revision.png', 'Revizyon: belirsiz eşleşme yok, seçimler korunuyor; editör görüntüsü ortada')}

<h2>8. Mevcut deneylerin değişmediğinin kanıtı</h2>
<p><code>git diff --name-status {hc['base']} {hc['head']} -- experiments/</code>: {hc['diff_entries']} girdi, hepsi 'A' ve 87f53db'de olmayan klasörlerde:
{'evet' if hc['diff_all_added_in_new_folders'] else 'HAYIR'}.</p>
<table><tr><th>Yeni klasör</th><th>Eklenen dosya</th></tr>{hc_rows}</table>
<p>87f53db'de experiments/ altında izlenen {hc['files_checked']} dosyanın sha256'sı çalışma ağacıyla karşılaştırıldı: <b>{hc['mismatches']} uyuşmazlık</b>.
Ayrıntı: <code>experiments/report_v3/hash_check.json</code>.</p>

<h2>Açık işler ve sınırlar</h2><ul>
<li>Gerçek el çizimi ve telefon fotoğrafıyla ölçüm yapılmadı (kullanıcı gerekiyor).</li>
<li>Level Doctor özel ajan oturumu IDE'de kullanıcıyla yapılmadı; iş akışı ajanı yeni MCP araçlarına bağlanamadı (sunucu yeniden başlatılmalı).</li>
<li>Nehir y'de monoton ve sabit genişlikte; tek nehir. Hibrit yol düz renkli girdide orman/gölde zayıf.</li>
<li>Yalnız hedefle keşif (goal-only) RL deneyi ertelendi; öğrenilmiş test karakteri referansı geçmiyor, ona eşit.</li>
<li>Toplanabilir nesneler ve Kiroween gece teması (esnek hedef) yapılmadı.</li></ul>
</body></html>"""
    (HERE / "RAPOR.html").write_text(page, encoding="utf-8")
    print(json.dumps(dict(report_kib=len(page) // 1024, files_checked=hc["files_checked"], mismatches=hc["mismatches"],
                          diff_entries=hc["diff_entries"], all_added_in_new_folders=hc["diff_all_added_in_new_folders"])))


if __name__ == "__main__":
    main()
