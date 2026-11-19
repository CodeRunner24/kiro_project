"""Fourth Chromium walk-through (R-18, R-19c): the one-screen English-first Studio end to end, against the real app on :3017.

drawing v3-A (code-drawn) -> CV -> inspector names the river polyline and the polygons -> confirm the flagged forest ->
pick a terrain look (variant card) -> build -> pick a forest look after the build (recorded as a user override) ->
real Unreal render -> real playtest (badge r1) -> Show in Unreal Editor (only if the editor answers) -> revision with
drawing v3-B (ambiguous-match list or 'No ambiguous matches', choices listed as kept) -> apply -> playtest (badge r2) -> TR toggle.
Screenshots: apps/studio/validation/ui4_*.png, or the folder in STUDIO_VALIDATION_OUT (so a re-run does not overwrite
committed evidence). Exit 0 only when every check passes and the page has no errors.
Needs the built Unreal project and the app on :3017 (apps/studio/start.ps1).
"""
import json
import os
import sys
import time
from pathlib import Path

from playwright.sync_api import sync_playwright

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
OUT = Path(os.environ.get("STUDIO_VALIDATION_OUT") or HERE / "validation"); OUT.mkdir(parents=True, exist_ok=True)
SESSIONS = ROOT / "runtime/studio_sessions"
SCENES = ROOT / "unreal/SketchWorld/Content/Scenes"
TERRAIN_LOOK, FOREST_LOOK = "autumn", "pine"


def wait_idle(page, timeout):
    t = time.time(); time.sleep(1.5)
    while time.time() - t < timeout:
        if page.locator("text=working…").count() == 0 and page.locator("text=çalışıyor…").count() == 0 and page.locator(".rt-Spinner").count() == 0:
            return round(time.time() - t, 1)
        time.sleep(1)
    raise TimeoutError("still busy")


def img_loaded(page, selector):
    return page.evaluate(f"(() => {{ const i = document.querySelector({json.dumps(selector)}); return i ? [i.complete, i.naturalWidth] : null }})()")


checks, info = {}, {}
with sync_playwright() as p:
    b = p.chromium.launch(); page = b.new_page(viewport=dict(width=1600, height=1000))
    errors = []; page.on("pageerror", lambda e: errors.append(str(e)))
    t0 = time.time()
    page.goto("http://localhost:3017", wait_until="networkidle"); time.sleep(3)
    body = page.inner_text("body")
    checks["english_labels"] = all(s in body for s in ("Interpret drawing", "Build world", "Start playtest", "Revision timeline", "Inspector"))
    checks["no_reflex_badge"] = page.locator("text=Built with Reflex").count() == 0
    page.screenshot(path=str(OUT / "ui4_0_empty.png"))

    page.get_by_role("button", name="Drawing v3-A (curved river, code-drawn)").click(); time.sleep(3)
    page.get_by_role("button", name="Interpret drawing").click(); info["interpret_s"] = wait_idle(page, 120)
    center_w = page.evaluate("(() => document.querySelector('.layout').children[1].getBoundingClientRect().width)()")
    checks["center_at_least_900px"] = center_w >= 900; info["center_px"] = round(center_w)
    page.locator("#ent-river_1").click(); time.sleep(1.5)
    river_text = page.locator("#inspector").inner_text()
    page.locator("#ent-lake_1").click(); time.sleep(1.5)
    lake_text = page.locator("#inspector").inner_text()
    checks["inspector_polyline_and_polygon"] = "polyline" in river_text and "polygon" in lake_text
    info["inspector_river"] = river_text.splitlines()[-3:]

    conf = page.locator("#confirmations").inner_text() if page.locator("#confirmations").count() else ""
    info["flagged_before"] = conf.replace("\n", " | ")
    page.screenshot(path=str(OUT / "ui4_1a_flagged.png"), full_page=True)
    page.locator("#confirm-forest_1").click(); time.sleep(1.5)
    checks["confirmation_clicked"] = page.locator("#confirm-forest_1").count() == 0
    page.locator(f"#card-terrain-{TERRAIN_LOOK}").click(); time.sleep(1.5)
    checks["variant_card_selected"] = "selected" in (page.locator(f"#card-terrain-{TERRAIN_LOOK}").get_attribute("class") or "")
    page.screenshot(path=str(OUT / "ui4_1_choices.png"), full_page=True)

    page.get_by_role("button", name="Build world").click(); time.sleep(2)
    page.locator(f"#card-forest-{FOREST_LOOK}").click(); time.sleep(1.5)  # after the build: recorded as a user override
    sess = max((d for d in SESSIONS.iterdir() if d.is_dir() and not d.name.endswith("_rev")), key=lambda d: d.stat().st_mtime)
    info["session"] = sess.name

    page.get_by_role("button", name="Render in Unreal").click(); info["render_s"] = wait_idle(page, 300)
    loaded = img_loaded(page, ".viewport img"); checks["render_image_loaded"] = bool(loaded) and loaded[0] and loaded[1] > 0
    rscene = json.loads((SCENES / f"studio_{sess.name}_render.json").read_text(encoding="utf-8"))
    looks = {e["id"]: e.get("variant") for e in rscene["entities"] if e["type"] in ("terrain", "forest")}
    checks["render_scene_has_chosen_looks"] = looks.get("terrain_1") == TERRAIN_LOOK and looks.get("forest_1") == FOREST_LOOK
    info["render_scene_looks"] = looks
    page.screenshot(path=str(OUT / "ui4_2_render.png"), full_page=True)

    page.get_by_role("button", name="Start playtest").click(); time.sleep(3); info["playtest_r1_s"] = wait_idle(page, 900)
    tl = page.locator("#timeline").inner_text()
    checks["badge_r1"] = "r1" in tl and any(w in tl for w in ("crossed", "fell at", "timeout"))
    page.screenshot(path=str(OUT / "ui4_3_playtest_r1.png"), full_page=True)

    editor_btn = page.get_by_role("button", name="Show in Unreal Editor")
    info["editor_reachable"] = editor_btn.is_enabled()
    if info["editor_reachable"]:
        editor_btn.click(); info["editor_s"] = wait_idle(page, 300)
        loaded = img_loaded(page, ".viewport img")
        checks["editor_image_loaded"] = bool(loaded) and loaded[0] and loaded[1] > 0
        info["editor_note"] = page.locator("text=Unreal Editor viewport capture").first.inner_text() if page.locator("text=Unreal Editor viewport capture").count() else ""
        checks["editor_verified"] = "verified=True" in info["editor_note"]
        page.screenshot(path=str(OUT / "ui4_4_editor.png"), full_page=True)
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
    page.screenshot(path=str(OUT / "ui4_5_revision.png"), full_page=True)
    page.get_by_role("button", name="Apply patch").click(); time.sleep(2)
    page.get_by_role("button", name="Start playtest").click(); time.sleep(3); info["playtest_r2_s"] = wait_idle(page, 900)
    items = page.locator("#timeline .tl")
    badges = [items.nth(i).inner_text().replace("\n", " ") for i in range(items.count())]
    info["timeline"] = badges
    checks["two_badges"] = len(badges) >= 2 and sum(1 for x in badges if "not tested" not in x) >= 2
    page.screenshot(path=str(OUT / "ui4_6_playtest_r2.png"), full_page=True)

    page.get_by_role("radio", name="TR", exact=True).click(); time.sleep(1.5)
    checks["tr_toggle"] = page.get_by_role("button", name="Dünyayı oluştur").count() == 1 and page.locator("text=Revizyon zaman çizelgesi").count() == 1
    page.screenshot(path=str(OUT / "ui4_7_tr.png"), full_page=True)
    info["total_s"] = round(time.time() - t0, 1)
    b.close()

ok = all(checks.values()) and not errors
result = dict(ok=ok, checks=checks, page_errors=errors, **info)
(OUT / "ui4_result.json").write_text(json.dumps(result, indent=2, ensure_ascii=False), encoding="utf-8")
print(result)
sys.exit(0 if ok else 1)
