"""Prepare the five local demo presets and record the market test from Unreal."""

import argparse
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import json
import os
import shutil
import socket
import subprocess
import sys
import time
from pathlib import Path
from urllib.error import URLError
from urllib.request import urlopen
import webbrowser
import zipfile

import cv2
import numpy as np
from tqdm import tqdm

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "apps/studio"))
import demo_worlds as D
import map_tests as M
import pipeline as P
from extract import ROUTE_EDGE_MARGIN_M
from crossing_repairs import crossing_repairs
from build_demo import sha256

OUT = D.PRESETS.parent
EVIDENCE = ROOT / "runtime/award-evidence"
WORLDS = ROOT / "apps/world_mcp/worlds"
INPUTS = EVIDENCE / "inputs"
MARKET = ROOT / "runtime/studio_sessions/769a8db3de"
RIVER = ROOT / "runtime/route-crossing-20261123/live/02_kivrimli_nehir"
ROCKY = ROOT / "experiments/drawing_3/artifacts"
INK = ROOT / "runtime/studio_sessions/0ff7e7afc4"  # hybrid SAM 3.1 + Gemma pass; the fast CV pass missed the houses
MARKER_ID = "checkpoint_1"
WEB = Path(__file__).with_name("frankenstein")
PAGES = OUT / "pages"
WORLD_CARDS = {
    "market": ("Village Market", "A well, a green stall, and two gameplay rules.", "Synthetic market sketch in a hand-drawn style."),
    "camp": ("Night Camp", "Tents and a campfire under moonlight.", "Synthetic camp sketch in a hand-drawn style."),
    "river": ("Winding River", "Follow the banks and bridge from paper to Unreal.", "Synthetic river sketch in a hand-drawn style."),
    "rocky": ("Rocky Trail", "Rocks, a hill, and a trail in the same scene.", "A programmatically drawn sample in a pen-and-paper style."),
    "parkour": ("Marked Course", "Follow the checkpoint and collectible marks.", "Synthetic sketch with Studio gameplay marks."),
}


def add_mark(image, center, size):
    """Add the documented purple square gameplay mark to a synthetic demo drawing."""
    h, w = image.shape[:2]
    x, y = (round(v / scale * n) for v, scale, n in zip(center, size, (w, h)))
    cv2.rectangle(image, (x - 8, y - 8), (x + 8, y + 8), (155, 55, 204), 3, cv2.LINE_AA)


def prepare():
    market = D.read(WORLDS / "studio_769a8db3de/rev_0001.json")
    mark = [58.0, 23.8, 0.0]
    market["entities"].append(dict(id=MARKER_ID, type="checkpoint", center_m=mark,
                                   size_m=list(P.GAMEPLAY_SYMBOLS["checkpoint"]), material_type="stone",
                                   drawing_color="purple", description="Delivery checkpoint near the well."))
    main = market["route_m"]
    delivery = [p for p in main if p[0] < 58] + [[58, 23.8], [73.44, 38.44]]
    market_config = dict(tests=[dict(name="Ana Yol", route=main),
                                dict(name="Teslimat", route=delivery, checkpoint=MARKER_ID, goal="stall_2")],
                         checkpoint_edit=dict(id=MARKER_ID, center_m=[55.8, 20.2, 0.0]))
    second = D.read(MARKET / "drawing_reference_0003.json")
    camp = D.read(EVIDENCE / "hybrid-ink/gece-kampi-yeni-scene-after.json")
    camp["time_of_day"] = "night"  # The moon is visible in the demo drawing.
    sources = {
        "market": (MARKET / "drawing.png", market, market_config),
        "camp": (INPUTS / "gece-kampi-yeni.png", camp, {}),
        "river": (RIVER / "drawing.png", D.read(RIVER / "scene.json"), {}),
        "rocky": (ROCKY / "drawing.png", D.read(ROCKY / "scene.json"), {}),
        "parkour": (INK / "drawing.png", D.read(INK / "scene.json"), {}),
    }
    for key, (paper, scene, settings) in tqdm(sources.items(), desc="Demo worlds", unit="world", file=sys.stdout):
        folder = D.PRESETS / key
        folder.mkdir(parents=True, exist_ok=True)
        scene = {**scene, "scene_revision": 1, "base_revision": 0}
        # Older sessions kept a red line that starts on the paper border; the tester needs ROUTE_EDGE_MARGIN_M.
        W, H = scene["world_size_m"]
        m = ROUTE_EDGE_MARGIN_M
        scene["route_m"] = [[round(min(max(x, m), W - m), 3), round(min(max(y, m), H - m), 3)] for x, y in scene["route_m"]]
        # A checkpoint drawn beside the red line (parkour) is a required stop: route the line through it, as a designer
        # does when Studio reports "missed checkpoint". Collectibles stay optional detours.
        marks = [e for e in scene["entities"] if e["type"] == "checkpoint"]
        if key == "parkour" and marks:
            route = [list(p) for p in scene["route_m"]]
            for e in sorted(marks, key=lambda e: e["center_m"][0]):
                x, y = e["center_m"][:2]
                i = next((k for k, p in enumerate(route) if p[0] > x), len(route) - 1)
                route.insert(i, [round(x, 3), round(y, 3)])
            scene["route_m"] = route
            scene["route_provenance"] = "drawn red line, routed through the drawn checkpoint"
        # Where the red line crosses water without reaching a drawn deck, accept Studio's own crossing preview, as a
        # designer would: stretch the drawn bridge onto the crossing ("align"), or add one where none is drawn ("add").
        options = {c["kind"]: c for c in crossing_repairs(scene)}
        fix = options.get("align") or options.get("add")
        if fix is not None:
            scene = fix["scene"]
            deck = next(e for e in scene["entities"] if e["id"] == fix["bridge"])
            deck["provenance"] = {**deck.get("provenance", {}), "decision": f"demo preset: Studio crossing preview '{fix['kind']}' accepted"}
            tqdm.write(f"{key}: {fix['kind']} {fix['bridge']} on the drawn river crossing")
        error = P.validate_scene(scene)
        if error:
            raise RuntimeError(f"{key}: {error}")
        image = cv2.imread(str(paper))
        if image is None:
            raise RuntimeError(f"Cannot open {paper}")
        if key == "market":
            add_mark(image, mark, scene["world_size_m"])
        cv2.imwrite(str(folder / "drawing.png"), image)
        P.overlay(image, scene, folder / "overlay.png")
        P.write_json(folder / "scene.json", scene)
        P.write_json(folder / "preset.json", settings)
    image = cv2.imread(str(MARKET / second["drawing"]))
    add_mark(image, market_config["checkpoint_edit"]["center_m"], market["world_size_m"])
    cv2.imwrite(str(D.PRESETS / "market/second.png"), image)
    P.write_json(D.PRESETS / "market/second.json", second["scene"])


def waits(session, revision, test, evidence):
    started = time.perf_counter()
    job = M.start(session, revision, test["id"])
    print(f"r{revision} {test['name']} · job {job}", flush=True)
    total = 2 * len(test["run_plan"])
    with tqdm(total=total, desc=f"r{revision} {test['name']}", unit="trial", file=sys.stdout) as bar:
        while True:
            status = P.JOBS.status(job)
            phase = status["phase"]
            count = total if phase == "completed" else max(0, status.get("trial", 1) - 1)
            bar.update(max(0, count - bar.n))
            if phase in ("failed", "cancelled"):
                log = Path(P.JOBS.path(job)) / "terminal.log"
                raise RuntimeError(f"{status['message']}\n{log.read_text(encoding='utf-8', errors='replace')[-2000:]}")
            if phase == "completed":
                break
            time.sleep(.8)
    case = "main" if test["name"] == "Ana Yol" else "delivery"
    folder = evidence / f"r{revision}-{case}"
    folder.mkdir(parents=True, exist_ok=True)
    for key, file in status["files"].items():
        shutil.copy2(file, folder / Path(file).name)
    result = status["result"]
    return dict(revision=revision, case=case, job=job, seed=test["seed"], result=f"r{revision}-{case}/result.json",
                plot=f"r{revision}-{case}/result.png", elapsed_s=round(time.perf_counter() - started, 2),
                scores=result["summary"], metadata=result["metadata"])


def verify_market():
    session = P.Session()
    D.open_world(session, "market")
    evidence = OUT / "market-proof"
    evidence.mkdir(parents=True, exist_ok=True)
    P.JOBS = P.Playtests(evidence / "jobs")
    main, delivery = M.definitions(session)
    recorded = []

    def run(revision, test):
        row = waits(session, revision, test, evidence)
        recorded.append(row)
        P.write_json(evidence / "index.json", dict(session=session.id, runs=recorded))
        print(f"{row['elapsed_s']} s · " + " / ".join(s["label"] for s in row["scores"]), flush=True)
        return row

    run(1, main)
    run(1, delivery)
    D.plan_redraw(session, 1)
    second = P.apply_revision(session)
    if not second["applied"]:
        raise RuntimeError(second)
    revision = second["new_revision"]
    run(revision, main)
    run(revision, delivery)
    preview = M.repair(session, delivery["id"], revision)
    P.write_json(evidence / "repair.json", preview)
    third = M.apply_repair(session, preview)
    run(third["new_revision"], delivery)
    expected = [5, 5, 5, 0, 5]
    actual = [[s["successes"] for s in r["scores"]] for r in recorded]
    if actual != [[n, n] for n in expected] or not all(s["missed_checkpoints"] == 5 for s in recorded[3]["scores"]):
        raise RuntimeError(f"Expected both controllers to score {expected}, got {actual}")
    for pair in ((0, 2), (1, 3), (1, 4)):
        if not M._comparable(*(recorded[i] for i in pair)):
            raise RuntimeError("World revisions did not use the same test and start plan")
    print(f"Verified five Unreal jobs · {evidence / 'index.json'}", flush=True)


def capture():
    for key in tqdm(sorted(D.KEYS), desc="Unreal captures", unit="world", file=sys.stdout):
        folder = D.PRESETS / key
        session = P.Session()
        info = D.open_world(session, key)
        scene = P.STORE.effective(P.world_name(session))
        digest = P.scene_sha256(scene)
        if (folder / "capture.json").exists() and (folder / "unreal.jpg").exists():
            record = D.read(folder / "capture.json")
            if (record["scene_sha256"] == digest and record["paper_sha256"] == sha256(folder / "drawing.png")
                    and has_scene_detail(cv2.imread(str(folder / "unreal.jpg")))):
                tqdm.write(f"{key} · keeping verified Unreal capture")
                continue
        started = time.perf_counter()
        tqdm.write(f"{key} · capturing {P.world_name(session)} r{info['revision']}")
        player = ROOT / "runtime/player-win64-r3/Windows/SketchWorld"
        executable = player / "Binaries/Win64/SketchWorld.exe"
        pose = "35,35,8,-22,-117" if key == "camp" else None
        if executable.is_file():
            png = capture_with_player(player, executable, session, scene, pose)
        else:
            png = P.render(session, "frankenstein", offscreen=True, pose=pose)
        image = cv2.imread(str(png))
        if not has_scene_detail(image):
            raise RuntimeError(f"Unreal produced an empty image for {key}")
        cv2.imwrite(str(folder / "unreal.jpg"), image, [cv2.IMWRITE_JPEG_QUALITY, 90])
        P.write_json(folder / "capture.json", dict(world=P.world_name(session), revision=info["revision"],
                     scene_sha256=digest, paper_sha256=sha256(folder / "drawing.png"),
                     unreal_sha256=sha256(folder / "unreal.jpg"), elapsed_s=round(time.perf_counter() - started, 2)))



def has_scene_detail(image):
    return image is not None and float(np.mean(cv2.Canny(image, 30, 90) > 0)) > .003


def capture_with_player(player, exe, session, scene, pose):
    out = session.path("demo-capture")
    out.mkdir(exist_ok=True)
    fixture = player / "Content/Scenes" / f"frankenstein_{session.id}.json"
    png, log = out / "baseline_unreal.png", out / "engine.log"
    command = [str(exe), "-RenderOffscreen", "-Unattended", "-NoSound", "-NoScreenMessages", "-ForceRes", "-ResX=1280",
               "-ResY=960", "-handleensurepercent=0", f"-SketchBaseline={fixture.name}",
               f"-SketchRevision={fixture.name}", "-SketchCaptureView=perspective",
               f"-SketchCaptureDir={out}", f"-abslog={log}"]
    if pose:
        command.append(f"-SketchCapturePose={pose}")
    print(subprocess.list2cmdline(command), flush=True)
    P.write_json(fixture, scene)
    try:
        subprocess.run(command, cwd=exe.parent, timeout=85, check=True)
        message = log.read_text(encoding="utf-8", errors="replace")
        if not png.is_file() or f"baseline input: [{fixture.name}]" not in message or "Cannot read scene fixture" in message:
            raise RuntimeError(f"Packed Unreal did not capture {fixture.name}. See {log}.")
        return png
    finally:
        fixture.unlink(missing_ok=True)


def web_film():
    source = EVIDENCE / "frankenstein-film/Sketch-World-Its-Alive.mp4"
    output = OUT / "film-web.mp4"
    stamp = OUT / "film-web.json"
    if output.is_file() and stamp.is_file():
        manifest = D.read(stamp)
        if manifest == {"input": sha256(source), "output": sha256(output)} and output.stat().st_size < 25 * 1024**2:
            return output
    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg:
        raise RuntimeError("FFmpeg is required to prepare the Cloudflare video.")
    encoded = OUT / "film-encoding.mp4"
    command = [ffmpeg, "-hide_banner", "-loglevel", "error", "-stats", "-y", "-i", str(source),
               "-vf", "scale=1280:-2", "-c:v", "libx264", "-preset", "fast", "-b:v", "3300k", "-maxrate", "3700k",
               "-bufsize", "7400k", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "128k", "-movflags", "+faststart", str(encoded)]
    print(subprocess.list2cmdline(command), flush=True)
    subprocess.run(command, check=True)
    if encoded.stat().st_size >= 25 * 1024**2:
        raise RuntimeError("The web film exceeds the Cloudflare Pages asset limit.")
    encoded.replace(output)
    P.write_json(stamp, {"input": sha256(source), "output": sha256(output)})
    return output


def market_proof(output):
    evidence = OUT / "market-proof"
    index = evidence / "index.json"
    if not index.is_file():
        return []
    record = D.read(index)
    rows = record["runs"]
    if len(rows) != 5 or [[s["successes"] for s in row["scores"]] for row in rows] != [[5, 5], [5, 5], [5, 5], [0, 0], [5, 5]]:
        return []
    if not all(s["missed_checkpoints"] == 5 for s in rows[3]["scores"]):
        return []
    if not all(M._comparable(rows[a], rows[b]) for a, b in ((0, 2), (1, 3), (1, 4))):
        return []
    proof_folder = output / "proof"
    proof_folder.mkdir(exist_ok=True)
    proof = []
    steps = [("First sketch", "Both routes passed with both controllers."),
             ("Second sketch", "Main Route passed. Delivery Route missed the required checkpoint beside the well."),
             ("After repair", "Level Doctor's proposal was approved. Delivery Route was tested again from the same five starts.")]
    session = P.Session(record["session"])
    for revision, (title, note) in enumerate(steps, 1):
        cases = []
        for row in (r for r in rows if r["revision"] == revision):
            key = f"r{revision}-{row['case']}"
            shutil.copy2(evidence / row["result"], proof_folder / f"{key}.json")
            shutil.copy2(evidence / row["plot"], proof_folder / f"{key}-all-runs.png")
            scores = [dict(label="PPO" if s["controller"] == "ppo_jump" else "Reactive", score=f"{s['successes']}/{s['runs']}")
                      for s in row["scores"]]
            cases.append(dict(name="Main Route" if row["case"] == "main" else "Delivery Route",
                              scores=scores, passed=all(s["successes"] == s["runs"] for s in row["scores"])))
        data = D.read(proof_folder / f"r{revision}-delivery.json")
        delivery = next(r for r in rows if r["revision"] == revision and r["case"] == "delivery")
        scene = D.read(evidence / "jobs" / delivery["job"] / "request.json")["scene"]
        if P.scene_sha256(scene) != data["metadata"]["scene_sha256"]:
            raise RuntimeError("Recorded trace does not match the saved market scene")
        trace = M.trace_image(session, revision, data, 0, scene=scene)
        shutil.copy2(trace, proof_folder / f"r{revision}-trace.png")
        proof.append(dict(revision=revision, title=title, note=note, cases=cases,
                          image=f"proof/r{revision}-trace.png", result=f"proof/r{revision}-delivery.json"))
    return proof


def copy_classic_demo(output):
    classic = output / "classic"
    shutil.copytree(EVIDENCE / "static-demo", classic, dirs_exist_ok=True)
    data_file, index = classic / "data.json", classic / "index.html"
    data = D.read(data_file)
    original_link = data["run_it_url"]
    data["run_it_url"] = "../"
    P.write_json(data_file, data)
    index.write_text(index.read_text(encoding="utf-8")
                     .replace(f'href="{original_link}" target="_blank" rel="noopener"', 'href="../"')
                     .replace("Run it yourself ↗", "Back to Frankenstein Lab ↗"), encoding="utf-8")


def bundle():
    PAGES.mkdir(parents=True, exist_ok=True)
    for name in ("index.html", "lab.css", "lab.js"):
        shutil.copy2(WEB / name, PAGES / name)
    fonts = PAGES / "fonts"
    fonts.mkdir(exist_ok=True)
    for name in ("Fredoka-wdth-wght.ttf", "OFL-Fredoka.txt"):
        shutil.copy2(P.HERE / "assets/fonts" / name, fonts / name)
    shutil.copy2(web_film(), PAGES / "film.mp4")
    worlds = []
    for key, (title, note, source) in WORLD_CARDS.items():
        origin, target = D.PRESETS / key, PAGES / "worlds" / key
        target.mkdir(parents=True, exist_ok=True)
        record = D.read(origin / "capture.json")
        if (record["paper_sha256"] != sha256(origin / "drawing.png") or
                record["unreal_sha256"] != sha256(origin / "unreal.jpg") or
                not has_scene_detail(cv2.imread(str(origin / "unreal.jpg")))):
            raise RuntimeError(f"The captured assets for {key} no longer match the recorded fingerprints.")
        for name in ("drawing.png", "overlay.png", "unreal.jpg", "capture.json"):
            shutil.copy2(origin / name, target / name)
        image = cv2.imread(str(origin / "drawing.png"))
        h, w = image.shape[:2]
        cv2.imwrite(str(target / "thumb.jpg"), cv2.resize(image, (400, round(h * 400 / w)), interpolation=cv2.INTER_AREA),
                    [cv2.IMWRITE_JPEG_QUALITY, 88])
        asset = f"worlds/{key}"
        worlds.append(dict(id=key, title=title, note=note, source=source, drawing=f"{asset}/drawing.png",
                           overlay=f"{asset}/overlay.png", unreal=f"{asset}/unreal.jpg", thumb=f"{asset}/thumb.jpg"))
    proof = market_proof(PAGES)
    if not proof:
        raise RuntimeError("Run the full market verification before packaging the demo.")
    P.write_json(PAGES / "worlds.json", dict(worlds=worlds, proof=proof))
    P.write_json(PAGES / "local-studio.json", {"url": None, "ready": False})
    copy_classic_demo(PAGES)
    studio_image = cv2.imread(str(EVIDENCE / "frankenstein-film/browser/interpreted.png"))
    if studio_image is None:
        raise RuntimeError("The recorded Studio walkthrough screenshot is missing.")
    cv2.imwrite(str(PAGES / "studio-tour.jpg"), studio_image, [cv2.IMWRITE_JPEG_QUALITY, 92])
    files = [path for path in PAGES.rglob("*") if path.is_file()]
    for path in files:
        if path.stat().st_size > 25 * 1024**2:
            raise RuntimeError(f"{path} exceeds the 25 MiB Cloudflare Pages asset limit")
    archive = OUT / "sketch-world-cloudflare-pages.zip"
    with zipfile.ZipFile(archive, "w", compression=zipfile.ZIP_DEFLATED) as zip_file:
        for path in files:
            zip_file.write(path, path.relative_to(PAGES).as_posix())
    print(f"Free Pages bundle · {len(files)} files · {archive.stat().st_size / 1024**2:.1f} MiB · {archive}", flush=True)


def serve(port, studio_port, studio_python=None, enable_studio=True, open_browser=True, attach=False):
    if not (PAGES / "worlds.json").is_file():
        raise RuntimeError("Build the local Pages directory with frankenstein.py bundle first.")
    if attach and not studio_port:
        raise RuntimeError("--attach requires the running Studio's --studio-port.")
    if enable_studio and not attach:
        with socket.socket() as probe:
            if sys.platform == "win32":
                probe.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
            try:
                probe.bind(("127.0.0.1", studio_port))
            except OSError as exc:
                raise RuntimeError(f"Studio port {studio_port} is in use. Choose another with --studio-port.") from exc
            studio_port = probe.getsockname()[1]
    endpoint = f"http://127.0.0.1:{studio_port}"

    class Handler(SimpleHTTPRequestHandler):
        def do_GET(self):
            if self.path != "/local-studio.json" or not enable_studio:
                return super().do_GET()
            try:
                with urlopen(f"{endpoint}/ping", timeout=.5) as response:
                    ready = response.status == 200
            except (OSError, URLError):
                ready = False
            data = json.dumps({"url": endpoint, "ready": ready}).encode()
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Cache-Control", "no-store")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def copyfile(self, source, output):
            try:
                super().copyfile(source, output)
            except (BrokenPipeError, ConnectionResetError):
                pass  # The browser can close a film or image request while it streams.

    studio = None
    with ThreadingHTTPServer(("127.0.0.1", port), partial(Handler, directory=str(PAGES))) as server:
        if enable_studio and not attach:
            candidates = (P.HERE / ".venv/Scripts/python.exe",)
            python = studio_python or next((path for path in candidates if path.is_file()), sys.executable)
            env = dict(os.environ, REFLEX_API_URL=endpoint, REFLEX_BACKEND_HOST="127.0.0.1", PYTHONUTF8="1",
                       REFLEX_UPLOADED_FILES_DIR=str(OUT / "studio-uploads"), REFLEX_STATE_DIRECTORY=str(OUT / "studio-states"),
                       REFLEX_WEB_WORKDIR=str(OUT / "studio-web"))
            command = [str(python), "-m", "reflex", "run", "--env", "prod", "--frontend-port", str(studio_port),
                       "--backend-port", str(studio_port), "--backend-host", "127.0.0.1"]
            print(subprocess.list2cmdline(command), flush=True)
            studio = subprocess.Popen(command, cwd=P.HERE, env=env)
        url = f"http://127.0.0.1:{port}/"
        print(f"Frankenstein Lab · {url}", flush=True)
        if open_browser:
            webbrowser.open(url)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass
        finally:
            if studio is not None and studio.poll() is None:
                studio.terminate()
                studio.wait(timeout=15)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("step", choices=("prepare", "verify", "capture", "film", "bundle", "serve"))
    parser.add_argument("--port", type=int, default=4188)
    parser.add_argument("--studio-port", type=int, default=0, help="Reflex port (defaults to an available local port)")
    parser.add_argument("--studio-python", type=Path)
    parser.add_argument("--recorded-only", action="store_true")
    parser.add_argument("--no-browser", action="store_true")
    parser.add_argument("--attach", action="store_true", help="use a Studio process already running on --studio-port")
    args = parser.parse_args()
    if args.step == "serve":
        serve(args.port, args.studio_port, args.studio_python, not args.recorded_only, not args.no_browser, args.attach)
    else:
        {"prepare": prepare, "verify": verify_market, "capture": capture, "film": web_film, "bundle": bundle}[args.step]()


if __name__ == "__main__":
    main()
