"""Fifth Chromium walk-through (R-28 light Frankenstein lab theme + layout fixes), against the real app on :3017.

Same flow as validate_ui4.py (R-18, R-19c: drawing v3-A (code-drawn) -> CV -> inspector -> confirm -> terrain look ->
build -> forest look -> real Unreal render -> real playtest r1 -> Show in Unreal Editor (if it answers) -> revision v3-B ->
apply -> playtest r2), plus R-28 measurements in EN and TR:
  light palette (page background luminance), display font on section titles only, a lightning icon on the active step,
  the six stitched-on parts in the header and which of them are lit by real results, page height and the top of the
  World / Revise panels, the playtest table (no horizontal clipping, "jumps" visible, header lines), variant card
  labels on one line, a first-step state instead of a blank world view, and WCAG AA text contrast of every visible,
  enabled text element.
The measurements are written even when a check fails, so the same script records the 'before' UI.
Screenshots + ui5_result.json: the folder in STUDIO_VALIDATION_OUT, default apps/studio/validation/ui5/.
Exit 0 only when every check passes and the page has no errors. Needs the built Unreal project and the app on :3017.
"""
import json
import os
import sys
import time
from pathlib import Path

from playwright.sync_api import sync_playwright

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
OUT = Path(os.environ.get("STUDIO_VALIDATION_OUT") or HERE / "validation/ui5"); OUT.mkdir(parents=True, exist_ok=True)
SESSIONS = ROOT / "runtime/studio_sessions"
SCENES = ROOT / "unreal/SketchWorld/Content/Scenes"
TERRAIN_LOOK, FOREST_LOOK = "autumn", "pine"
# R-28.3 "reachable without long scrolling" at a 1600 x 1000 window: World starts inside the first screen,
# Revise within 1.5 screens, the whole page under 2 screens (the 19 Nov UI: 2,437 px after a playtest).
WORLD_TOP_MAX, REVISE_TOP_MAX, PAGE_MAX = 1000, 1500, 2000

MEASURE = r"""
(() => {
  const top = el => el ? Math.round(el.getBoundingClientRect().top + window.scrollY) : null;
  const titles = Array.from(document.querySelectorAll('.serif'));
  const title = t => titles.find(e => e.textContent.trim() === t) || null;
  // rendered text lines of an element: distinct line-box tops of its text (independent of padding and row height)
  const lines = el => { const r = document.createRange(); r.selectNodeContents(el);
                        const tops = Array.from(r.getClientRects()).filter(x => x.width > 0).map(x => Math.round(x.top));
                        return tops.filter((t, i) => !tops.slice(0, i).some(u => Math.abs(u - t) < 4)).length; };
  const m = {};
  m.page_height = document.documentElement.scrollHeight;
  const bg = getComputedStyle(document.body).backgroundColor; m.body_bg = bg;
  m.title_font = titles.length ? getComputedStyle(titles[0]).fontFamily : null;
  m.body_font = getComputedStyle(document.body).fontFamily;
  m.titles = {};
  for (const [k, en, tr] of [['world', 'World', 'Dünya'], ['playtest', 'Playtest', 'Gerçek fizik testi'], ['revise', 'Revise by drawing', 'Çizerek geliştir']])
    m.titles[k] = top(title(en) || title(tr));
  m.zap_on_active_step = !!document.querySelector('.stepitem.current svg');
  m.parts = Array.from(document.querySelectorAll('[id^="part-"]')).map(e => [e.id.slice(5), e.className.includes('done') ? 'done' : e.className.includes('running') ? 'running' : 'idle']);
  const res = document.querySelector('#results');
  if (res) {
    const box = res.getBoundingClientRect();
    const cells = Array.from(res.querySelectorAll('th, td'));
    const jumps = cells.find(c => ['jumps', 'zıplama'].includes(c.textContent.trim()));
    m.table = { clipped: res.scrollWidth > res.clientWidth + 1, container_w: Math.round(box.width), table_w: res.scrollWidth,
                jumps_visible: !!jumps && jumps.getBoundingClientRect().right <= box.right + 1,
                header_max_lines: Math.max(...Array.from(res.querySelectorAll('th')).map(lines)),
                header_cells: Array.from(res.querySelectorAll('th')).map(h => h.textContent.trim()) };
  }
  const labels = Array.from(document.querySelectorAll('.vcard')).map(c => c.querySelector('.rt-Text, p, span')).filter(Boolean);
  m.variant_labels = labels.map(l => [l.textContent.trim(), lines(l)]);
  m.variant_card_px = Array.from(document.querySelectorAll('.vcard img')).slice(0, 1).map(i => Math.round(i.getBoundingClientRect().width))[0] || null;
  const vp = document.querySelector('.viewport');
  m.viewport_h = vp ? Math.round(vp.getBoundingClientRect().height) : null;
  m.blank_empty_view = !!vp && /Nothing here yet\.|Henüz bir şey yok\./.test(vp.innerText) && !document.querySelector('#first-step');
  const fs = document.querySelector('#first-step');
  m.first_step = fs ? fs.innerText.replace(/\s+/g, ' ').trim().slice(0, 160) : null;
  return m;
})()
"""

# WCAG 2.x contrast of every visible, enabled element that directly holds text, against its composited background.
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


def luminance(css):
    nums = [float(x) for x in css[css.index("(") + 1:css.index(")")].replace(",", " ").split()[:3]]
    f = lambda v: v / 12.92 if v <= 0.03928 else ((v + 0.055) / 1.055) ** 2.4
    return 0.2126 * f(nums[0] / 255) + 0.7152 * f(nums[1] / 255) + 0.0722 * f(nums[2] / 255)


def wait_idle(page, timeout):
    t = time.time(); time.sleep(1.5)
    while time.time() - t < timeout:
        if page.locator("text=working…").count() == 0 and page.locator("text=çalışıyor…").count() == 0 and page.locator(".rt-Spinner").count() == 0:
            return round(time.time() - t, 1)
        time.sleep(1)
    raise TimeoutError("still busy")


def img_loaded(page, selector):
    return page.evaluate(f"(() => {{ const i = document.querySelector({json.dumps(selector)}); return i ? [i.complete, i.naturalWidth] : null }})()")


def lang(page, code):
    page.get_by_role("radio", name=code.upper(), exact=True).click(); time.sleep(1.5)


checks, info, measures, contrast = {}, {}, {}, {}
with sync_playwright() as p:
    b = p.chromium.launch(); page = b.new_page(viewport=dict(width=1600, height=1000))
    errors = []; page.on("pageerror", lambda e: errors.append(str(e)))
    t0 = time.time()
    page.goto("http://localhost:3017", wait_until="networkidle"); time.sleep(3)
    body = page.inner_text("body")
    checks["english_labels"] = all(s in body for s in ("Interpret drawing", "Build world", "Start playtest", "Revision timeline", "Inspector"))
    checks["no_reflex_badge"] = page.locator("text=Built with Reflex").count() == 0
    measures["empty_en"] = page.evaluate(MEASURE); contrast["empty_en"] = page.evaluate(CONTRAST)
    page.screenshot(path=str(OUT / "ui5_0_empty.png"), full_page=True)
    lang(page, "tr")
    measures["empty_tr"] = page.evaluate(MEASURE); contrast["empty_tr"] = page.evaluate(CONTRAST)
    page.screenshot(path=str(OUT / "ui5_0_empty_tr.png"), full_page=True)
    lang(page, "en")

    page.get_by_role("button", name="Drawing v3-A (curved river, code-drawn)").click(); time.sleep(3)
    page.get_by_role("button", name="Interpret drawing").click(); info["interpret_s"] = wait_idle(page, 120)
    center_w = page.evaluate("(() => document.querySelector('.layout').children[1].getBoundingClientRect().width)()")
    checks["center_at_least_900px"] = center_w >= 900; info["center_px"] = round(center_w)
    page.locator("#ent-river_1").click(); time.sleep(1.5)
    river_text = page.locator("#inspector").inner_text()
    page.locator("#ent-lake_1").click(); time.sleep(1.5)
    lake_text = page.locator("#inspector").inner_text()
    checks["inspector_polyline_and_polygon"] = "polyline" in river_text and "polygon" in lake_text
    measures["interpreted_en"] = page.evaluate(MEASURE)
    page.screenshot(path=str(OUT / "ui5_1a_flagged.png"), full_page=True)
    page.locator("#confirm-forest_1").click(); time.sleep(1.5)
    checks["confirmation_clicked"] = page.locator("#confirm-forest_1").count() == 0
    page.locator(f"#card-terrain-{TERRAIN_LOOK}").click(); time.sleep(1.5)
    checks["variant_card_selected"] = "selected" in (page.locator(f"#card-terrain-{TERRAIN_LOOK}").get_attribute("class") or "")
    page.screenshot(path=str(OUT / "ui5_1_choices.png"), full_page=True)

    page.get_by_role("button", name="Build world").click(); time.sleep(2)
    page.locator(f"#card-forest-{FOREST_LOOK}").click(); time.sleep(1.5)
    sess = max((d for d in SESSIONS.iterdir() if d.is_dir() and not d.name.endswith("_rev")), key=lambda d: d.stat().st_mtime)
    info["session"] = sess.name

    page.get_by_role("button", name="Render in Unreal").click(); info["render_s"] = wait_idle(page, 300)
    loaded = img_loaded(page, ".viewport img"); checks["render_image_loaded"] = bool(loaded) and loaded[0] and loaded[1] > 0
    rscene = json.loads((SCENES / f"studio_{sess.name}_render.json").read_text(encoding="utf-8"))
    looks = {e["id"]: e.get("variant") for e in rscene["entities"] if e["type"] in ("terrain", "forest")}
    checks["render_scene_has_chosen_looks"] = looks.get("terrain_1") == TERRAIN_LOOK and looks.get("forest_1") == FOREST_LOOK
    info["render_scene_looks"] = looks
    page.screenshot(path=str(OUT / "ui5_2_render.png"), full_page=True)

    page.get_by_role("button", name="Start playtest").click(); time.sleep(3); info["playtest_r1_s"] = wait_idle(page, 900)
    tl = page.locator("#timeline").inner_text()
    checks["badge_r1"] = "r1" in tl and any(w in tl for w in ("crossed", "fell at", "timeout"))
    measures["playtest_en"] = page.evaluate(MEASURE); contrast["playtest_en"] = page.evaluate(CONTRAST)
    page.screenshot(path=str(OUT / "ui5_3_playtest_r1.png"), full_page=True)

    editor_btn = page.get_by_role("button", name="Show in Unreal Editor")
    info["editor_reachable"] = editor_btn.is_enabled()
    if info["editor_reachable"]:
        editor_btn.click(); info["editor_s"] = wait_idle(page, 300)
        loaded = img_loaded(page, ".viewport img")
        checks["editor_image_loaded"] = bool(loaded) and loaded[0] and loaded[1] > 0
        info["editor_note"] = page.locator("text=Unreal Editor viewport capture").first.inner_text() if page.locator("text=Unreal Editor viewport capture").count() else ""
        checks["editor_verified"] = "verified=True" in info["editor_note"]
        measures["editor_en"] = page.evaluate(MEASURE)
        page.screenshot(path=str(OUT / "ui5_4_editor.png"), full_page=True)
    else:
        info["editor_reason"] = page.locator("#editor-reason").inner_text() if page.locator("#editor-reason").count() else ""

    page.get_by_role("button", name="Example: Drawing v3-B (code-drawn)").click(); info["revision_s"] = wait_idle(page, 300)
    amb = page.locator("#ambiguous").count() > 0
    checks["ambiguity_shown"] = amb or page.locator("#no-ambiguous").count() > 0
    info["ambiguous_list"] = page.locator("#ambiguous").inner_text() if amb else "No ambiguous matches."
    if amb:
        page.locator("#matches-checked").click(); time.sleep(1)
    kept = page.locator("#preserved").inner_text() if page.locator("#preserved").count() else ""
    checks["choices_listed_as_kept"] = "terrain_1.variant (user_choice)" in kept and "forest_1.variant (user_choice)" in kept
    info["kept"] = kept
    page.screenshot(path=str(OUT / "ui5_5_revision.png"), full_page=True)
    page.get_by_role("button", name="Apply patch").click(); time.sleep(2)
    page.get_by_role("button", name="Start playtest").click(); time.sleep(3); info["playtest_r2_s"] = wait_idle(page, 900)
    items = page.locator("#timeline .tl")
    badges = [items.nth(i).inner_text().replace("\n", " ") for i in range(items.count())]
    info["timeline"] = badges
    checks["two_badges"] = len(badges) >= 2 and sum(1 for x in badges if "not tested" not in x) >= 2
    measures["final_en"] = page.evaluate(MEASURE); contrast["final_en"] = page.evaluate(CONTRAST)
    page.screenshot(path=str(OUT / "ui5_6_playtest_r2.png"), full_page=True)

    lang(page, "tr")
    checks["tr_toggle"] = page.get_by_role("button", name="Dünyayı oluştur").count() == 1 and page.locator("text=Revizyon zaman çizelgesi").count() == 1
    measures["final_tr"] = page.evaluate(MEASURE); contrast["final_tr"] = page.evaluate(CONTRAST)
    page.screenshot(path=str(OUT / "ui5_7_tr.png"), full_page=True)
    info["total_s"] = round(time.time() - t0, 1)
    b.close()

# ---- R-28 checks from the measurements ----
e0, t0m, fe, ft, pe = measures["empty_en"], measures["empty_tr"], measures["final_en"], measures["final_tr"], measures["playtest_en"]
checks["r28_light_background"] = luminance(e0["body_bg"]) >= 0.80
checks["r28_display_font_titles_only"] = bool(e0["title_font"]) and "Grenze" in e0["title_font"] and "Grenze" not in e0["body_font"]
checks["r28_zap_on_active_step"] = e0["zap_on_active_step"] and fe["zap_on_active_step"]
parts_final = dict(fe["parts"])
checks["r28_six_parts"] = [k for k, _ in e0["parts"]] == ["cv", "sam", "gemma", "unreal", "ppo", "mcp"] and all(s == "idle" for _, s in e0["parts"])
checks["r28_parts_lit_by_results"] = (dict(measures["interpreted_en"]["parts"]).get("cv") == "done" and parts_final.get("unreal") == "done"
                                      and parts_final.get("ppo") == "done" and parts_final.get("sam") == "idle"
                                      and (parts_final.get("mcp") == "done") == bool(info.get("editor_reachable")))
for name, m in (("playtest_en", pe), ("final_en", fe), ("final_tr", ft)):
    checks[f"r28_height_{name}"] = (m["page_height"] <= PAGE_MAX and (m["titles"]["world"] or 1e9) <= WORLD_TOP_MAX
                                    and (m["titles"]["revise"] or 1e9) <= REVISE_TOP_MAX)
    tb = m.get("table") or {}
    checks[f"r28_table_{name}"] = bool(tb) and not tb["clipped"] and tb["jumps_visible"] and tb["header_max_lines"] <= 2
for name, m in (("en", measures["interpreted_en"]), ("tr", ft)):
    checks[f"r28_variant_labels_one_line_{name}"] = bool(m["variant_labels"]) and all(n == 1 for _, n in m["variant_labels"])
checks["r28_first_step_state"] = all(m["first_step"] and not m["blank_empty_view"] and m["viewport_h"] <= 380 for m in (e0, t0m))
checks["r28_contrast_aa"] = all(c["failing"] == 0 for c in contrast.values())

ok = all(checks.values()) and not errors
result = dict(ok=ok, checks=checks, page_errors=errors, **info, measures=measures, contrast=contrast)
(OUT / "ui5_result.json").write_text(json.dumps(result, indent=2, ensure_ascii=False), encoding="utf-8")
print(json.dumps(dict(ok=ok, failed=[k for k, v in checks.items() if not v], page_errors=errors, total_s=info.get("total_s")), ensure_ascii=False))
sys.exit(0 if ok else 1)
