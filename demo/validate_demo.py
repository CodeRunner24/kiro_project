"""R-27/R-29: check the recorded demo in a fresh headless Chromium session, served locally under the Pages sub-path.

    python demo/validate_demo.py

Builds into runtime/demo_serve/kiro_project, serves runtime/demo_serve with python -m http.server on 127.0.0.1:8790
(another free port if 8790 is busy; never 3000/8000/3017/8017/8001), opens /kiro_project/ in a new browser and a new
context (no storage), clicks every step and Next, and writes screenshots + validate_result.json to demo/validation/.
R-29 adds the monster-lab checks: four bulbs, the bubble and crossing meter equal data.json, the monster state, one
visible primary action, Lab notes closed by default and holding every result chip, one screen at 1600x1000, WCAG AA.
Exit 0 only if every check passes and there are no page errors, console errors or failed requests.
"""
import datetime
import json
import pathlib
import socket
import subprocess
import sys
import time
import urllib.request

from playwright.sync_api import sync_playwright

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE))
import build_demo  # noqa: E402

SERVE = ROOT / "runtime" / "demo_serve"
SITE = SERVE / "kiro_project"
OUT = HERE / "validation"
AVOID = {3000, 8000, 3017, 8017, 8001}
H264 = 'video/mp4; codecs="avc1.42E01E"'
PLAY = """async (k) => {
    const v = document.querySelectorAll('#panel video')[k];
    if (v.readyState < 1) await new Promise((ok, bad) => { v.addEventListener('loadedmetadata', ok, {once: true});
        v.addEventListener('error', () => bad(new Error('video error')), {once: true}); v.load(); });
    v.muted = true; await v.play();
    const t0 = performance.now();
    while (v.currentTime < 0.5 && performance.now() - t0 < 8000) await new Promise(r => setTimeout(r, 100));
    v.pause();
    const out = {duration_s: v.duration, width: v.videoWidth, height: v.videoHeight, played_to_s: v.currentTime};
    v.currentTime = 0; return out; }"""
# R-29 per-step state of the monster-lab page
STATE = """() => {
  const vis = e => e && e.checkVisibility({checkOpacity: true, checkVisibilityCSS: true});
  const g = document.getElementById('gauge');
  return {
    bulbs_now: Array.from(document.querySelectorAll('.bulb.now')).map(b => b.id),
    bubble: document.getElementById('bubble').textContent.replace(/\\s+/g, ' ').trim(),
    gauge: g ? {k: g.dataset.k, n: g.dataset.n, gnum: g.querySelector('.gnum').textContent} : null,
    kn: Array.from(document.querySelectorAll('#kn .num')).map(n => [n.textContent, n.nextElementSibling.textContent]),
    monster: document.getElementById('monster').className,
    tags: Object.fromEntries(Array.from(document.querySelectorAll('.ptag')).map(t => [t.id, t.className])),
    primaries: Array.from(document.querySelectorAll('.primary')).filter(vis).map(b => b.id),
    notes_expanded: document.getElementById('lab-notes-toggle').getAttribute('aria-expanded'),
    notes_hidden: document.getElementById('lab-notes-body').hidden,
    results_outside_notes: Array.from(document.querySelectorAll('#panel .result')).filter(r => !r.closest('#lab-notes-body')).length,
    thumbs: document.querySelectorAll('#thumbs .thumb').length,
    thumbs_visible: vis(document.getElementById('thumbs')) || false,
    img_srcs: Array.from(document.querySelectorAll('#panel img')).map(i => i.getAttribute('src')),
    scroll_height: document.documentElement.scrollHeight,
  };
}"""

# WCAG 2.x contrast (copied from apps/studio/validate_ui5.py)
CONTRAST = r"""
(() => {
  const parse = c => {
    let m = c.match(/rgba?\(([^)]+)\)/);
    if (m) { const p = m[1].split(/[\s,\/]+/).filter(Boolean).map(Number); return [p[0], p[1], p[2], p.length > 3 ? p[3] : 1]; }
    m = c.match(/color\((?:srgb|display-p3)\s+([^)]+)\)/);
    if (m) { const p = m[1].split(/[\s\/]+/).filter(Boolean).map(Number); return [p[0] * 255, p[1] * 255, p[2] * 255, p.length > 3 ? p[3] : 1]; }
    return [0, 0, 0, 0];
  };
  const blend = (top, under) => { const a = top[3]; return [0, 1, 2].map(i => top[i] * a + under[i] * (1 - a)).concat(1); };
  const lum = c => { const f = v => { v /= 255; return v <= 0.03928 ? v / 12.92 : Math.pow((v + 0.055) / 1.055, 2.4); };
                     return 0.2126 * f(c[0]) + 0.7152 * f(c[1]) + 0.0722 * f(c[2]); };
  const background = el => {
    const layers = [];
    for (let e = el; e; e = e.parentElement) { const c = parse(getComputedStyle(e).backgroundColor); if (c[3] > 0) { layers.push(c); if (c[3] >= 1) break; } }
    let out = [255, 255, 255, 1];
    for (let i = layers.length - 1; i >= 0; i--) out = blend(layers[i], out);
    return out;
  };
  const opacity = el => { let o = 1; for (let e = el; e; e = e.parentElement) o *= parseFloat(getComputedStyle(e).opacity); return o; };
  const fails = []; let n = 0;
  for (const el of document.body.querySelectorAll('*')) {
    if (!Array.from(el.childNodes).some(t => t.nodeType === 3 && t.textContent.trim())) continue;
    if (['SCRIPT', 'STYLE', 'NOSCRIPT', 'OPTION'].includes(el.tagName)) continue;
    if (el.closest('[disabled], [data-disabled], [aria-disabled="true"], [aria-hidden="true"]')) continue;
    if (!el.checkVisibility({ checkOpacity: true, checkVisibilityCSS: true })) continue;
    const r = el.getBoundingClientRect(); if (r.width < 1 || r.height < 1) continue;
    const s = getComputedStyle(el); const bg = background(el);
    const fg = blend(blend(parse(s.color), bg), bg); const o = opacity(el); const eff = [0, 1, 2].map(i => fg[i] * o + bg[i] * (1 - o));
    const L1 = lum(eff), L2 = lum(bg); const ratio = (Math.max(L1, L2) + 0.05) / (Math.min(L1, L2) + 0.05);
    const size = parseFloat(s.fontSize), bold = parseInt(s.fontWeight) >= 700;
    const need = size >= 24 || (size >= 18.66 && bold) ? 3 : 4.5; n++;
    if (ratio < need) fails.push({ text: el.textContent.trim().slice(0, 40), ratio: Math.round(ratio * 100) / 100, need, color: s.color, bg: 'rgb(' + bg.slice(0, 3).map(Math.round).join(',') + ')' });
  }
  fails.sort((a, b) => a.ratio - b.ratio);
  return { checked: n, failing: fails.length, worst: fails.slice(0, 10) };
})()
"""


def free_port(preferred=8790):
    for port in [preferred] + list(range(8791, 8820)):
        if port in AVOID:
            continue
        with socket.socket() as s:
            try:
                s.bind(("127.0.0.1", port))
                return port
            except OSError:
                continue
    raise SystemExit("no free port in 8790..8819")


def norm(s):
    return " ".join(s.split())


def expected_mood(step):
    if step["id"] == "draw":
        return "asleep"
    if "gauge" not in step:
        return "awake"
    return "happy" if all(l["k"] == l["n"] for l in step["gauge"]["lines"]) else "worried"


def main():
    t0 = time.perf_counter()
    data = build_demo.build(SITE)
    port = free_port()
    server = subprocess.Popen([sys.executable, "-m", "http.server", str(port), "--bind", "127.0.0.1", "--directory", str(SERVE)],
                              stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    base = f"http://127.0.0.1:{port}/kiro_project/"
    for _ in range(50):
        try:
            urllib.request.urlopen(base, timeout=1).read()
            break
        except OSError:
            time.sleep(0.2)
    OUT.mkdir(exist_ok=True)
    for old in OUT.glob("*.png"):
        old.unlink()
    checks, steps_out = {}, []
    page_errors, console_errors, failed_requests, bad_responses = [], [], [], []
    stage_of = {sid: st["id"] for st in data["stages"] for sid in st["steps"]}
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch()
            context = browser.new_context(viewport=dict(width=1600, height=1000))  # fresh session: no storage state
            page = context.new_page()
            page.on("pageerror", lambda e: page_errors.append(str(e)))
            page.on("console", lambda m: console_errors.append(m.text) if m.type == "error" else None)
            page.on("requestfailed", lambda r: failed_requests.append({"url": r.url, "error": r.failure}))
            page.on("response", lambda r: bad_responses.append({"url": r.url, "status": r.status}) if r.status >= 400 else None)
            page.goto(base, wait_until="networkidle")
            page.wait_for_selector("body[data-ready='1']", timeout=15000)
            page.evaluate("document.fonts.ready.then(() => true)")
            banner = page.inner_text("#recorded-banner")
            checks["banner_starts_with_recorded_demo"] = banner.startswith("Recorded demo")
            checks["banner_matches_data"] = banner == data["banner"]
            ids = [s["id"] for s in data["steps"]]
            checks["stepper_has_all_steps"] = page.locator(".stepitem").count() == len(ids)
            checks["four_bulbs"] = all(page.locator(f"#bulb-{b}").count() == 1 for b in ("draw", "life", "test", "fix")) \
                and page.locator(".bulb").count() == 4
            checks["run_it_link"] = page.get_attribute("#run-it", "href") == data["run_it_url"]
            checks["wall_background"] = page.evaluate("getComputedStyle(document.body).backgroundColor") == "rgb(238, 242, 230)"
            checks["display_font_on_title"] = "Creepster" in page.evaluate("getComputedStyle(document.querySelector('.apptitle')).fontFamily")
            fonts = page.evaluate("document.fonts.ready.then(() => ['Creepster', 'Fredoka', 'Patrick Hand'].map("
                                  "f => document.fonts.check('20px \"' + f + '\"')))")
            checks["display_font_loaded"] = all(fonts)
            checks["body_font_plain"] = "Fredoka" in page.evaluate("getComputedStyle(document.querySelector('.steptext')).fontFamily") \
                and "Patrick Hand" in page.evaluate("getComputedStyle(document.querySelector('.bubble')).fontFamily")
            for n, (sid, step) in enumerate(zip(ids, data["steps"]), 1):
                page.click(f"#step-{sid}")
                page.wait_for_function(f"document.getElementById('panel').dataset.step === '{sid}'")
                page.wait_for_function("Array.from(document.querySelectorAll('#panel img')).every(i => i.complete)", timeout=20000)
                imgs = page.evaluate("Array.from(document.querySelectorAll('#panel img')).map(i => [i.getAttribute('src'), i.naturalWidth])")
                results = page.evaluate("Array.from(document.querySelectorAll('#panel .result')).map(r => { const id = r.querySelector('.runid');"
                                        " const a = r.querySelector('a'); const m = r.querySelector('.rmeta');"
                                        " return [id ? id.textContent.trim() : '', a ? a.href : '', m ? m.textContent : ''] })")
                active = page.evaluate("Array.from(document.querySelectorAll('.stepitem.current')).map(b => b.id)")
                st = page.evaluate(STATE)
                aa = page.evaluate(CONTRAST)
                video_checks = []
                for k, artifact in enumerate(step["artifacts"]):
                    if artifact["kind"] != "video":
                        continue
                    if len(step["artifacts"]) > 1:
                        page.click(f"#thumbs [data-art-index='{k}']")
                    src, can_play, poster, preload, controls = page.locator("#panel video").evaluate(
                        f"v => [v.querySelector('source').getAttribute('src'), v.canPlayType('{H264}'), "
                        "v.getAttribute('poster') || '', v.getAttribute('preload'), v.controls]")
                    r = context.request.get(base + src)
                    body = r.body()
                    expected = data["files"][src[2:]]["bytes"]
                    # only try to decode when the browser says it can; otherwise the poster (contact sheet) is what the user sees
                    playback = page.evaluate(PLAY, 0) if can_play else None
                    video_checks.append({"src": src, "status": r.status, "bytes": len(body), "expected_bytes": expected,
                                         "can_play_h264": can_play, "poster": poster, "preload": preload, "controls": controls,
                                         "playback": playback})
                if video_checks and len(step["artifacts"]) > 1:
                    page.click("#thumbs [data-art-index='0']")
                shot = OUT / f"{n:02d}_{sid}.png"
                page.screenshot(path=str(shot), full_page=True)
                mood = expected_mood(step)
                g = step.get("gauge")
                classes = st["monster"].split()
                monster_ok = f"mood-{mood}" in classes
                if sid == "draw":
                    monster_ok = monster_ok and st["tags"]["part-hand"] == "ptag now"
                if sid == "fall":
                    monster_ok = monster_ok and st["tags"]["part-legs"] == "ptag fail" and "legs-fail" in classes
                s_checks = {
                    "active_is_this_step": active == [f"step-{sid}"],
                    "bulb_is_stage": st["bulbs_now"] == [f"bulb-{stage_of[sid]}"],
                    "images_present": all(a["url"] in st["img_srcs"] for a in step["artifacts"] if a["kind"] == "image"),
                    "images_loaded": all(w > 0 for _, w in imgs),
                    "results_present": len(results) == len(step["facts"]),
                    "every_result_has_run_id": all(rid for rid, _, _ in results),
                    # links pinned to the commit the demo was built from, so they show the same file content
                    "every_result_links_to_github": all(h.startswith(f"{data['repo_url']}/blob/{data['generated_from_commit']}/") for _, h, _ in results),
                    # 'Run ID' only for IDs read from an artifact; commit dates shown as an upper bound
                    "result_id_label_and_date_wording": len(results) == len(step["facts"]) and all(
                        meta.startswith("Run ID " if f["id_kind"] == "run" else "Source ")
                        and (("recorded on or before " + f["recorded"]["date"]) in meta if f["recorded"]["kind"] == "commit"
                             else ("recorded " + f["recorded"]["date"]) in meta and "on or before" not in meta)
                        for (_, _, meta), f in zip(results, step["facts"])),
                    "videos_http_200_full_size": all(v["status"] == 200 and v["bytes"] == v["expected_bytes"] for v in video_checks),
                    "videos_have_poster_and_controls": all(v["poster"] and v["controls"] and v["preload"] == "metadata" for v in video_checks),
                    "videos_decode_when_supported": all(v["playback"] is None or (v["playback"]["played_to_s"] >= 0.5 and v["playback"]["width"] > 0)
                                                        for v in video_checks),
                    "bubble_matches_data": st["bubble"] == norm(step["bubble"]["lead"] + " " + step["bubble"]["text"]),
                    "gauge_matches_data": (st["gauge"] is None and not st["kn"]) if not g else (
                        st["gauge"] == {"k": str(g["lines"][0]["k"]), "n": str(g["lines"][0]["n"]),
                                        "gnum": f"{g['lines'][0]['k']} of {g['lines'][0]['n']}"}
                        and st["kn"] == [[f"{l['k']}/{l['n']}", l["label"]] for l in g["lines"]]),
                    "monster_state": monster_ok,
                    "one_primary_visible": len(st["primaries"]) == 1,
                    "lab_notes_closed": st["notes_expanded"] == "false" and st["notes_hidden"] is True,
                    "results_in_lab_notes": st["results_outside_notes"] == 0,
                    "thumbs_cover_artifacts": (st["thumbs"] == len(step["artifacts"]) and st["thumbs_visible"]) if len(step["artifacts"]) > 1 and sid != "codex-mcp"
                    else not st["thumbs_visible"],
                    "fits_one_screen": st["scroll_height"] <= 1000,
                    "contrast_aa": aa["failing"] == 0,
                }
                extra = {}
                if sid == "codex-mcp":
                    panels = page.locator("#media[data-kind='compare'] .fig")
                    s_checks["before_and_after_visible"] = panels.count() == 2 and all(panels.nth(k).is_visible() for k in range(2))
                    s_checks["each_plot_has_its_own_run_id"] = panels.locator(".runid").all_text_contents() == [a["run_id"] for a in step["artifacts"]]
                    enlarge = page.get_by_role("button", name="Enlarge: " + step["artifacts"][1]["label"])
                    enlarge.press("Enter")
                    s_checks["after_plot_zoom_opens_from_keyboard"] = page.is_visible("#zoom") and page.get_attribute("#zoom img", "src") == step["artifacts"][1]["url"]
                    page.keyboard.press("Escape")
                if sid == "fall":
                    page.click("#lab-notes-toggle")
                    page.wait_for_selector("#lab-notes-body:not([hidden])")
                    chips = page.evaluate("Array.from(document.querySelectorAll('#lab-notes-body .result')).map(r => r.checkVisibility())")
                    s_checks["lab_notes_open_shows_every_chip"] = len(chips) == len(step["facts"]) and all(chips)
                    extra["contrast_lab_notes_open"] = page.evaluate(CONTRAST)
                    s_checks["contrast_aa_lab_notes_open"] = extra["contrast_lab_notes_open"]["failing"] == 0
                    page.screenshot(path=str(OUT / f"{n:02d}b_fall_lab_notes.png"), full_page=True)
                    page.click("#lab-notes-toggle")
                    s_checks["lab_notes_close_again"] = page.evaluate("document.getElementById('lab-notes-body').hidden")
                steps_out.append({"n": n, "step": sid, "screenshot": shot.name, "images": len(imgs), "results": len(results),
                                  "videos": video_checks, "state": {k: v for k, v in st.items() if k != "img_srcs"},
                                  "contrast": aa, **extra, "checks": s_checks})
                for key, v in s_checks.items():
                    checks[f"{sid}.{key}"] = v
            # Next button walk from the first step
            page.click(f"#step-{ids[0]}")
            seen = [page.evaluate("document.getElementById('panel').dataset.step")]
            for _ in ids[1:]:
                page.click("#next")
                seen.append(page.evaluate("document.getElementById('panel').dataset.step"))
            checks["next_walks_all_steps_in_order"] = seen == ids
            checks["next_hidden_and_run_it_primary_on_last_step"] = (not page.is_visible("#next")) and page.is_visible("#run-it-primary") \
                and page.get_attribute("#run-it-primary", "href") == data["run_it_url"]
            page.click("#prev")
            checks["prev_goes_back"] = page.evaluate("document.getElementById('panel').dataset.step") == ids[-2]
            # zoom on click of the big image
            page.click(f"#step-{ids[0]}")
            page.click("#media img")
            checks["image_zoom_opens"] = page.is_visible("#zoom")
            page.click("#zoom")
            checks["image_zoom_closes"] = not page.is_visible("#zoom")
            # deep link to a step in a second fresh context
            ctx2 = browser.new_context(viewport=dict(width=1600, height=1000))
            p2 = ctx2.new_page()
            p2.on("pageerror", lambda e: page_errors.append(str(e)))
            p2.goto(base + "#fall", wait_until="networkidle")
            p2.wait_for_selector("body[data-ready='1']")
            checks["deep_link_opens_step"] = p2.evaluate("document.getElementById('panel').dataset.step") == "fall"
            ctx2.close()
            version = browser.version
            browser.close()
    finally:
        server.terminate()
        server.wait(timeout=10)
    checks["no_page_errors"] = not page_errors
    checks["no_console_errors"] = not console_errors
    checks["no_http_errors"] = not bad_responses
    # Chromium cancels a media element's request once it has what preload/playback needs, or when the step changes and the
    # <video> is removed; such net::ERR_ABORTED on an .mp4 that was served in full (HTTP 200, right size) is not a failure.
    served = {base + v["src"] for s in steps_out for v in s["videos"] if v["status"] == 200 and v["bytes"] == v["expected_bytes"]}
    media_aborts = [r for r in failed_requests if r["error"] == "net::ERR_ABORTED" and r["url"] in served]
    failed_requests = [r for r in failed_requests if r not in media_aborts]
    checks["no_failed_requests"] = not failed_requests
    ok = all(checks.values())
    h264 = sorted({v["can_play_h264"] for s in steps_out for v in s["videos"]})
    result = {
        "requirement": "R-27, R-29", "ok": ok, "date": datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "url": base, "port": port, "browser": f"Playwright Chromium {version} (headless, new browser + new context, no storage)",
        "viewport": [1600, 1000], "built_from_commit": data["generated_from_commit"], "banner": data["banner"],
        "checks_passed": sum(checks.values()), "checks_total": len(checks), "checks": checks,
        "counts": {"steps": len(steps_out), "images": sum(s["images"] for s in steps_out), "results": sum(s["results"] for s in steps_out),
                   "videos": sum(len(s["videos"]) for s in steps_out)},
        "h264_can_play_type": h264,
        "h264_note": "canPlayType('" + H264 + "') as reported by this browser ('' = cannot decode H.264: the page then shows the poster "
                     "(contact sheet) and a download link). Recorded as-is.",
        "steps": steps_out, "page_errors": page_errors, "console_errors": console_errors,
        "failed_requests": failed_requests, "http_errors": bad_responses,
        "media_requests_aborted_by_browser": media_aborts,
        "wall_s": round(time.perf_counter() - t0, 1),
    }
    (OUT / "validate_result.json").write_text(json.dumps(result, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"{'PASS' if ok else 'FAIL'} {result['checks_passed']}/{result['checks_total']} checks, page errors {len(page_errors)}, "
          f"console errors {len(console_errors)}, failed requests {len(failed_requests)} (+{len(media_aborts)} media aborts after a full 200), "
          f"HTTP errors {len(bad_responses)}, h264 canPlayType {h264}, {result['wall_s']} s, {result['browser']}")
    for k, v in checks.items():
        if not v:
            print("  failed:", k)
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
