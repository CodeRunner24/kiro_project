"""Drawing v3 end to end (R-12 curved river, R-13 outlines, R-14 identity) on code-drawn synthetic inputs.

    python experiments/drawing_v3/make_drawings.py      # inputs + truth.json (run first)
    python experiments/drawing_v3/run.py cv             # (a) CV interpretation of a and b, measured against truth
    python experiments/drawing_v3/run.py hybrid         # (b) SAM 3.1 + Gemma 4 12B on a; then `ollama stop gemma4:12b`
    python experiments/drawing_v3/run.py world          # (c) world 'drawing_v3' from fixture drawing_v3_a, Unreal render r1, playtest r1
    python experiments/drawing_v3/run.py revision       # (d) diff with b -> preview -> apply -> render r2 -> playtest r2
    python experiments/drawing_v3/run.py report         # RESULTS.html (Turkish, images embedded)
    python experiments/drawing_v3/run.py all            # all of the above in order

Every number comes from code measurements against truth.json or from Unreal (render PNGs, playtest result.json).
Raw SAM/Gemma files stay untouched in artifacts/hybrid_a/; the derived scene is scene_hybrid_a.checked.json.
The world/revision steps refuse to run twice (the world store keeps the history; start a new world name instead).
"""
import base64
import html
import json
import math
import shutil
import subprocess
import sys
import time
from pathlib import Path

import cv2
import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
A = HERE / "artifacts"
for p in ("apps/sketch_to_world", "apps/world_mcp", "apps/studio", "scripts"):
    sys.path.insert(0, str(ROOT / p))
from extract import build_scene, entities_from_masks, extract, scene_schema, DrawingError  # noqa: E402
from revision import diff  # noqa: E402
from world_store import WorldStore, bridge_checks  # noqa: E402
from playtest import Playtests  # noqa: E402
from kiro_checks import validate_scene  # noqa: E402
from pipeline import overlay, SAM_PY, UE, PROJECT, SCENES, GEMMA  # noqa: E402

WORLD_NAME, FIXTURE = "drawing_v3", "drawing_v3_a"
RENDER_FIX = "studio_drawing_v3_render"     # git-ignored runtime fixture (same convention as Studio renders)
LABEL = "code-drawn synthetic image (not a hand drawing or photo)"


def load(name):
    return json.loads((A / name).read_text(encoding="utf-8"))


def save(name, data):
    (A / name).parent.mkdir(parents=True, exist_ok=True)
    (A / name).write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")


def update(name, key, value):
    data = load(name) if (A / name).exists() else {}
    data[key] = value
    save(name, data)


# ---------- measurement ----------
def seg_dist(p, path):
    best = math.inf
    for a, b in zip(path, path[1:]):
        a, b, q = np.array(a, float), np.array(b, float), np.array(p, float)
        t = np.clip(np.dot(q - a, b - a) / max(np.dot(b - a, b - a), 1e-12), 0, 1)
        best = min(best, float(np.linalg.norm(q - (a + t * (b - a)))))
    return best


def dense(path, step=0.25):
    out = []
    for a, b in zip(path, path[1:]):
        n = max(1, int(math.dist(a, b) / step))
        out += [(a[0] + (b[0] - a[0]) * i / n, a[1] + (b[1] - a[1]) * i / n) for i in range(n)]
    return out + [tuple(path[-1])]


def region_mask(e, shape, world):
    """The footprint Unreal builds: outline_m polygon, else the ellipse inscribed in the bbox."""
    sx, sy = world[0] / shape[1], world[1] / shape[0]
    m = np.zeros(shape, np.uint8)
    if e.get("outline_m"):
        cv2.fillPoly(m, [np.round(np.array([[x / sx, y / sy] for x, y in e["outline_m"]])).astype(np.int32)], 255)
    else:
        c, s = e["center_m"], e["size_m"]
        cv2.ellipse(m, ((c[0] / sx, c[1] / sy), (s[0] / sx, s[1] / sy), 0), 255, -1)
    return m > 0


def iou(a, b):
    return round(float((a & b).sum()) / max(int((a | b).sum()), 1), 3)


def truth_name(e, tv):
    if e["type"] == "house":
        return min(tv["houses"], key=lambda k: math.dist(tv["houses"][k]["center_m"], e["center_m"][:2]))
    return e["type"]


def measure(scene, tv, world):
    ents = scene["entities"]
    by = lambda t: [e for e in ents if e["type"] == t]
    out = dict(entity_counts={t: len(by(t)) for t in sorted({e["type"] for e in ents})}, schema_version=scene["schema_version"],
               contract=validate_scene(scene) or "valid")
    rv = by("river")[0]
    path = rv.get("path_m") or [[rv["center_m"][0], 0.0], [rv["center_m"][0], world[1]]]
    d = [seg_dist(p, path) for p in tv["river"]["centerline_m"]]
    width = rv["width_m"] if rv.get("path_m") else rv["size_m"][0]
    out["river"] = dict(model="path_m polyline + constant width_m" if rv.get("path_m") else "straight box", path_points=len(path) if rv.get("path_m") else 0,
                        centerline_mean_error_m=round(float(np.mean(d)), 3), centerline_max_error_m=round(float(np.max(d)), 3),
                        centerline_samples=len(d), width_m=width, true_width_m=tv["river"]["width_m"], width_error_m=round(abs(width - tv["river"]["width_m"]), 3))
    for typ in ("forest", "lake"):
        es = by(typ)
        truth = cv2.imread(str(A / tv[typ]["mask"]), 0) > 127
        if not es:
            out[typ] = dict(found=False); continue
        e = max(es, key=lambda q: iou(region_mask(q, truth.shape, world), truth))
        out[typ] = dict(found=True, shape="outline_m polygon" if e.get("outline_m") else "bbox ellipse (no outline_m)",
                        outline_points=len(e.get("outline_m", [])), iou_vs_truth=iou(region_mask(e, truth.shape, world), truth),
                        bbox_ellipse_iou_vs_truth=iou(region_mask({k: v for k, v in e.items() if k != "outline_m"}, truth.shape, world), truth))
    houses = {}
    for k, t in tv["houses"].items():
        cands = by("house")
        if not cands:
            houses[k] = dict(found=False); continue
        e = min(cands, key=lambda q: math.dist(q["center_m"][:2], t["center_m"]))
        tb = t["bbox_m"]
        houses[k] = dict(found=True, entity=e["id"], center_error_m=round(math.dist(e["center_m"][:2], t["center_m"]), 3),
                         size_error_m=[round(abs(e["size_m"][0] - (tb[2] - tb[0])), 3), round(abs(e["size_m"][1] - (tb[3] - tb[1])), 3)])
    out["houses"] = houses
    br = by("bridge")
    if br:
        b, tb = br[0], tv["bridge"]
        out["bridge"] = dict(found=len(br), length_m=b["size_m"][0], length_error_m=round(abs(b["size_m"][0] - tb["length_m"]), 3),
                             width_error_m=round(abs(b["size_m"][1] - tb["width_m"]), 3), center_error_m=round(math.dist(b["center_m"][:2], tb["center_m"]), 3),
                             yaw_deg=b.get("yaw_deg", 0))
    else:
        out["bridge"] = dict(found=0)
    rd = by("road")
    if rd:
        dd = [seg_dist(p, rd[0]["path_m"]) for p in dense(tv["road"]["path_m"])]
        out["road"] = dict(found=len(rd), centerline_mean_error_m=round(float(np.mean(dd)), 3), width_m=rd[0]["width_m"],
                           width_error_m=round(abs(rd[0]["width_m"] - tv["road"]["width_m"]), 3))
    else:
        out["road"] = dict(found=0)
    if len(scene.get("route_m", [])) >= 2:
        dr = [seg_dist(p, scene["route_m"]) for p in dense(tv["route_m"])]
        out["route"] = dict(points=len(scene["route_m"]), mean_error_m=round(float(np.mean(dr)), 3), max_error_m=round(float(np.max(dr)), 3))
    return out


# ---------- (a) CV ----------
def cmd_cv():
    truth = load("truth.json"); world = truth["world_size_m"]; res = {}
    for v in ("a", "b"):
        img = cv2.imread(str(A / f"drawing_v3_{v}.png"))
        t = time.perf_counter()
        scene, report = build_scene(img, world, "user (declared for the code-drawn input; also written on it)", [],
                                    source=dict(file=f"experiments/drawing_v3/artifacts/drawing_v3_{v}.png", kind=LABEL))
        wall = round(time.perf_counter() - t, 3)
        save(f"cv_{v}/scene.json", scene); save(f"cv_{v}/report.json", report)
        overlay(img, scene, A / f"cv_{v}/overlay.png")
        res[f"cv_{v}"] = dict(input=LABEL, wall_s=wall, runs=1, **measure(scene, truth["versions"][v], world))
        print(f"cv {v}: {wall} s", json.dumps(res[f"cv_{v}"]["river"]))
    for k, v in res.items():
        update("measure.json", k, v)


# ---------- (b) hybrid ----------
def cmd_hybrid():
    truth = load("truth.json"); world = truth["world_size_m"]
    img_path = A / "drawing_v3_a.png"; out = A / "hybrid_a"
    if out.exists():
        sys.exit(f"{out} exists; raw model output is never overwritten (use a new folder)")
    t = time.perf_counter()
    p = subprocess.run([str(SAM_PY), "-u", str(ROOT / "apps/sketch_to_world/hybrid.py"), str(img_path), str(out)],
                       capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=1200, cwd=str(ROOT))
    wall = round(time.perf_counter() - t, 1)
    (A / "hybrid_a.stdout.log").write_text(p.stdout + "\n--- stderr ---\n" + p.stderr, encoding="utf-8")
    stop = subprocess.run(["ollama", "stop", GEMMA], capture_output=True, text=True)
    ps = subprocess.run(["ollama", "ps"], capture_output=True, text=True).stdout
    info = dict(command=f"{SAM_PY} -u apps/sketch_to_world/hybrid.py artifacts/drawing_v3_a.png artifacts/hybrid_a", returncode=p.returncode,
                wall_s=wall, runs=1, models=dict(segmentation="SAM 3.1 (checkpoint ref D:/sketchworld_models/sam31_checkpoint.json)",
                                                 verifier=f"{GEMMA} via Ollama (temperature 0, seed 42, num_ctx 12288; see hybrid_a/verify.gemma.json)"),
                ollama_stop_returncode=stop.returncode, ollama_ps_after=ps.strip(), input=LABEL)
    if p.returncode:
        info["error"] = p.stderr[-1500:]
        update("measure.json", "hybrid_a", info); sys.exit("hybrid run failed; see artifacts/hybrid_a.stdout.log")
    log = json.loads((out / "hybrid_log.json").read_text(encoding="utf-8"))
    info.update(sam_load_and_image_s=log.get("sam_load_and_image_s"), gemma_verify_s=log.get("gemma_verify_s"))
    masks = {}
    for f in sorted(out.glob("final_*.png")):
        masks.setdefault(f.stem.split("_")[1], []).append((cv2.imread(str(f), 0) > 127).astype(np.uint8) * 255)
    info["final_masks"] = {k: len(v) for k, v in masks.items()}
    img = cv2.imread(str(img_path))
    try:
        ents = entities_from_masks(masks, world, img.shape)
    except DrawingError as ex:
        info["error"] = f"entities_from_masks: {ex}"
        update("measure.json", "hybrid_a", info); sys.exit(info["error"])
    _, route, _ = extract(img, world)
    scene = dict(schema_version=scene_schema(ents), scene_revision=1, base_revision=0, units="meters", world_size_m=world,
                 scale_source="user (declared for the code-drawn input)", original_prompt="", source_image=dict(file="drawing_v3_a.png", kind=LABEL),
                 description="Hybrid SAM 3.1 + Gemma 4 12B masks -> entities_from_masks (derived; raw files in hybrid_a/)", entities=ents, route_m=route)
    save("scene_hybrid_a.checked.json", scene)
    overlay(img, scene, A / "overlay_hybrid_a.png")
    info.update(measure(scene, truth["versions"]["a"], world))
    update("measure.json", "hybrid_a", info)
    print("hybrid a:", json.dumps({k: info[k] for k in ("wall_s", "final_masks", "river", "contract")}))


# ---------- Unreal render and playtest ----------
def render(store, label):
    scene = store.effective(WORLD_NAME)
    # A fresh -game process starts at revision 0 and rejects r2/base 1 as stale, so the render copy is rebased to r1/base 0
    # (same entities; found when the first r2 render came out empty, kept in render_r2_attempt1_stale/).
    (SCENES / f"{RENDER_FIX}.json").write_text(json.dumps({**scene, "scene_revision": 1, "base_revision": 0}, ensure_ascii=False), encoding="utf-8")
    out = A / f"render_{label}"
    if out.exists():
        sys.exit(f"{out} exists; not overwriting")
    out.mkdir(parents=True)
    save(f"render_{label}/scene.json", scene)
    t = time.perf_counter()
    cmd = [str(UE), str(PROJECT), "/Game/SketchWorld/Maps/Demo", "-game", "-windowed", "-ResX=1280", "-ResY=960", "-WinX=60", "-WinY=60",
           "-ForceRes", "-unattended", "-nosound", f"-SketchBaseline={RENDER_FIX}.json", f"-SketchRevision={RENDER_FIX}.json",
           "-SketchCaptureView=perspective", f"-SketchCaptureDir={out}", f"-abslog={out / 'capture.log'}"]
    subprocess.run(cmd, timeout=240)
    png = out / "baseline_unreal.png"
    for _ in range(40):
        if png.exists():
            break
        time.sleep(1)
    info = dict(revision=scene["scene_revision"], wall_s=round(time.perf_counter() - t, 1), png=str(png.relative_to(HERE)) if png.exists() else None,
                command=" ".join(cmd[2:]).replace(str(out), f"artifacts/render_{label}"))
    update("run_info.json", f"render_{label}", info)
    print("render", label, info["wall_s"], "s", "ok" if png.exists() else "NO PNG")
    return info


def playtest(store, label, route):
    jobs = Playtests()
    scene = store.effective(WORLD_NAME)
    out = A / f"playtest_{label}"
    if out.exists():
        sys.exit(f"{out} exists; not overwriting")
    t0 = time.time()
    job = jobs.start(WORLD_NAME, scene["scene_revision"], scene, route, "both")
    while True:
        st = jobs.status(job)
        if st["phase"] in ("completed", "failed", "cancelled"):
            break
        time.sleep(3)
    wall = round(time.time() - t0, 1)
    out.mkdir(parents=True)
    folder = jobs.path(job)
    for name in ("request.json", "status.json", "result.json", "result.png", "terminal.log", "engine.log"):
        if (Path(folder) / name).is_file():
            shutil.copy2(Path(folder) / name, out / name)
    if jobs.active:
        jobs.active[1].wait(timeout=60)
    summary = []
    if st["phase"] == "completed":
        res = json.loads((out / "result.json").read_text(encoding="utf-8"))
        summary = [dict(controller=r["controller"], controller_kind=r["controller_kind"], result=r["result"], success=r["success"],
                        checkpoints=f"{r['checkpoints_reached']}/{r['total_checkpoints']}", simulation_s=r["simulation_s"],
                        floor_sequence=r["floor_sequence"], bridge_crossings=r["bridge_crossings"]) for r in res["results"]]
    info = dict(job_id=job, folder=f"apps/world_mcp/runs/{job}", revision=scene["scene_revision"], phase=st["phase"], message=st.get("message"),
                wall_s=wall, runs=1, reset_seed=0, ppo="deterministic=True", controllers="both (ppo = frozen RL policy; reactive = hand-written reference, not RL)",
                bridge_checks_2d=bridge_checks(scene["entities"]), results=summary)
    update("run_info.json", f"playtest_{label}", info)
    print("playtest", label, st["phase"], wall, "s", json.dumps([(s["controller"], s["result"], s["checkpoints"]) for s in summary]))
    return info


# ---------- (c) world ----------
def cmd_world():
    store = WorldStore()
    if WORLD_NAME in store.list():
        sys.exit(f"World {WORLD_NAME!r} already exists; the experiment does not overwrite it")
    scene = load("cv_a/scene.json")
    fx = SCENES / f"{FIXTURE}.json"
    text = json.dumps(scene, indent=2, ensure_ascii=False) + "\n"
    if fx.exists() and fx.read_text(encoding="utf-8") != text:
        sys.exit(f"{fx} exists with different content; not overwriting")
    fx.write_text(text, encoding="utf-8")
    info = store.create(WORLD_NAME, FIXTURE)
    update("run_info.json", "world_r1", dict(world=WORLD_NAME, fixture=f"Content/Scenes/{FIXTURE}.json (CV scene of drawing a)", revision=info["revision"],
                                             entities=len(info["entities"]), bridge_checks_2d=info["bridge_checks"], sha256=info["effective_scene_sha256"]))
    render(store, "r1")
    playtest(store, "r1", scene["route_m"])


# ---------- (d) revision ----------
def cmd_revision():
    store = WorldStore(); truth = load("truth.json")
    if store.revision(WORLD_NAME) != 1:
        sys.exit(f"World {WORLD_NAME!r} is at revision {store.revision(WORLD_NAME)}, expected 1; not applying twice")
    old, new = store.effective(WORLD_NAME), load("cv_b/scene.json")
    t = time.perf_counter()
    ops, matches = diff(old, new)
    diff_s = round(time.perf_counter() - t, 4)
    finite = [{**m, "margin": None if math.isinf(m["margin"]) else m["margin"]} for m in matches]
    ta, tb = truth["versions"]["a"], truth["versions"]["b"]
    olds, news = {e["id"]: e for e in old["entities"]}, {e["id"]: e for e in new["entities"]}
    checked = [dict(old_id=m["old_id"], new_extraction_id=m["new_extraction_id"], true_old=truth_name(olds[m["old_id"]], ta),
                    true_new=truth_name(news[m["new_extraction_id"]], tb)) for m in matches if m["type"] != "terrain"]
    for c in checked:
        c["correct"] = c["true_old"] == c["true_new"]
    save("revision/ops.json", ops); save("revision/matches.json", finite)
    preview = store.patch(WORLD_NAME, old["scene_revision"], ops, "preview") if ops else None
    save("revision/preview.json", preview)
    applied = store.patch(WORLD_NAME, old["scene_revision"], ops, "apply") if ops else None
    save("revision/apply.json", applied)
    ident = dict(matches_correct=sum(c["correct"] for c in checked), matches_total=len(checked), checked=checked,
                 ambiguous=[m for m in finite if m["ambiguous"]], ops=[dict(op=o["op"], id=o.get("id", o.get("entity", {}).get("id")),
                                                                         fields=sorted(o.get("set", {}))) for o in ops],
                 adds=sum(o["op"] == "add" for o in ops), deletes=sum(o["op"] == "delete" for o in ops), diff_s=diff_s,
                 applied=bool(applied and applied.get("applied")), new_revision=applied and applied.get("new_revision"))
    update("measure.json", "identity_a_to_b", ident)
    print("identity:", ident["matches_correct"], "/", ident["matches_total"], "ambiguous", len(ident["ambiguous"]), "ops", ident["ops"])
    if not ident["applied"]:
        sys.exit("patch not applied; see artifacts/revision/apply.json")
    update("run_info.json", "world_r2", dict(revision=store.revision(WORLD_NAME), bridge_checks_2d=store.inspect(WORLD_NAME)["bridge_checks"]))
    render(store, "r2")
    playtest(store, "r2", new["route_m"])


# ---------- report ----------
def img64(path, width=None):
    p = A / path
    if not p.exists():
        return f"<p><i>{html.escape(path)} yok</i></p>"
    return f'<img src="data:image/png;base64,{base64.b64encode(p.read_bytes()).decode()}" style="max-width:{width or "100%"}">'


def table(rows, head):
    h = "".join(f"<th>{html.escape(str(x))}</th>" for x in head)
    b = "".join("<tr>" + "".join(f"<td>{html.escape(str(x))}</td>" for x in r) + "</tr>" for r in rows)
    return f"<table><tr>{h}</tr>{b}</table>"


def cmd_report():
    M, R = load("measure.json"), load("run_info.json")
    keys = [k for k in ("cv_a", "cv_b", "hybrid_a") if k in M and "river" in M[k]]
    g = lambda k, *path: _dig(M[k], path)
    geo = [[k, g(k, "river", "model"), g(k, "river", "centerline_mean_error_m"), g(k, "river", "centerline_max_error_m"), g(k, "river", "width_m"),
            g(k, "river", "width_error_m"), g(k, "forest", "shape"), g(k, "forest", "iou_vs_truth"), g(k, "lake", "shape"), g(k, "lake", "iou_vs_truth"),
            g(k, "houses", "house_1", "center_error_m"), g(k, "houses", "house_2", "center_error_m"), g(k, "bridge", "length_error_m"),
            g(k, "road", "centerline_mean_error_m"), g(k, "wall_s")] for k in keys]
    ident = M.get("identity_a_to_b", {})
    pt = []
    for lab in ("r1", "r2"):
        for s in R.get(f"playtest_{lab}", {}).get("results", []):
            pt.append([lab, s["controller"], s["controller_kind"], s["result"], s["checkpoints"], s["simulation_s"], " → ".join(s["floor_sequence"]),
                       json.dumps(s["bridge_crossings"], ensure_ascii=False)])
    hy = M.get("hybrid_a", {})
    css = ("body{font-family:Segoe UI,Arial,sans-serif;max-width:1200px;margin:24px auto;padding:0 16px;color:#222}"
           "table{border-collapse:collapse;margin:8px 0 18px}td,th{border:1px solid #bbb;padding:4px 7px;font-size:13px}th{background:#eef}"
           ".g{display:grid;grid-template-columns:1fr 1fr;gap:12px}.note{background:#fff6dd;border-left:4px solid #e0a800;padding:8px 12px}")
    body = f"""<h1>Çizim v3: kıvrımlı nehir, dış hatlar, kimlik eşleştirme (R-12, R-13, R-14)</h1>
<p class="note"><b>Girdiler kodla çizilmiş sentetik görüntülerdir</b> (insan çizimi ya da telefon fotoğrafı değildir). Gerçek geometri
<code>artifacts/truth.json</code> içinde bilinir. Her sayı kod ölçümünden (measure.json) ya da Unreal'dan (render PNG, playtest result.json) gelir.
Her ölçüm 1 kez çalıştırıldı; playtest reset seed 0, PPO deterministic.</p>
<h2>1. Girdiler (a ve b)</h2><div class="g"><div>{img64("drawing_v3_a.png")}<p>a: S nehri 6 m, köprü 14 m, iki benzer ev, L orman, böbrek göl</p></div>
<div>{img64("drawing_v3_b.png")}<p>b: köprü yakınında nehir 1 m kaydı ve 9 m'ye genişledi; house_2 1,5 m aşağı taşındı</p></div></div>
<h2>2. Çıkarım ölçümleri (gerçeğe karşı)</h2>
{table(geo, ["çalıştırma", "nehir modeli", "merkez hattı ort. hata m", "maks. hata m", "genişlik m", "genişlik hatası m", "orman şekli", "orman IoU",
             "göl şekli", "göl IoU", "house_1 merkez hatası m", "house_2 merkez hatası m", "köprü uzunluk hatası m", "yol ort. hata m", "süre s"])}
<p>IoU: Unreal'ın kurduğu ayak izi (outline_m çokgeni, yoksa bbox elipsi) görüntü çözünürlüğünde rasterleştirilip gerçek maskeyle karşılaştırıldı.</p>
<div class="g"><div>{img64("cv_a/overlay.png")}<p>CV a bindirme</p></div><div>{img64("cv_b/overlay.png")}<p>CV b bindirme</p></div></div>
<h2>3. Hibrit SAM 3.1 + Gemma 4 12B (çizim a)</h2>
<p>Süre {hy.get("wall_s")} s (SAM yükleme+görüntü {hy.get("sam_load_and_image_s")} s, Gemma doğrulama {hy.get("gemma_verify_s")} s), son maskeler:
{html.escape(json.dumps(hy.get("final_masks"), ensure_ascii=False))}. Ham SAM/Gemma dosyaları <code>artifacts/hybrid_a/</code> içinde, türetilmiş sahne
<code>scene_hybrid_a.checked.json</code>. Sonra <code>ollama stop gemma4:12b</code>; ollama ps: <code>{html.escape(str(hy.get("ollama_ps_after")))}</code>.
{("Hata: " + html.escape(str(hy.get("error")))) if hy.get("error") else ""}</p>
{_hybrid_sources()}
<div style="max-width:600px">{img64("overlay_hybrid_a.png")}</div>
<h2>4. Unreal dünyası r1 → revizyon → r2</h2>
<p>Revizyon a → b: eşleşmeler doğru {ident.get("matches_correct")}/{ident.get("matches_total")}, belirsiz {len(ident.get("ambiguous", []))},
ekleme {ident.get("adds")}, silme {ident.get("deletes")}, uygulandı: {ident.get("applied")} → r{ident.get("new_revision")}.</p>
{"<p class='note'>İlk r2 render denemesi boş gökyüzü verdi (<code>render_r2_attempt1_stale/</code>): yeni açılan -game süreci r2/base 1 sahnesini eski revizyon diye reddetti. Render kopyası artık aynı nesnelerle r1/base 0 olarak numaralanıyor (Studio <code>pipeline.render</code> de aynı şekilde düzeltildi); aşağıdaki r2 görüntüsü bu düzeltmeyle alındı.</p>" if "render_r2_attempt1_stale" in R else ""}
{table([[o["op"], o["id"], ", ".join(o["fields"])] for o in ident.get("ops", [])], ["işlem", "id", "alanlar"])}
<div class="g"><div>{img64("render_r1/baseline_unreal.png")}<p>Unreal r1 ({R.get("render_r1", {}).get("wall_s")} s)</p></div>
<div>{img64("render_r2/baseline_unreal.png")}<p>Unreal r2 ({R.get("render_r2", {}).get("wall_s")} s)</p></div></div>
<h2>5. Gerçek Unreal playtestleri (ppo = dondurulmuş RL politikası; reactive = elle yazılmış referans, RL değil)</h2>
{table(pt, ["rev", "denetleyici", "tür", "sonuç", "kontrol noktası", "sim s", "zemin sırası", "köprü geçişleri"])}
<p>2D bridge_checks r1: {html.escape(json.dumps(R.get("playtest_r1", {}).get("bridge_checks_2d"), ensure_ascii=False))}<br>
2D bridge_checks r2: {html.escape(json.dumps(R.get("playtest_r2", {}).get("bridge_checks_2d"), ensure_ascii=False))}<br>
Playtest süresi r1 {R.get("playtest_r1", {}).get("wall_s")} s, r2 {R.get("playtest_r2", {}).get("wall_s")} s (duvar saati, 1 çalıştırma).</p>
<div class="g"><div>{img64("playtest_r1/result.png")}<p>r1</p></div><div>{img64("playtest_r2/result.png")}<p>r2</p></div></div>
<h2>6. Sınırlar</h2><ul><li>Girdiler sentetik ve temiz renkli; gerçek el çizimi/fotoğraf üzerinde ölçülmedi.</li>
<li>Nehir: y'de monoton merkez hattı, tek sabit genişlik (yerel genişlik farkı raporlanır ama modellenmez); Unreal kıyıları dilimlerle basamaklı kurar.</li>
<li>Dış hatlar en fazla 64 nokta; bbox elipsine IoU ≥ 0,9 olan bölgeler outline almaz (şema 2 kalır).</li>
<li>Hibrit yol bu düz renkli girdide orman ve gölde zayıf kaldı: orman IoU {_dig(M, ("hybrid_a", "forest", "iou_vs_truth"))},
göl IoU {_dig(M, ("hybrid_a", "lake", "iou_vs_truth"))} (CV: {_dig(M, ("cv_a", "forest", "iou_vs_truth"))} / {_dig(M, ("cv_a", "lake", "iou_vs_truth"))}).
Bu maskeler Gemma kutusundan SAM kutu istemiyle geldi; orman maskesi yeşil alanın kendisini değil çevresini kapladı (bindirmeye bakın).</li>
<li>Unreal'da kıvrımlı nehrin su kutuları haritanın alt kenarından biraz taşıyor (yalnızca görsel, çarpışmasız).</li>
<li>Tek çalıştırma; genelleme iddiası yok. Başarısız bir ajan rotanın imkânsız olduğunu kanıtlamaz.</li></ul>"""
    (HERE / "RESULTS.html").write_text(f"<!doctype html><html lang='tr'><head><meta charset='utf-8'><title>Çizim v3 sonuçları</title><style>{css}</style></head>"
                                       f"<body>{body}</body></html>", encoding="utf-8")
    print("wrote RESULTS.html")


def _hybrid_sources():
    """Where each hybrid mask came from (SAM text prompt, CV candidate, or SAM box prompt from a Gemma 'missing' box)."""
    p = A / "hybrid_a/hybrid_log.json"
    if not p.exists():
        return ""
    log = json.loads(p.read_text(encoding="utf-8"))
    cands = [[c["source"], c["proposed"], c["score"]] for c in log["steps"][0]["candidates"]]
    refined = [[r["type"], r.get("gemma_bbox"), r.get("sam_score"), r.get("area_px"), r.get("rejected", "")] for r in log["steps"][1]["refined"]]
    return ("<p>SAM metin istemleri ve CV adayları:</p>" + table(cands, ["kaynak", "önerilen tür", "skor"]) +
            "<p>Gemma'nın 'eksik' dediği kutulardan SAM kutu istemiyle alınan maskeler:</p>" +
            table(refined, ["tür", "Gemma kutusu (0..1000)", "SAM skoru", "alan px", "reddedildi"]))


def _dig(d, path):
    for k in path:
        if not isinstance(d, dict) or k not in d:
            return "—"
        d = d[k]
    return d


if __name__ == "__main__":
    cmds = dict(cv=cmd_cv, hybrid=cmd_hybrid, world=cmd_world, revision=cmd_revision, report=cmd_report)
    arg = sys.argv[1] if len(sys.argv) > 1 else "all"
    if arg == "render":   # re-render the current world revision: run.py render <label>
        render(WorldStore(), sys.argv[2]); sys.exit(0)
    for name in (list(cmds) if arg == "all" else [arg]):
        cmds[name]()
