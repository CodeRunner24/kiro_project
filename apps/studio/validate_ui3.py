"""Third Chromium walk-through: example drawing -> CV -> world -> RL chase-camera video in the studio.
Checks that the video element loads (readyState, duration) and that the shown result matches record.json.
Needs the built Unreal project and the app on :3017.
"""
import json
import sys
import time
from pathlib import Path

from playwright.sync_api import sync_playwright

OUT = Path(__file__).resolve().parent / "validation"
SESSIONS = Path(__file__).resolve().parents[2] / "runtime/studio_sessions"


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
    page.locator("button", has_text="Kroki 2 (eğik köprü").first.click(); time.sleep(3)
    page.get_by_role("button", name="Çizimi yorumla").click(); wait_idle(page, 120)
    page.get_by_role("button", name="Dünyayı oluştur").click(); time.sleep(2)
    page.get_by_role("button", name="Karakterin gözünden video", exact=False).click(); tv = wait_idle(page, 900)
    v = page.locator("video")
    v.first.scroll_into_view_if_needed(); time.sleep(2)
    state = page.evaluate("(() => { const v = document.querySelector('video'); return v ? [v.readyState, v.duration, v.videoWidth] : null })()")
    page.screenshot(path=str(OUT / "8_rl_video.png"), full_page=True)
    note = page.locator("text=Gerçek Unreal, takip kamerası").first.inner_text() if v.count() else ""
    recs = sorted(SESSIONS.glob("*/video_r*/record.json"), key=lambda q: q.stat().st_mtime)
    rec = json.loads(recs[-1].read_text(encoding="utf-8")) if recs else {}
    ok = bool(state) and state[0] >= 2 and state[1] > 1 and rec.get("result", "?") in note and not errors
    print(dict(video_s=tv, video_state=state, note=note, record=rec.get("result"), page_errors=errors, ok=ok))
    b.close(); sys.exit(0 if ok else 1)
