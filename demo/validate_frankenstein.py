"""Playwright acceptance checks for the recorded site and the real local Reflex/Unreal workflow."""

import argparse
import json
from pathlib import Path
import time

from playwright.sync_api import expect, sync_playwright

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "runtime/frankenstein-demo/browser-proof"


def gallery(page, site):
    page.goto(site)
    expect(page.locator("html")).to_have_attribute("lang", "en")
    expect(page.locator("[data-world]")).to_have_count(5)
    page.screenshot(path=OUT / "gallery-desktop.png", full_page=True)
    for i in range(5):
        page.locator("[data-world]").nth(i).click()
        for stage in ("drawing", "overlay", "unreal"):
            selector = f"[data-stage={stage}]"
            page.locator(selector).click()
            image = page.locator("#world-image")
            expect(image).to_be_visible()
            page.wait_for_function("img => img.complete && img.naturalWidth > 0", arg=image.element_handle())
    page.locator("[data-world=market]").click()
    page.locator("[data-stage=unreal]").click()
    page.wait_for_function("document.getElementById('world-image').naturalWidth > 0")
    page.screenshot(path=OUT / "gallery-market-unreal.png", full_page=True)
    page.locator("[data-proof='2']").click()
    expect(page.locator("#proof-results")).to_contain_text("PPO 0/5 · Reactive 0/5")
    page.locator("[data-proof='3']").click()
    expect(page.locator("#proof-results")).to_contain_text("PPO 5/5 · Reactive 5/5")
    page.locator("#play-film").click()
    expect(page.locator("#film-dialog")).to_be_visible()
    page.wait_for_function("document.getElementById('film').duration > 49")
    page.locator("#film-dialog button").click()
    page.locator("[data-world=market]").click()


def public_navigation(page, site):
    page.get_by_role("link", name="Studio Tour", exact=True).click()
    screenshot = page.locator("#studio img")
    page.wait_for_function("img => img.complete && img.naturalWidth > 0", arg=screenshot.element_handle())
    expect(page.locator("#open-studio")).to_be_hidden()
    page.get_by_role("link", name="Classic Demo", exact=True).click()
    expect(page.locator("#recorded-banner")).to_contain_text("Recorded demo")
    expect(page.locator("#stages button").first).to_be_visible()
    page.locator("#run-it").click()
    expect(page.locator("#world-list")).to_be_visible()
    page.goto(f"{site.rstrip('/')}/?world=camp&view=unreal#worlds")
    expect(page.locator("#world-title")).to_have_text("Night Camp")
    expect(page.locator("[data-stage=unreal]")).to_have_attribute("aria-pressed", "true")
    expect(page.locator("#world-image")).to_have_attribute("alt", "Night Camp · Unreal world")
    page.reload()
    expect(page.locator("#world-title")).to_have_text("Night Camp")
    page.context.grant_permissions(["clipboard-read", "clipboard-write"], origin=page.evaluate("location.origin"))
    share = page.locator("#share-world")
    share.click()
    expect(share).to_have_text("Link copied")
    shared_url = page.evaluate("navigator.clipboard.readText()")
    assert shared_url == f"{site.rstrip('/')}/?world=camp&view=unreal#worlds"


def score(view, case, status, timeout=120000):
    card = view.locator(f"[data-map-case='{case}']")
    expect(card).to_have_attribute("data-test-status", status, timeout=timeout)
    print(f"{case} · {card.inner_text().replace(chr(10), ' · ')}", flush=True)
    return card


def studio(view, page):
    expect(view.locator("#map-tests")).to_be_visible(timeout=20000)
    view.locator("#run-map-suite").click()
    score(view, "Ana Yol", "pass")
    score(view, "Teslimat", "pass")
    page.screenshot(path=OUT / "studio-r1.png", full_page=True)
    view.locator("#market-redraw").click()
    view.locator("#market-redraw-review").click()
    expect(view.locator("#changes")).to_contain_text("checkpoint_1")
    checkbox = view.locator("#matches-checked")
    if checkbox.is_visible():
        checkbox.click()
    view.locator("#apply-patch").click()
    expect(view.locator("#map-tests")).to_contain_text("r2")
    score(view, "Ana Yol", "pass")
    failed = score(view, "Teslimat", "fail")
    failed.get_by_role("button", name="View trace", exact=True).click()
    expect(view.get_by_role("combobox", name="Recorded trial")).to_be_visible()
    expect(view.get_by_role("combobox", name="Recorded trial")).to_contain_text("missed checkpoint")
    page.screenshot(path=OUT / "studio-r2-missed.png", full_page=True)
    failed.get_by_role("button", name="Level Doctor", exact=True).click()
    expect(view.locator("#approve-map-repair")).to_be_visible()
    page.screenshot(path=OUT / "studio-repair-preview.png", full_page=True)
    view.locator("#approve-map-repair").click()
    expect(view.locator("#map-tests")).to_contain_text("r3")
    score(view, "Teslimat", "pass")
    page.screenshot(path=OUT / "studio-r3.png", full_page=True)

    view.locator("#draw-map-test").click()
    field = view.locator("#map-test-name")
    field.fill("Playwright smoke route")
    map_view = view.locator("[data-scene-map]")
    bounds = map_view.bounding_box()
    for u, v in ((.10, .37), (.18, .4)):
        map_view.click(position={"x": bounds["width"] * u, "y": bounds["height"] * v})
    view.locator("#save-map-test").click()
    score(view, "Playwright smoke route", "ready", timeout=12000)
    page.screenshot(path=OUT / "studio-save-test.png", full_page=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--site", default="http://127.0.0.1:4188")
    parser.add_argument("--offline", default="http://127.0.0.1:4189")
    parser.add_argument("--direct-studio", default="")
    parser.add_argument("--gallery-only", action="store_true")
    parser.add_argument("--public", action="store_true", help="verify a Pages deployment without a local Studio backend")
    args = parser.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    started, errors = time.perf_counter(), []
    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page(viewport={"width": 1440, "height": 1024})
        page.on("pageerror", lambda err: errors.append(str(err)))
        if args.direct_studio:
            page.goto(f"{args.direct_studio}/?preset=market&session=smoke")
            studio(page, page)
        else:
            gallery(page, args.site)
            if args.public:
                public_navigation(page, args.site)
            else:
                page.locator("#open-studio").click()
                frame = page.frame_locator("#studio-frame")
                expect(frame.locator("[data-map-case='Ana Yol']")).to_be_visible(timeout=20000)
                page.screenshot(path=OUT / "embedded-live-studio.png", full_page=True)
                if not args.gallery_only:
                    studio(frame, page)
                for key in ("camp", "river", "rocky", "parkour"):
                    page.locator(f"[data-world='{key}']").click()
                    page.locator("#open-studio").click()
                    expect(frame.locator("#map-tests")).to_be_visible(timeout=20000)
                    expect(frame.locator("[data-map-case='Ana Yol']")).to_have_count(0)
            mobile = browser.new_page(viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True)
            mobile.on("pageerror", lambda err: errors.append(str(err)))
            mobile.goto(args.site if args.public else args.offline)
            expect(mobile.locator("[data-world]")).to_have_count(5)
            expect(mobile.locator("#open-studio")).to_be_hidden()
            mobile.locator("[data-world=parkour]").click()
            mobile.locator("[data-stage=unreal]").click()
            expect(mobile.locator("#world-image")).to_have_attribute("alt", "Marked Course · Unreal world")
            mobile.wait_for_function("document.getElementById('world-image').naturalWidth > 0")
            assert mobile.evaluate("document.documentElement.scrollWidth === innerWidth"), "Mobile page overflows horizontally"
            mobile.screenshot(path=OUT / "gallery-mobile.png", full_page=True)
        browser.close()
    suite = ("public desktop and mobile, Classic Demo and shared world links" if args.public
             else "direct Studio" if args.direct_studio else "desktop, mobile and embedded Studio")
    record = {"elapsed_s": round(time.perf_counter() - started, 2), "errors": errors, "suite": suite}
    name = ("public-site-result.json" if args.public else "direct-result.json" if args.direct_studio
            else "gallery-result.json" if args.gallery_only else "website-result.json")
    result = OUT / name
    result.write_text(json.dumps(record, indent=2), encoding="utf-8")
    print(json.dumps(record), flush=True)
    if errors:
        raise AssertionError(errors)


if __name__ == "__main__":
    main()
