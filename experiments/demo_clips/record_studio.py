"""Record one live Fast CV Studio session with the bridge-fix loop."""

import json
from pathlib import Path
import shutil
from time import perf_counter

from playwright.sync_api import expect, sync_playwright
from tqdm import tqdm

HERE = Path(__file__).resolve().parent
OUT = HERE / "artifacts"
SESSIONS = HERE.parents[1] / "runtime/studio_sessions"


def main():
    start = perf_counter()
    existing = set(SESSIONS.glob("*/timeline.json"))
    errors = []
    with sync_playwright() as playwright:
        with playwright.chromium.launch() as browser:
            ctx = browser.new_context(viewport={"width": 1600, "height": 1000},
                                      record_video_dir=OUT / "raw", record_video_size={"width": 1280, "height": 800})
            page = ctx.new_page()
            page.on("pageerror", lambda error: errors.append(str(error)))
            video = page.video

            def button(name):
                return page.get_by_role("button", name=name, exact=True)

            def check_screen(name, timeout=30_000):
                expect(page.locator(".m-main")).to_have_attribute("data-screen", name, timeout=timeout)

            try:
                with tqdm(total=7, desc="Recording Studio", unit="step") as progress:
                    page.goto("http://127.0.0.1:3017", wait_until="networkidle")
                    button("Drawing 2 (tilted bridge, 2 houses; code-drawn)").click(timeout=30_000)
                    button("Bring it to life").click()
                    check_screen("life", 120_000)
                    progress.update()

                    button("Build the world").click()
                    check_screen("test")
                    expect(page.locator("#bubble")).to_contain_text("It's alive!")
                    progress.update()

                    button("Start playtest").click()
                    check_screen("result", 300_000)
                    progress.update()

                    next_drawing = button("Draw the next version")
                    if next_drawing.count():
                        next_drawing.click()
                    else:
                        page.locator("#lab-notes-toggle").click()
                        page.locator("#revise-link").click()
                    button("Example: Drawing 2-B (wider river; code-drawn)").click()
                    apply_patch = button("Apply patch")
                    expect(apply_patch).to_be_visible(timeout=120_000)
                    checked = page.locator("#matches-checked")
                    if checked.count():
                        checked.click()
                    apply_patch.click()
                    check_screen("test")
                    progress.update()

                    button("Start playtest").click()
                    check_screen("result", 300_000)
                    page.screenshot(path=OUT / "studio_fall.png")
                    progress.update()

                    button("Fix my bridge").click()
                    check_screen("fix")
                    page.screenshot(path=OUT / "studio_fix.png")
                    button("Apply the fix").click()
                    check_screen("test")
                    progress.update()

                    button("Test again").click()
                    check_screen("result", 300_000)
                    page.screenshot(path=OUT / "studio_retest.png")
                    progress.update()
            finally:
                ctx.close()
            video_path = Path(video.path()).resolve()

    if errors:
        raise RuntimeError(f"Studio page errors: {errors}")
    created = set(SESSIONS.glob("*/timeline.json")) - existing
    if len(created) != 1:
        raise RuntimeError(f"Expected one fresh Studio timeline, found {len(created)}")
    timeline_path = created.pop()
    timeline = json.loads(timeline_path.read_text(encoding="utf-8"))
    if [item["revision"] for item in timeline] != [1, 2, 3]:
        raise RuntimeError("Studio recording did not complete all three revisions")
    recording = OUT / "studio_playwright.webm"
    shutil.copyfile(video_path, recording)
    status = {"session": timeline_path.parent.name, "file": recording.name,
              "job_ids": [item["job"] for item in timeline], "timeline": timeline,
              "wall_s": round(perf_counter() - start, 1), "page_errors": errors}
    (OUT / "studio_live.json").write_text(json.dumps(status, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({key: status[key] for key in ("session", "job_ids", "wall_s", "page_errors")}))


if __name__ == "__main__":
    main()
