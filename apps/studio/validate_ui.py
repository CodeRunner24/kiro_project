"""Real Chromium walk-through of the studio: example drawing -> interpret -> world -> playtest -> revision -> fix -> playtest.
Screenshots in apps/studio/validation/.  App must be running on :3017.
"""
import sys
import time
from pathlib import Path

from playwright.sync_api import sync_playwright

OUT = Path(__file__).resolve().parent / "validation"
OUT.mkdir(exist_ok=True)


def wait_idle(page, timeout=240):
    t = time.time()
    time.sleep(1.0)
    while time.time() - t < timeout:
        if page.locator("text=çalışıyor…").count() == 0 and page.locator(".rt-Spinner, [class*='Spinner']").count() == 0:
            return
        time.sleep(1)
    raise TimeoutError("still busy")


with sync_playwright() as p:
    b = p.chromium.launch(); page = b.new_page(viewport=dict(width=1600, height=1000))
    errors = []; page.on("pageerror", lambda e: errors.append(str(e)))
    page.goto("http://localhost:3017", wait_until="networkidle"); time.sleep(2)
    page.get_by_role("radio", name="TR", exact=True).click(); time.sleep(1)  # R-18: English is the default; these selectors are Turkish
    page.screenshot(path=str(OUT / "0_empty.png"), full_page=True)
    page.get_by_role("button", name="Kroki 2 (eğik köprü, 2 ev)").click(); time.sleep(2)
    page.get_by_role("button", name="Çizimi yorumla").click(); wait_idle(page)
    page.screenshot(path=str(OUT / "1_interpreted.png"), full_page=True)
    page.get_by_role("button", name="Dünyayı oluştur").click(); time.sleep(1.5)
    page.get_by_role("button", name="Elle düzenle: ev çatısı/malzeme = taş").click(); time.sleep(1)
    page.get_by_role("button", name="Testi başlat").click(); time.sleep(3); wait_idle(page, 300)
    page.screenshot(path=str(OUT / "2_playtest_a.png"), full_page=True)
    page.get_by_role("button", name="Örnek: Kroki 2-B").click(); wait_idle(page)
    page.get_by_role("button", name="Yamayı uygula").click(); time.sleep(1.5)
    page.get_by_role("button", name="Testi başlat").click(); time.sleep(3); wait_idle(page, 300)
    page.screenshot(path=str(OUT / "3_playtest_b_fall.png"), full_page=True)
    page.get_by_role("button", name="Düzeltme öner").click(); time.sleep(1)
    page.get_by_role("button", name="Öneriyi uygula").click(); time.sleep(1.5)
    page.get_by_role("button", name="Testi başlat").click(); time.sleep(3); wait_idle(page, 300)
    page.screenshot(path=str(OUT / "4_playtest_fixed.png"), full_page=True)
    body = page.inner_text("body")
    (OUT / "ui_text.txt").write_text(body, encoding="utf-8")
    print("page errors:", errors)
    print("results seen:", [w for w in ("success", "fall", "timeout") if w in body])
    b.close()
    sys.exit(1 if errors else 0)
