"""Sixth Chromium walk-through (R-29 "monster lab", concept M), against the real Studio on :3017 at 1600 x 1000.

Part A (one session): drawing v3-A (code-drawn) -> "Bring it to life" (CV) -> inspector polyline/polygon (Lab notes) ->
confirm forest_1 -> terrain look Autumn -> "Build the world" -> forest look Pine -> real Unreal render -> real playtest r1
-> Show in Unreal Editor (only when the editor answers) -> "Draw the next version" -> example v3-B -> kept choices ->
"Apply patch" -> playtest r2 -> timeline with two badges -> TR.
Part B (new session, same page): the Draw bulb -> drawing 2 (code-drawn) -> life -> build -> playtest r1 -> next version
2-B (wider river) -> apply -> playtest r2 -> if the learned tester fell: worried monster, red legs, "Fix my bridge" ->
fix screen -> "Apply the fix" -> "Test again" -> result r3.
R-29 checks per screen (Lab notes closed): one visible primary button, no visible disabled button outside Lab notes
except the R-14/R-12 "Apply patch" gate, page height <= 1000 px, light wall #EEF2E6, Creepster title, Fredoka UI,
Patrick Hand bubble, bulb = screen, monster mood/part states consistent with the shown results, crossing meter
data-k/data-n = the first k/N line = its number, the learned/reference labels, the synthetic-input tag, WCAG AA contrast.
R-32 checks: 'Haunted'/'Perili' choice cards for terrain and forest, one lightning flash (#zap, <= 1.2 s, once, no
pointer events) and "It's alive!"/"Yaşıyor!" in Creepster after "Build the world", the flash gone after the playtest.
Playtest outcomes (k/N, seeds, fall points, timings) are recorded in ui6_result.json and never asserted.
Screenshots + ui6_result.json: the folder in STUDIO_VALIDATION_OUT, default apps/studio/validation/ui6/.
Exit 0 only when every check passes and the page has no errors. Needs the built Unreal project and the app on :3017.
"""
import json
import os
import re
import sys
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path

from playwright.sync_api import sync_playwright

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
OUT = Path(os.environ.get("STUDIO_VALIDATION_OUT") or HERE / "validation/ui6"); OUT.mkdir(parents=True, exist_ok=True)
SESSIONS = ROOT / "runtime/studio_sessions"
SCENES = ROOT / "unreal/SketchWorld/Content/Scenes"
TERRAIN_LOOK, FOREST_LOOK = "autumn", "pine"
WALL = "rgb(238, 242, 230)"
PAGE_MAX = 1000
EXPECTED_STAGE = dict(draw=0, life=1, test=2, result=2, revise=2, fix=3)

MEASURE = r"""
(() => {
  const vis = e => !!e && e.checkVisibility({ checkOpacity: true, checkVisibilityCSS: true }) && e.getBoundingClientRect().width > 0;
  const ff = e => e ? getComputedStyle(e).fontFamily : null;
  const q = s => document.querySelector(s);
  const m = {};
  const main = q('.m-main');
  m.screen = main ? main.getAttribute('data-screen') : null;
  m.stage = main ? Number(main.getAttribute('data-stage')) : null;
  m.page_height = document.documentElement.scrollHeight;
  m.body_bg = getComputedStyle(document.body).backgroundColor;
  m.wall_bg = q('.lab-wall') ? getComputedStyle(q('.lab-wall')).backgroundColor : null;
  m.title_font = ff(q('.apptitle')); m.body_font = ff(main); m.primary_font = ff(q('#action .primary'));
  m.bubble_font = ff(q('#bubble')); m.bubble_text = q('#bubble') ? q('#bubble').innerText.replace(/\s+/g, ' ').trim() : null;
  m.bubble_class = q('#bubble') ? q('#bubble').className : null;
  m.creepster_texts = Array.from(document.body.querySelectorAll('*')).filter(e => vis(e) && /Creepster/.test(ff(e))
      && Array.from(e.childNodes).some(n => n.nodeType === 3 && n.textContent.trim())).map(e => e.textContent.trim());
  m.bulbs = ['draw', 'life', 'test', 'fix'].map(k => { const b = q('#bulb-' + k); return b ? (b.className.match(/\b(done|now|todo)\b/) || [null])[0] : null; });
  m.monster = q('#monster') ? q('#monster').className : null;
  m.tags = Object.fromEntries(Array.from(document.querySelectorAll('[id^="part-"]')).map(e => [e.id.slice(5), (e.className.match(/\b(off|on|now|fail)\b/) || [null])[0]]));
  const notes = q('#lab-notes-body'); m.notes_open = !!notes;
  const tog = q('#lab-notes-toggle');
  m.notes_toggle = tog ? { expanded: tog.getAttribute('aria-expanded'), text: tog.innerText.replace(/\s+/g, ' ').trim() } : null;
  const prim = Array.from(document.querySelectorAll('.primary')).filter(vis);
  m.primary_count = prim.length; m.primary_text = prim.map(e => e.innerText.trim());
  const gate = !!q('#matches-checked');
  m.disabled_main = Array.from(document.querySelectorAll('button:disabled, button[data-disabled], [role="button"][aria-disabled="true"]'))
      .filter(e => vis(e) && !(notes && notes.contains(e)) && !(gate && e.closest('#action'))).map(e => e.innerText.trim().slice(0, 40));
  const g = q('#gauge');
  m.gauge = g ? { k: g.getAttribute('data-k'), n: g.getAttribute('data-n'), num: g.querySelector('.gnum').innerText.trim(), ok: g.classList.contains('ok') } : null;
  const kn = q('#kn');
  m.kn = kn ? Array.from(kn.querySelectorAll('.num')).map(e => [e.innerText.trim(), e.nextElementSibling ? e.nextElementSibling.innerText.trim() : '']) : null;
  m.fonts_loaded = Array.from(document.fonts).filter(f => f.status === 'loaded').map(f => f.family);
  m.drawing_tag = q('#drawing-tag') ? q('#drawing-tag').innerText.trim() : null;
  return m;
})()
"""

# WCAG 2.x contrast of every visible, enabled element that directly holds text, against its composited background (from validate_ui5.py).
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


def button(page, name):
    return page.get_by_role("button", name=name, exact=True)


def notes(page, open_):
    tog = page.locator("#lab-notes-toggle")
    if (tog.get_attribute("aria-expanded") == "true") != open_:
        tog.click(); time.sleep(1.2)


def newest_session():
    return max((d for d in SESSIONS.iterdir() if d.is_dir() and not d.name.endswith("_rev")), key=lambda d: d.stat().st_mtime)


checks, info, measures, contrast, expect, outcomes = {}, {}, {}, {}, {}, {}
with sync_playwright() as p:
    b = p.chromium.launch(); page = b.new_page(viewport=dict(width=1600, height=1000))
    errors = []; page.on("pageerror", lambda e: errors.append(str(e)))
    info["browser"] = b.version

    def state(name, primary=1, fit=True, shot=None):
        """Measure the current screen with Lab notes closed (the default every screen opens with)."""
        measures[name] = page.evaluate(MEASURE); contrast[name] = page.evaluate(CONTRAST)
        expect[name] = dict(primary=primary, fit=fit)
        if shot:
            page.screenshot(path=str(OUT / shot), full_page=True)
            print(f"Studio checkpoint: {name} · {time.time() - t0:.1f} s", flush=True)
        return measures[name]

    t0 = time.time()
    page.goto(os.environ.get("STUDIO_URL", "http://localhost:3017"), wait_until="networkidle"); time.sleep(3)
    checks["no_reflex_badge"] = page.locator("text=Built with Reflex").count() == 0
    # ---------------- Part A ----------------
    state("start_en", primary=0, shot="ui6_0_start.png")
    lang(page, "tr"); state("start_tr", primary=0, shot="ui6_0_start_tr.png"); lang(page, "en")
    button(page, "Drawing v3-A (curved river, code-drawn)").click(); time.sleep(3)
    m = state("draw_a", shot="ui6_1_draw.png")
    checks["r29_synthetic_tag"] = "not a hand drawing" in (m["drawing_tag"] or "")
    button(page, "Bring it to life").click(); info["interpret_s"] = wait_idle(page, 120)
    state("life_a", shot="ui6_2_life.png")
    notes(page, True)
    page.locator("#ent-river_1").click(); time.sleep(1.5)
    river_text = page.locator("#inspector").inner_text()
    page.locator("#ent-lake_1").click(); time.sleep(1.5)
    lake_text = page.locator("#inspector").inner_text()
    checks["inspector_polyline_and_polygon"] = "polyline" in river_text and "polygon" in lake_text
    page.screenshot(path=str(OUT / "ui6_2b_life_notes.png"), full_page=True); contrast["life_notes_open"] = page.evaluate(CONTRAST)
    notes(page, False)
    page.locator("#confirm-forest_1").click(); time.sleep(1.5)
    checks["confirmation_clicked"] = page.locator("#confirm-forest_1").count() == 0
    notes(page, True)
    page.locator(f"#card-terrain-{TERRAIN_LOOK}").click(); time.sleep(1.5)
    terrain_sel = "selected" in (page.locator(f"#card-terrain-{TERRAIN_LOOK}").get_attribute("class") or "")
    # R-32: the haunted look is a choice card for terrain and forest (EN + TR labels)
    haunted_en = [page.locator(f"#card-{t}-haunted").inner_text() if page.locator(f"#card-{t}-haunted").count() else "" for t in ("terrain", "forest")]
    lang(page, "tr")
    haunted_tr = [page.locator(f"#card-{t}-haunted").inner_text() if page.locator(f"#card-{t}-haunted").count() else "" for t in ("terrain", "forest")]
    lang(page, "en")
    checks["r32_haunted_card_en"] = all("Haunted" in x for x in haunted_en)
    checks["r32_haunted_card_tr"] = all("Perili" in x for x in haunted_tr)
    notes(page, False)

    button(page, "Build the world").click(); time.sleep(0.5)
    # R-32: one lightning flash (<= 1.2 s) and "It's alive!" in Creepster once the world is built
    zap = page.evaluate("(() => { const z = document.getElementById('zap'); if (!z) return null; const s = getComputedStyle(z);"
                        " return {dur: parseFloat(s.animationDuration), count: s.animationIterationCount, pe: s.pointerEvents}; })()")
    info["r32_zap"] = zap
    checks["r32_zap_on_build"] = bool(zap) and zap["dur"] <= 1.2 and zap["count"] == "1" and zap["pe"] == "none"
    alive_font = page.evaluate("(() => { const a = document.getElementById('alive'); return a ? getComputedStyle(a).fontFamily : ''; })()")
    checks["r32_alive_en"] = "It's alive!" in page.locator("#bubble").inner_text() and "Creepster" in alive_font
    lang(page, "tr"); checks["r32_alive_tr"] = "Yaşıyor!" in page.locator("#bubble").inner_text(); lang(page, "en")
    time.sleep(1.5)
    state("test_a1", shot="ui6_3_test.png")
    notes(page, True)
    page.locator(f"#card-forest-{FOREST_LOOK}").click(); time.sleep(1.5)
    forest_sel = "selected" in (page.locator(f"#card-forest-{FOREST_LOOK}").get_attribute("class") or "")
    checks["variant_card_selected"] = terrain_sel and forest_sel
    notes(page, False)
    sess = newest_session(); info["session"] = sess.name

    page.get_by_role("button", name="Render in Unreal (~30 s, opens a window)").click(); info["render_s"] = wait_idle(page, 300)
    loaded = img_loaded(page, ".media-frame img"); checks["render_image_loaded"] = bool(loaded) and loaded[0] and loaded[1] > 0
    rscene = json.loads((SCENES / f"studio_{sess.name}_render.json").read_text(encoding="utf-8"))
    looks = {e["id"]: e.get("variant") for e in rscene["entities"] if e["type"] in ("terrain", "forest")}
    checks["render_scene_has_chosen_looks"] = looks.get("terrain_1") == TERRAIN_LOOK and looks.get("forest_1") == FOREST_LOOK
    info["render_scene_looks"] = looks
    state("test_a1_render", shot="ui6_4_render.png")

    race_before = page.locator("#race-btn").count()  # R-33: no race button before the revision has a playtest
    button(page, "Start playtest").click(); time.sleep(3); info["playtest_a_r1_s"] = wait_idle(page, 900)
    state("result_a1", shot="ui6_5_result_r1.png")
    race_en = page.locator("#race-btn").inner_text() if page.locator("#race-btn").count() else ""
    lang(page, "tr"); race_tr = page.locator("#race-btn").inner_text() if page.locator("#race-btn").count() else ""; lang(page, "en")
    checks["r33_race_button_after_playtest"] = race_before == 0 and race_en.strip() == "Race the tester" and race_tr.strip() == "Karakterle yarış"
    checks["r32_zap_gone_after_test"] = page.locator("#zap").count() == 0  # the flash is shown once per built world
    notes(page, True)
    tl = page.locator("#timeline").inner_text()
    checks["badge_r1"] = "r1" in tl and any(w in tl for w in ("crossed", "fell at", "timeout"))
    notes(page, False)

    editor_btn = button(page, "Show in Unreal Editor")
    info["editor_reachable"] = editor_btn.count() == 1
    if info["editor_reachable"]:
        editor_btn.click(); info["editor_s"] = wait_idle(page, 300)
        loaded = img_loaded(page, ".media-frame img")
        checks["editor_image_loaded"] = bool(loaded) and loaded[0] and loaded[1] > 0
        notes(page, True)
        info["editor_note"] = page.locator("#editor-note").inner_text() if page.locator("#editor-note").count() else ""
        checks["editor_verified"] = "verified=True" in info["editor_note"]
        notes(page, False)
        state("result_a1_editor", shot="ui6_6_editor.png")
    else:
        info["editor_reason"] = page.locator("#editor-reason").inner_text() if page.locator("#editor-reason").count() else ""

    button(page, "Draw the next version").click(); time.sleep(1.5)
    state("revise_a_empty", primary=0, fit=False)
    button(page, "Example: Drawing v3-B (code-drawn)").click(); info["revision_a_s"] = wait_idle(page, 300)
    amb = page.locator("#ambiguous").count() > 0
    checks["ambiguity_shown"] = amb or page.locator("#no-ambiguous").count() > 0
    info["ambiguous_list"] = page.locator("#ambiguous").inner_text() if amb else "No ambiguous matches."
    if page.locator("#matches-checked").count():
        page.locator("#matches-checked").click(); time.sleep(1)
    kept = page.locator("#preserved").inner_text() if page.locator("#preserved").count() else ""
    checks["choices_listed_as_kept"] = "terrain_1.variant (user_choice)" in kept and "forest_1.variant (user_choice)" in kept
    info["kept"] = kept
    state("revise_a", fit=False, shot="ui6_7_revise.png")
    button(page, "Apply patch").click(); time.sleep(2)
    state("test_a2")
    button(page, "Start playtest").click(); time.sleep(3); info["playtest_a_r2_s"] = wait_idle(page, 900)
    state("result_a2", shot="ui6_8_result_r2.png")
    notes(page, True)
    items = page.locator("#timeline .tl")
    badges = [items.nth(i).inner_text().replace("\n", " ") for i in range(items.count())]
    info["timeline_a"] = badges
    checks["two_badges"] = len(badges) >= 2 and sum(1 for x in badges if "not tested" not in x) >= 2
    notes(page, False)
    lang(page, "tr"); state("result_a2_tr", shot="ui6_8_result_r2_tr.png")
    mt = measures["result_a2_tr"]
    checks["tr_toggle"] = ("Laboratuvar notları" in mt["notes_toggle"]["text"] and bool(mt["primary_text"])
                           and mt["primary_text"][0] in ("Sonraki sürümü çiz", "Köprümü düzelt"))
    lang(page, "en")

    # ---------------- Part B ----------------
    page.locator("#bulb-draw").click(); time.sleep(1.5)
    state("draw_b_back")
    button(page, "Drawing 2 (tilted bridge, 2 houses; code-drawn)").click(); time.sleep(3)
    m = state("draw_b")
    checks["r29_synthetic_tag"] = checks["r29_synthetic_tag"] and "not a hand drawing" in (m["drawing_tag"] or "")
    button(page, "Bring it to life").click(); info["interpret_b_s"] = wait_idle(page, 120)
    state("life_b")
    button(page, "Build the world").click(); time.sleep(2)
    session_fix = newest_session(); info["session_fix"] = session_fix.name
    state("test_b1")
    button(page, "Start playtest").click(); time.sleep(3); info["playtest_b_r1_s"] = wait_idle(page, 900)
    state("result_b1")
    nxt = button(page, "Draw the next version")
    if nxt.count() == 0:  # r1 fell: the primary is the fix; revise through the Lab notes link instead
        notes(page, True); page.locator("#revise-link").click(); time.sleep(1.5)
    else:
        nxt.click(); time.sleep(1.5)
    button(page, "Example: Drawing 2-B (wider river; code-drawn)").click(); info["revision_b_s"] = wait_idle(page, 300)
    if page.locator("#matches-checked").count():
        page.locator("#matches-checked").click(); time.sleep(1)
    button(page, "Apply patch").click(); time.sleep(2)
    button(page, "Start playtest").click(); time.sleep(3); info["playtest_b_r2_s"] = wait_idle(page, 900)
    m = state("result_b2", shot="ui6_b1_result_r2.png")
    notes(page, True)
    with page.expect_download() as exported:
        button(page, "Export playtest").click()
    before_export = OUT / "playtest_r2.json"
    exported.value.save_as(before_export)
    before_bundle = json.loads(before_export.read_text(encoding="utf-8"))
    lang(page, "tr")
    checks["playtest_export_localized"] = button(page, "Testi dışa aktar").is_visible()
    lang(page, "en")
    notes(page, False)
    lang(page, "tr"); state("result_b2_tr", shot="ui6_b1_result_r2_tr.png"); lang(page, "en")
    learned_fell = bool(m["kn"]) and m["kn"][0][0].split("/")[0] != m["kn"][0][0].split("/")[1]
    info["part_b_r2_learned_fell"] = learned_fell
    checks["fix_screen_reached"] = False; checks["fix_retest_done"] = False
    if learned_fell and button(page, "Fix my bridge").count():
        button(page, "Fix my bridge").click(); time.sleep(1.5)
        m = state("fix_b", shot="ui6_b2_fix.png")
        notes(page, True)
        info["mcp_call"] = page.locator("#mcp-call").inner_text() if page.locator("#mcp-call").count() else ""
        notes(page, False)
        checks["fix_screen_reached"] = m["screen"] == "fix" and "apply_scene_patch" in info["mcp_call"]
        info["fix_text"] = page.locator("#fix-text").inner_text()
        button(page, "Apply the fix").click(); time.sleep(2)
        m = state("test_b3")
        fix_lit = m["bulbs"] == ["done", "done", "done", "now"]
        button(page, "Test again").click(); time.sleep(3); info["playtest_b_r3_s"] = wait_idle(page, 900)
        m = state("result_b3", shot="ui6_b3_result_r3.png")
        notes(page, True)
        with page.expect_download() as exported:
            button(page, "Export playtest").click()
        after_export = OUT / "playtest_r3.json"
        exported.value.save_as(after_export)
        after_bundle = json.loads(after_export.read_text(encoding="utf-8"))
        checks["playtest_export_matches_revisions"] = (
            before_bundle["format"] == after_bundle["format"] == "sketch-world-playtest-v1"
            and [before_bundle["revision"], after_bundle["revision"]] == [2, 3]
            and before_bundle["scene_sha256"] != after_bundle["scene_sha256"]
            and before_bundle["seed"] == after_bundle["seed"] == 0
            and before_bundle["runs"] == after_bundle["runs"] == 10
            and before_bundle["route_m"] == after_bundle["route_m"]
        )
        notes(page, False)
        lang(page, "tr"); state("result_b3_tr", shot="ui6_b3_result_r3_tr.png"); lang(page, "en")
        checks["fix_retest_done"] = fix_lit and m["screen"] == "result" and m["stage"] == 3 and bool(m["kn"])
    info["total_s"] = round(time.time() - t0, 1)
    b.close()

# ---------------- R-29 checks from the measurements ----------------
M = measures
checks["r29_wall_background"] = all(m["body_bg"] == WALL and m["wall_bg"] == WALL for m in M.values())
checks["r29_title_creepster"] = all("Creepster" in (m["title_font"] or "") for m in M.values())
checks["r29_body_fredoka"] = all("Fredoka" in (m["body_font"] or "") and (m["primary_font"] is None or "Fredoka" in m["primary_font"]) for m in M.values())
checks["r29_bubble_patrick_hand"] = all("Patrick Hand" in (m["bubble_font"] or "") for m in M.values())
checks["r29_fonts_loaded"] = all(f in M["start_en"]["fonts_loaded"] for f in ("Creepster", "Fredoka", "Patrick Hand"))
alive = {"It's alive!", "Yaşıyor!"}
checks["r29_creepster_only_title_and_alive"] = all(set(m["creepster_texts"]) <= {"Sketch World"} | alive for m in M.values())
checks["r29_one_primary_per_screen"] = all(m["primary_count"] == expect[k]["primary"] for k, m in M.items())
checks["r29_no_disabled_buttons_main"] = all(not m["disabled_main"] for m in M.values())
checks["r29_fits_one_screen"] = all(m["page_height"] <= PAGE_MAX for k, m in M.items() if expect[k]["fit"])
checks["r29_lab_notes_closed_by_default"] = all(not m["notes_open"] and m["notes_toggle"]["expanded"] == "false" for m in M.values())


def bulbs_ok(m):
    s = m["stage"]
    want = ["done" if i < s else "now" if i == s else "todo" for i in range(4)]
    return m["bulbs"] == want and (s == EXPECTED_STAGE[m["screen"]] or (m["screen"] in ("test", "result") and s == 3))


checks["r29_bulb_matches_screen"] = all(bulbs_ok(m) for m in M.values())
st = M["start_en"]
checks["r29_monster_start"] = ("mood-asleep" in st["monster"] and "hand-now" in st["monster"]
                               and all(f"{k}-off" in st["monster"] for k in ("eyes", "brain", "heart", "legs", "arms"))
                               and st["tags"] == dict(brain="off", eyes="off", heart="off", hand="now", arms="off", legs="off"))
checks["r29_eyes_lit_after_cv"] = M["life_a"]["tags"].get("eyes") == "on" and "mood-awake" in M["life_a"]["monster"]


def consistent(m):
    kn = [x[0].split("/") for x in m["kn"] or []]
    if not kn:
        return False
    if all(a == b for a, b in kn):
        return "mood-happy" in m["monster"] and "ok" in m["bubble_class"]
    if kn[0][0] != kn[0][1]:  # the learned tester did not cross every run
        return "mood-worried" in m["monster"] and "legs-fail" in m["monster"] and m["tags"]["legs"] == "fail" and "fail" in m["bubble_class"]
    return "mood-worried" in m["monster"] and m["tags"]["legs"] == "on"


results = {k: m for k, m in M.items() if m["screen"] == "result"}
checks["r29_monster_consistent"] = bool(results) and all(consistent(m) for m in results.values())


def gauge_ok(m, tr):
    g, kn = m["gauge"], m["kn"]
    if not g or not kn:
        return False
    k, n = kn[0][0].split("/")
    nums = re.findall(r"\d+", g["num"])
    shown = (nums[1], nums[0]) if tr else (nums[0], nums[1])
    return (g["k"], g["n"]) == (k, n) == shown and g["ok"] == (k == n)


checks["r29_gauge_matches_text"] = all(gauge_ok(m, k.endswith("_tr")) for k, m in results.items())
checks["r29_labels_learned_and_reference"] = all(
    any(("öğrenilmiş karakter (PPO)" if k.endswith("_tr") else "learned tester (PPO)") in x[1] for x in m["kn"])
    and any(("RL değil" if k.endswith("_tr") else "hand-written reference, not RL") in x[1] for x in m["kn"]) for k, m in results.items())
before_editor = [k for k in M if k in ("start_en", "start_tr", "draw_a", "life_a", "test_a1", "test_a1_render", "result_a1")]
checks["r29_arms_only_after_mcp"] = (all(M[k]["tags"]["arms"] == "off" for k in before_editor)
                                     and (M["result_a1_editor"]["tags"]["arms"] == "on" if info.get("editor_reachable") else True))
checks["r29_contrast_aa"] = all(c["failing"] == 0 for c in contrast.values())

# recorded, never asserted: what the testers did (from the session timelines written by the Studio)
for key, name in (("session", info.get("session")), ("session_fix", info.get("session_fix"))):
    tlp = SESSIONS / name / "timeline.json" if name else None
    if tlp and tlp.exists():
        outcomes[key] = [dict(revision=f"r{x['revision']}", job=x["job"], seed=x["metadata"].get("seed"),
                              testers=[dict(controller=s["controller"], kn=f"{s['successes']}/{s['runs']}", falls=s["falls"],
                                            fall_points=[f.get("last_support_m") for f in s["fall_points"]],
                                            success_sim_s=s.get("success_sim_s")) for s in x["summary"]])
                         for x in json.loads(tlp.read_text(encoding="utf-8"))]
outcomes["shown"] = {k: dict(bubble=m["bubble_text"], kn=m["kn"], gauge=m["gauge"]) for k, m in results.items()}

ok = all(checks.values()) and not errors
date = datetime.now(timezone(timedelta(hours=3))).strftime("%Y-%m-%d %H:%M:%S")
result = dict(ok=ok, date=date, session=info.get("session"), session_fix=info.get("session_fix"), checks=checks, page_errors=errors,
              outcomes=outcomes, measures=measures, contrast=contrast, info=info,
              input_note="Drawings v3-A, v3-B, 2 and 2-B are code-drawn synthetic inputs, not hand drawings or phone photos")
(OUT / "ui6_result.json").write_text(json.dumps(result, indent=2, ensure_ascii=False), encoding="utf-8")
print(json.dumps(dict(ok=ok, passed=f"{sum(map(bool, checks.values()))}/{len(checks)}", failed=[k for k, v in checks.items() if not v],
                      page_errors=errors, total_s=info.get("total_s")), ensure_ascii=False))
sys.exit(0 if ok else 1)
