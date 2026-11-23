"""R-20 Chromium walk-through against the real Studio on :3017: a short bridge is flagged, the user extends it, the
extension is a size_m user choice in the world store and survives a revision with the same drawing.

Drawing 2-B (synthetic, not a hand drawing) -> Fast CV -> "Needs your confirmation" lists bridge_1 with
bridge_end_short_of_bank -> "Extend to reach both banks (P m)" -> Build world -> inspector shows P, notebook has the
user-choice entry, world store: base keeps the drawn length, override size_m (user_choice) with provenance ->
Revise with the same 2-B example -> "Kept as your choices/edits" lists bridge_1.size_m -> Apply patch -> extension kept.
R-29: drives the four-step monster lab ("Bring it to life", "Build the world"; the geometry method, objects, inspector,
notebook and the pre-test "Draw the next version" link sit in Lab notes). Same checks and JSON fields as before.
Screenshots + r20_result.json: STUDIO_VALIDATION_OUT, default apps/studio/validation/r20_<yyyymmdd>/.
Exit 0 only when every check passes and the page has no errors. No Unreal run is needed.
"""
import json
import os
import sys
import time
from pathlib import Path

from playwright.sync_api import sync_playwright

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
OUT = Path(os.environ.get("STUDIO_VALIDATION_OUT") or HERE / f"validation/r20_{time.strftime('%Y%m%d')}"); OUT.mkdir(parents=True, exist_ok=True)
SESSIONS = ROOT / "runtime/studio_sessions"
sys.path.insert(0, str(ROOT / "apps/world_mcp"))
from world_store import WorldStore  # noqa: E402  (the Studio's default store folder)

EXAMPLE = "Drawing 2-B (wider river; code-drawn)"


def wait_idle(page, timeout):
    t = time.time(); time.sleep(1.5)
    while time.time() - t < timeout:
        if page.locator("text=working…").count() == 0 and page.locator("text=çalışıyor…").count() == 0 and page.locator(".rt-Spinner").count() == 0:
            return round(time.time() - t, 1)
        time.sleep(1)
    raise TimeoutError("still busy")


def notes(page, open_):
    """R-29: open or close the Lab notes expander."""
    tog = page.locator("#lab-notes-toggle")
    if (tog.get_attribute("aria-expanded") == "true") != open_:
        tog.click(); time.sleep(1.2)


def bridge(scene):
    return next(e for e in scene["entities"] if e["id"] == "bridge_1")


checks, info = {}, {}
with sync_playwright() as p:
    b = p.chromium.launch(); page = b.new_page(viewport=dict(width=1600, height=1000))
    errors = []; page.on("pageerror", lambda e: errors.append(str(e)))
    info["browser"] = b.version
    t0 = time.time()
    page.goto("http://localhost:3017", wait_until="networkidle"); time.sleep(3)
    page.get_by_role("button", name=EXAMPLE, exact=True).click(); time.sleep(3)  # R-29: the example card's accessible name
    notes(page, True)  # R-29: the geometry method sits in Lab notes
    page.get_by_text("Fast CV", exact=False).first.click(); time.sleep(0.5)
    notes(page, False)
    page.get_by_role("button", name="Bring it to life", exact=True).click(); info["interpret_s"] = wait_idle(page, 120)
    sess = max((d for d in SESSIONS.iterdir() if d.is_dir() and not d.name.endswith("_rev")), key=lambda d: d.stat().st_mtime)
    info["session"] = sess.name
    scene = json.loads((sess / "scene.json").read_text(encoding="utf-8"))
    drawn = bridge(scene)["size_m"]; check = bridge(scene).get("provenance", {}).get("bridge_end_check", {})
    proposal = check.get("proposed_length_m"); info.update(drawn_size_m=drawn, bridge_end_check=check)
    conf = page.locator("#confirmations").inner_text() if page.locator("#confirmations").count() else ""
    info["confirmations_text"] = conf
    checks["bridge_flagged"] = "bridge_1" in conf and "bridge_end_short_of_bank" in conf and proposal is not None
    ext = page.locator("#extend-bridge_1")
    info["extend_button_text"] = ext.inner_text() if ext.count() else ""
    checks["extend_button_shows_proposal"] = ext.count() == 1 and proposal is not None and f"{proposal:.2f}" in info["extend_button_text"] \
        and "Extend to reach both banks" in info["extend_button_text"]
    checks["not_lengthened_before_choice"] = proposal is not None and drawn[0] < proposal
    page.screenshot(path=str(OUT / "r20_1_flagged.png"), full_page=True)

    ext.click(); time.sleep(2)
    scene = json.loads((sess / "scene.json").read_text(encoding="utf-8")); bb = bridge(scene)
    checks["extended_in_interpretation"] = (bb["size_m"][0] == proposal and bb["provenance"].get("size_m") == "user_choice"
                                            and bb["provenance"].get("drawn_size_m") == drawn and page.locator("#extend-bridge_1").count() == 0)
    page.screenshot(path=str(OUT / "r20_2_extended.png"), full_page=True)

    page.get_by_role("button", name="Build the world", exact=True).click(); info["build_s"] = wait_idle(page, 120)
    store, world = WorldStore(), f"studio_{sess.name}"
    w = store.inspect(world)
    base_b, eff_b = bridge(store.base(world)), bridge(store.effective(world))
    prov = w["user_override_provenance"].get("bridge_1", {}).get("size_m", {})
    info.update(world=world, base_size_m=base_b["size_m"], effective_size_m=eff_b["size_m"], override_sources=w["user_override_sources"],
                override_provenance=prov, bridge_checks=w["bridge_checks"])
    checks["store_base_keeps_drawn_length"] = base_b["size_m"] == drawn
    checks["store_override_is_user_choice"] = (eff_b["size_m"][0] == proposal and w["user_override_sources"].get("bridge_1") == {"size_m": "user_choice"}
                                               and prov.get("reason") == "bridge_end_short_of_bank" and prov.get("proposed_length_m") == proposal)
    notes(page, True)  # R-29: objects, inspector and notebook sit in Lab notes
    page.locator("#ent-bridge_1").click(); time.sleep(1.5)
    insp = page.locator("#inspector").inner_text(); info["inspector_text"] = insp
    checks["inspector_shows_proposal"] = f"{proposal:.1f} ×" in insp
    body = page.inner_text("body")
    checks["notebook_has_choice"] = "bridge_1 iki kıyıya uzatıldı" in body
    page.screenshot(path=str(OUT / "r20_3_built.png"), full_page=True)

    page.locator("#revise-link").click(); time.sleep(1.5)  # R-29: "Draw the next version" in Lab notes (before a playtest)
    page.get_by_role("button", name="Example: " + EXAMPLE, exact=True).click(); info["revision_s"] = wait_idle(page, 300)
    if page.locator("#matches-checked").count():
        page.locator("#matches-checked").click(); time.sleep(1)
    kept = page.locator("#preserved").inner_text() if page.locator("#preserved").count() else ""
    info["kept"] = kept
    plan = json.loads((sess / "revision_plan.json").read_text(encoding="utf-8"))
    info["revision_ops"] = plan["ops"]
    checks["kept_list_has_bridge_size"] = "bridge_1.size_m (user_choice)" in kept
    checks["revision_does_not_touch_bridge"] = not any(o.get("id") == "bridge_1" for o in plan["ops"])
    page.screenshot(path=str(OUT / "r20_4_revision.png"), full_page=True)
    page.get_by_role("button", name="Apply patch", exact=True).click(); info["apply_s"] = wait_idle(page, 60)
    eff_b = bridge(store.effective(world)); info["effective_size_after_revision_m"] = eff_b["size_m"]
    info["revision_after"] = store.revision(world)
    checks["extension_kept_after_revision"] = eff_b["size_m"][0] == proposal and store.override_sources(world).get("bridge_1") == {"size_m": "user_choice"}
    checks["revision_panel_closed"] = page.locator("#preserved").count() == 0
    page.screenshot(path=str(OUT / "r20_5_applied.png"), full_page=True)
    info["total_s"] = round(time.time() - t0, 1)
    b.close()

ok = all(checks.values()) and not errors
result = dict(ok=ok, checks=checks, page_errors=errors, input_note="Drawing 2-B is a synthetic drawing (not a hand drawing or phone photo)",
              date=time.strftime("%Y-%m-%d %H:%M:%S"), **info)
(OUT / "r20_result.json").write_text(json.dumps(result, indent=2, ensure_ascii=False), encoding="utf-8")
print(json.dumps(dict(ok=ok, passed=f"{sum(checks.values())}/{len(checks)}", failed=[k for k, v in checks.items() if not v],
                      page_errors=errors, total_s=info.get("total_s")), ensure_ascii=False))
sys.exit(0 if ok else 1)
