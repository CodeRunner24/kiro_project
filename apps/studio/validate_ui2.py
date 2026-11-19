"""Second Chromium walk-through: the flows validate_ui.py did not cover.
photo upload (synthetic photo) -> Gemma reads the scale note -> hybrid SAM 3.1 + Gemma -> world -> Unreal render -> playtest.
Needs Ollama running, the SAM env on D:, the built Unreal project, and the app on :3017.
"""
import sys
import time
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[2]
OUT = Path(__file__).resolve().parent / "validation"
PHOTO = ROOT / "experiments/drawing_3/artifacts/photo_synthetic.jpg"


def wait_idle(page, timeout):
    t = time.time(); time.sleep(1.5)
    while time.time() - t < timeout:
        if page.locator("text=çalışıyor…").count() == 0:
            return round(time.time() - t, 1)
        time.sleep(1)
    raise TimeoutError("still busy")


with sync_playwright() as p:
    b = p.chromium.launch(); page = b.new_page(viewport=dict(width=1600, height=1000))
    errors = []; page.on("pageerror", lambda e: errors.append(str(e)))
    page.goto("http://localhost:3017", wait_until="networkidle"); time.sleep(2)
    page.get_by_role("radio", name="TR", exact=True).click(); time.sleep(1)  # R-18: English is the default; these selectors are Turkish
    page.locator("input[type=file]").first.set_input_files(str(PHOTO)); time.sleep(1)
    page.get_by_role("button", name="Yükle", exact=True).click(); time.sleep(4)
    page.screenshot(path=str(OUT / "5_photo_uploaded.png"), full_page=True)
    page.get_by_role("button", name="Gemma okusun").click(); tg = wait_idle(page, 300)
    page.get_by_role("radio", name="Hibrit").click(); time.sleep(.5)
    page.get_by_role("button", name="Çizimi yorumla").click(); th = wait_idle(page, 600)
    page.screenshot(path=str(OUT / "6_hybrid_interpreted.png"), full_page=True)
    page.get_by_role("button", name="Dünyayı oluştur").click(); time.sleep(2)
    page.get_by_role("button", name="Unreal'da göster (~30 s, pencere açılır)").click(); tr = wait_idle(page, 240)
    page.get_by_role("button", name="Testi başlat").click(); time.sleep(3); tp = wait_idle(page, 300)
    page.screenshot(path=str(OUT / "7_render_and_playtest.png"), full_page=True)
    body = page.inner_text("body"); (OUT / "ui2_text.txt").write_text(body, encoding="utf-8")
    print(dict(gemma_s=tg, hybrid_s=th, render_s=tr, playtest_s=tp, page_errors=errors,
               scale_shown="80" in page.locator("input").nth(1).input_value() if page.locator("input").count() > 1 else None))
    b.close(); sys.exit(1 if errors else 0)
