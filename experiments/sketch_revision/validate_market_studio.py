"""Exercise Studio's two-drawing market workflow in a browser and check stored geometry."""

import argparse
import hashlib
import json
from pathlib import Path
import sys
from timeit import default_timer

from playwright.sync_api import expect, sync_playwright
from tqdm import tqdm


ROOT = Path(__file__).resolve().parents[2]


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def entity(scene, name):
    return next(e for e in scene["entities"] if e["id"] == name)


def uploaded_session(image, before):
    sessions = ROOT / "runtime/studio_sessions"
    digest = hashlib.sha256(image.read_bytes()).digest()
    for folder in sessions.iterdir():
        path = folder / "upload.png"
        if folder.name not in before and path.is_file() and hashlib.sha256(path.read_bytes()).digest() == digest:
            return folder
    raise RuntimeError("No Studio session contains the uploaded drawing")


def world_revision(folder):
    return read(max((folder).glob("rev_*.json")))


def wait_for(page, screen, timeout=12000):
    expect(page.locator(f"main[data-screen={screen}]")).to_be_visible(timeout=timeout)


def open_notes(page):
    toggle = page.locator("#lab-notes-toggle")
    if toggle.get_attribute("aria-expanded") != "true":
        toggle.click()
    expect(page.locator("#lab-notes-body")).to_be_visible()


def run(args):
    errors = []
    start = default_timer()
    args.output.mkdir(parents=True, exist_ok=True)
    before = {d.name for d in (ROOT / "runtime/studio_sessions").glob("*")}
    image1, image2 = args.images
    with sync_playwright() as browser_api, tqdm(total=7, desc="Studio market", unit="step", file=sys.stdout) as progress:
        browser = browser_api.chromium.launch()
        page = browser.new_page(viewport={"width": 1500, "height": 1000})
        page.on("pageerror", lambda error: errors.append(str(error)))
        page.goto(args.url)
        page.locator("input[type=file]").set_input_files(str(image1))
        expect(page.get_by_role("button", name="Bring it to life")).to_be_visible(timeout=20000)
        open_notes(page)
        sizes = page.locator("#lab-notes-body input[type=text]")
        expect(sizes).to_have_count(2)
        sizes.nth(0).fill("80")
        sizes.nth(1).fill("60")
        page.get_by_text("Hybrid SAM 3.1 + Gemma", exact=False).click()
        page.get_by_role("button", name="Bring it to life").click()
        progress.set_postfix_str("SAM + Gemma on drawing 1")
        wait_for(page, "life", 270000)
        sess = uploaded_session(image1, before)
        expect(page.locator("#confirm-water")).to_be_visible()
        page.get_by_role("button", name="No river", exact=True).click()
        page.get_by_role("button", name="Build the world").click()
        wait_for(page, "test")
        store = ROOT / "runtime/studio_worlds" / f"studio_{sess.name}"
        if not store.is_dir():
            import sys as path_sys
            path_sys.path.insert(0, str(ROOT / "apps/studio"))
            import pipeline
            store = Path(pipeline.STORE.folder) / f"studio_{sess.name}"
        r1 = world_revision(store)
        assert r1["world_size_m"] == [80, 60]
        assert not any(e["type"] == "river" for e in r1["entities"])
        progress.update()

        marker = page.locator("[data-entity=house_1]")
        marker.click()
        form = page.locator("#transform-form")
        expect(form).to_be_visible()
        yaw, length = form.locator("input[name=yaw]"), form.locator("input[name=length]")
        original = entity(r1, "house_1")
        yaw.fill("22")
        length.fill(str(round(original["size_m"][0] * 1.1, 3)))
        form.get_by_role("button", name="Apply transform").click()
        expect(form.locator("input[name=yaw]")).to_have_value("22")
        expect(page.locator("#undo-world")).to_be_visible()
        transformed = entity(world_revision(store), "house_1")
        assert transformed["yaw_deg"] == 22 and transformed["size_m"][0] > original["size_m"][0]
        progress.update()

        marker.scroll_into_view_if_needed()
        box = marker.bounding_box()
        if not box:
            raise RuntimeError("House marker is not visible")
        x, y = box["x"] + box["width"] / 2, box["y"] + box["height"] / 2
        page.mouse.move(x, y)
        page.mouse.down()
        page.mouse.move(x + 24, y + 13, steps=9)
        page.mouse.up()
        expect(form.locator("input[name=x]")).not_to_have_value(str(original["center_m"][0]), timeout=10000)
        arranged = entity(world_revision(store), "house_1")
        assert arranged["center_m"] != original["center_m"] and arranged["yaw_deg"] == 22
        page.screenshot(path=str(args.output / "01-transform.png"), full_page=True)
        progress.update()

        open_notes(page)
        page.locator("#revise-link").click()
        wait_for(page, "revise")
        page.locator("input[type=file]").set_input_files(str(image2))
        progress.set_postfix_str("SAM + Gemma on drawing 2")
        expect(page.locator("#apply-patch")).to_be_visible(timeout=270000)
        if page.locator("#confirm-water").is_visible():
            expect(page.locator("#apply-patch")).to_be_disabled()
            page.get_by_role("button", name="No river", exact=True).click()
        expect(page.locator("#apply-patch")).to_be_enabled()
        changes = page.locator("#changes").inner_text()
        assert "stall_2" in changes and "road_3" in changes
        assert "house_1" not in changes, changes
        page.screenshot(path=str(args.output / "02-preview.png"), full_page=True)
        progress.update()
        page.locator("#apply-patch").click()
        wait_for(page, "test")
        changed = world_revision(store)
        assert entity(changed, "house_1") == arranged
        assert entity(changed, "stall_1") == entity(r1, "stall_1")
        assert entity(changed, "stall_2")["center_m"] != entity(r1, "stall_2")["center_m"]
        assert entity(changed, "road_3")["path_m"] != entity(r1, "road_3")["path_m"]
        assert changed["route_m"] == r1["route_m"]
        page.screenshot(path=str(args.output / "03-world.png"), full_page=True)
        progress.update()

        page.get_by_role("button", name="Start playtest", exact=True).click()
        wait_for(page, "result", 180000)
        page.screenshot(path=str(args.output / "04-playtest.png"), full_page=True)
        timeline = read(sess / "timeline.json")
        job = timeline[-1]["job"]
        progress.update()

        page.locator("#undo-world").click()
        wait_for(page, "test")
        reverted = world_revision(store)
        assert reverted["scene_revision"] > changed["scene_revision"]
        assert entity(reverted, "stall_2") == entity(r1, "stall_2")
        assert entity(reverted, "road_3") == entity(r1, "road_3")
        assert entity(reverted, "house_1") == arranged
        page.screenshot(path=str(args.output / "05-undo.png"), full_page=True)
        progress.update()
        report = dict(session=sess.name, world=store.name, browser=browser.version, playtest_job=job, changes=changes,
                      revisions=[r1["scene_revision"], changed["scene_revision"], reverted["scene_revision"]],
                      house_before=original["center_m"], house_after=arranged["center_m"],
                      green_stall_before=entity(r1, "stall_2")["center_m"], green_stall_after=entity(changed, "stall_2")["center_m"],
                      page_errors=errors, wall_s=round(default_timer() - start, 2))
        (args.output / "result.json").write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
        print(json.dumps(report, ensure_ascii=False), flush=True)
        assert not errors


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("images", type=Path, nargs=2)
    parser.add_argument("output", type=Path)
    parser.add_argument("--url", default="http://localhost:3018/")
    run(parser.parse_args())


if __name__ == "__main__":
    main()
