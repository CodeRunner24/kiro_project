"""Record the Studio photo-to-world interface with a locally supplied test image."""

import argparse
import hashlib
import json
from pathlib import Path
import shutil
from timeit import default_timer

from playwright.sync_api import expect, sync_playwright
from tqdm import tqdm

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
OUT = HERE / "artifacts/lab-cut"
SESSIONS = ROOT / "runtime/studio_sessions"
TEST_PHOTO = ROOT / "experiments/drawing_3/artifacts/photo_synthetic.jpg"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--url", default="http://localhost:3025/")
    parser.add_argument("--photo", type=Path, default=TEST_PHOTO)
    parser.add_argument("--size-m", nargs=2, default=(80, 60), type=float)
    args = parser.parse_args()
    photo = args.photo.resolve()
    photo_hash = hashlib.sha256(photo.read_bytes()).hexdigest()
    before = {session.name for session in SESSIONS.iterdir()} if SESSIONS.exists() else set()
    OUT.mkdir(parents=True, exist_ok=True)
    started = default_timer()
    page_errors = []
    with sync_playwright() as p, tqdm(total=4, desc="Studio photo walkthrough", unit="step") as progress:
        with p.chromium.launch() as browser:
            page = browser.new_page(viewport={"width": 2560, "height": 1440}, reduced_motion="no-preference")
            page.on("pageerror", lambda exc: page_errors.append(str(exc)))
            page.goto(args.url, wait_until="networkidle")
            page.locator("input[type=file]").first.set_input_files(str(photo))
            expect(page.locator("#drawing-tag")).to_have_text("Your photo", timeout=45_000)
            page.screenshot(path=OUT / "studio-upload.png")
            progress.update()

            page.locator("#lab-notes-toggle").click()
            width, height = page.get_by_role("textbox").nth(0), page.get_by_role("textbox").nth(1)
            width.fill(f"{args.size_m[0]:g}")
            height.fill(f"{args.size_m[1]:g}")
            page.get_by_role("radio", name="Hybrid", exact=False).click()
            page.screenshot(path=OUT / "studio-method.png")
            page.get_by_role("button", name="Bring it to life", exact=True).click()
            expect(page.locator(".m-main")).to_have_attribute("data-screen", "life", timeout=420_000)
            page.screenshot(path=OUT / "studio-interpret.png")
            progress.update()

            page.get_by_role("button", name="Build the world", exact=True).click()
            expect(page.locator(".m-main")).to_have_attribute("data-screen", "test", timeout=60_000)
            page.screenshot(path=OUT / "studio-built.png")
            progress.update()

        candidates = [file.parent for file in SESSIONS.glob("*/upload.*") if file.parent.name not in before
                      and hashlib.sha256(file.read_bytes()).hexdigest() == photo_hash]
        if len(candidates) != 1 or page_errors:
            raise RuntimeError(f"Expected exactly one new session for this upload. Browser errors: {page_errors}")
        session = candidates[0]
        world = f"studio_{session.name}"
        effective = ROOT / "apps/world_mcp/worlds" / world / "rev_0001.json"
        interpret_log = [json.loads(line) for line in (session / "log.jsonl").read_text(encoding="utf-8").splitlines()]
        interpretations = [entry["data"]["mode"] for entry in interpret_log if entry["kind"] == "interpret"]
        if interpretations != ["hybrid"]:
            raise RuntimeError(f"Expected a live hybrid interpretation, found {interpretations}")
        input_file = f"input-photo{photo.suffix.lower()}"
        for name, source in ((input_file, photo), ("rectified.png", session / "drawing.png"),
                             ("overlay.png", session / "overlay.png"), ("scene.json", effective)):
            shutil.copyfile(source, OUT / name)
        scene = json.loads((OUT / "scene.json").read_text(encoding="utf-8"))
        if scene["world_size_m"] != list(args.size_m):
            raise RuntimeError(f"Built scene uses {scene['world_size_m']}, expected {args.size_m}")
        provenance = {"session": session.name, "world": world, "mode": "hybrid", "photo_sha256": photo_hash, "photo_file": input_file,
                      "input_provenance": "synthetic phone-style photo fixture" if photo == TEST_PHOTO else "supplied image",
                      "geometry_sha256": hashlib.sha256((OUT / "scene.json").read_bytes()).hexdigest(),
                      "world_size_m": scene["world_size_m"], "objects": len(scene["entities"]) - 1,
                      "route_points": len(scene["route_m"]), "elapsed_s": round(default_timer() - started, 1)}
        (OUT / "studio-session.json").write_text(json.dumps(provenance, indent=2) + "\n", encoding="utf-8")
        progress.update()
    print(json.dumps(provenance))


if __name__ == "__main__":
    main()
