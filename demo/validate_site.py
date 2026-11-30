"""Open the built site in headless Chromium, click through every section and fail on page errors or broken files.

    python -u demo/validate_site.py [--dir runtime/site-dist] [--url https://sketch-world-frankenstein.pages.dev/]

Writes screenshots and result.json to runtime/site-validation/.
"""
import argparse
import functools
import http.server
import json
import sys
import threading
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "runtime/site-validation"


def serve(folder):
    handler = functools.partial(http.server.SimpleHTTPRequestHandler, directory=str(folder))
    handler.log_message = lambda *a: None
    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server, f"http://127.0.0.1:{server.server_address[1]}/"


def run(url):
    OUT.mkdir(parents=True, exist_ok=True)
    checks, errors, bad = [], [], []

    def check(name, ok, detail=""):
        checks.append(dict(name=name, ok=bool(ok), detail=detail))
        print(f"{'PASS' if ok else 'FAIL'} {name} {detail}", flush=True)

    with sync_playwright() as p:
        browser = p.chromium.launch()
        for label, viewport in (("desktop", dict(width=1440, height=900)), ("mobile", dict(width=390, height=844))):
            page = browser.new_page(viewport=viewport)
            page.on("pageerror", lambda e: errors.append(f"{label}: {e}"))
            page.on("response", lambda r: bad.append(f"{label}: {r.status} {r.url}") if r.status >= 400 else None)
            page.goto(url, wait_until="load", timeout=60000)  # the hero film keeps streaming, so the network never idles
            page.wait_for_selector(".world-tab")
            page.wait_for_selector(".part-btn")  # parts render after lab/monster.svg arrives
            check(f"{label}: five world tabs", page.locator(".world-tab").count() == 5)
            check(f"{label}: seven creature parts", page.locator(".part-btn").count() == 7)
            for i in range(7):
                page.locator(".part-btn").nth(i).click()
            check(f"{label}: monster wakes up", "mood-happy" in (page.get_attribute("#monster", "class") or ""))
            page.screenshot(path=str(OUT / f"{label}-top.png"))
            for i in range(5):
                page.locator(".world-tab").nth(i).click()
                for view in ("drawing", "overlay", "unreal"):
                    page.click(f"[data-view={view}]")
                    page.wait_for_function("document.getElementById('world-image').complete")
                    ok = page.evaluate("document.getElementById('world-image').naturalWidth > 0")
                    check(f"{label}: world {i} {view} image", ok)
                marks = page.locator(".landmark").count()
                check(f"{label}: world {i} landmarks", marks >= 3, str(marks))
                if marks:
                    page.locator(".landmark").first.click()
            page.locator("#worlds").scroll_into_view_if_needed()
            page.screenshot(path=str(OUT / f"{label}-worlds.png"))
            for b in range(page.locator("#fix-steps button").count()):
                page.locator("#fix-steps button").nth(b).click()
            check(f"{label}: three fix steps", page.locator("#fix-steps button").count() == 3)
            page.locator("#fix").scroll_into_view_if_needed()
            page.screenshot(path=str(OUT / f"{label}-fix.png"))
            page.click("#lab-start")
            frame = page.frame_locator("#lab-iframe")
            frame.locator("#next").wait_for(timeout=15000)
            check(f"{label}: lab tour loads inside the page", frame.locator("#next").is_visible())
            page.locator("#kiro").scroll_into_view_if_needed()
            check(f"{label}: Kiro groups", page.locator(".kiro-card").count() == 4)
            page.locator(".kiro-card li button").first.click()
            check(f"{label}: Kiro file shown", len(page.inner_text("#kiro-file")) > 100)
            page.screenshot(path=str(OUT / f"{label}-kiro.png"))
            page.click("#play-film")
            page.wait_for_selector("#dialog-film video, #dialog-film iframe")
            check(f"{label}: film dialog opens", page.locator("#film-dialog").is_visible())
            page.keyboard.press("Escape")
            page.screenshot(path=str(OUT / f"{label}-full.png"), full_page=True)
            page.close()
        browser.close()
    check("no page errors", not errors, "; ".join(errors[:5]))
    check("no failed requests", not bad, "; ".join(bad[:5]))
    result = dict(url=url, passed=sum(c["ok"] for c in checks), total=len(checks), checks=checks, errors=errors, bad=bad)
    (OUT / "result.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
    print(f"{result['passed']}/{result['total']} checks", flush=True)
    return result["passed"] == result["total"]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dir", type=Path, default=ROOT / "runtime/site-dist")
    parser.add_argument("--url")
    args = parser.parse_args()
    if args.url:
        ok = run(args.url)
    else:
        server, url = serve(args.dir)
        try:
            ok = run(url)
        finally:
            server.shutdown()
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
