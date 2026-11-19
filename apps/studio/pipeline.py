"""Sketch World Studio backend: one session = one drawing -> world -> tests -> revisions.

Pure Python (no Reflex) so it can be tested and reused. Every step calls the same code the experiments,
MCP tools and tests use; nothing here invents results.
"""
import base64
import json
import math
import os
import re
import shutil
import subprocess
import sys
import time
import uuid
from pathlib import Path

import cv2
import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
for p in ("apps/sketch_to_world", "apps/world_mcp", "apps/route_lab", "scripts"):
    sys.path.insert(0, str(ROOT / p))
from extract import build_scene, entities_from_masks, extract, merge_semantics, scene_schema, DrawingError  # noqa: E402
from revision import diff  # noqa: E402
from legend import add_reason  # noqa: E402
from world_store import WorldStore, ToolError, river_bank_polygon  # noqa: E402
from playtest import Playtests  # noqa: E402
from kiro_checks import validate_scene  # noqa: E402

SCENES = ROOT / "unreal/SketchWorld/Content/Scenes"
SESSIONS = ROOT / "runtime/studio_sessions"   # outside the app dir: Reflex dev reload watches apps/studio
SAM_PY = Path(r"D:\sketchworld_models\sam3-env\Scripts\python.exe")
UE = Path(r"D:\epic\UE_5.8\Engine\Binaries\Win64\UnrealEditor.exe")
PROJECT = ROOT / "unreal/SketchWorld/SketchWorld.uproject"
OLLAMA = "http://127.0.0.1:11434"
GEMMA = "gemma4:12b"
EXAMPLES = {
    "Kroki 1 (image generation)": ROOT / "experiments/combined_scene_route/artifacts/rectified.png",
    "Kroki 2 (eğik köprü, 2 ev)": ROOT / "experiments/report_drawing_2/artifacts/drawing.png",
    "Kroki 2-B (nehir genişletildi)": ROOT / "experiments/report_drawing_2/artifacts/drawing_b.png",
    "Kroki 3 (lejant: kaya, göl, kule, çit, tepe)": ROOT / "experiments/drawing_3/artifacts/drawing.png",
}
STORE = WorldStore()
JOBS = Playtests()
STUDIO_CONTROLLER = "both_jump"  # R-17 measured rule, see experiments/rl_product_jump/README.md
STUDIO_RUNS, STUDIO_SEED = 10, 0  # R-17 report v2: 10 seeded start-jitter runs per controller


class Session:
    def __init__(self, sid=None):
        self.id = sid or uuid.uuid4().hex[:10]
        self.dir = SESSIONS / self.id
        self.dir.mkdir(parents=True, exist_ok=True)

    def path(self, name):
        return self.dir / name

    def log(self, kind, text, **data):
        with open(self.path("log.jsonl"), "a", encoding="utf-8") as f:
            f.write(json.dumps(dict(t=round(time.time(), 2), kind=kind, text=text, data=data), ensure_ascii=False) + "\n")

    def read_log(self):
        p = self.path("log.jsonl")
        return [json.loads(x) for x in p.read_text(encoding="utf-8").splitlines()] if p.exists() else []


# ---------- 1. drawing ----------
def load_drawing(sess, src_path, name="drawing"):
    """Copy, find the map frame on photos, rectify to 1000 x 750. Returns (path, note)."""
    img = cv2.imread(str(src_path))
    if img is None:
        raise DrawingError("Görsel okunamadı")
    note = "harita çerçevesi doğrudan kullanıldı"
    h, w = img.shape[:2]
    if not (abs(w / h - 4 / 3) < .02 and 900 <= w <= 1100):
        try:
            from photo_path import detect_frame
            quad = detect_frame(cv2.cvtColor(img, cv2.COLOR_BGR2RGB))
            if quad is not None:
                M = cv2.getPerspectiveTransform(np.float32(quad), np.float32([[0, 0], [999, 0], [999, 749], [0, 749]]))
                img = cv2.warpPerspective(img, M, (1000, 750)); note = "kâğıt çerçevesi bulundu ve düzeltildi"
            else:
                img = cv2.resize(img, (1000, 750)); note = "çerçeve bulunamadı; görselin tamamı kullanıldı"
        except Exception:
            img = cv2.resize(img, (1000, 750)); note = "çerçeve bulunamadı; görselin tamamı kullanıldı"
    inner = inner_frame(img)
    if inner is not None:
        M = cv2.getPerspectiveTransform(np.float32(inner), np.float32([[0, 0], [999, 0], [999, 749], [0, 749]]))
        img = cv2.warpPerspective(img, M, (1000, 750)); note += "; iç harita çerçevesi bulundu"
    out = sess.path(f"{name}.png"); cv2.imwrite(str(out), img)
    sess.log("drawing", f"Çizim yüklendi ({note})", file=out.name)
    return out, note


def inner_frame(img):
    """A drawn map border inside the paper: largest dark 4-corner contour covering 60-99.9% of the image (else None)."""
    g = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY); dark = cv2.morphologyEx((g < 90).astype(np.uint8) * 255, cv2.MORPH_CLOSE, np.ones((5, 5), np.uint8))
    cnts, _ = cv2.findContours(dark, cv2.RETR_LIST, cv2.CHAIN_APPROX_SIMPLE); A = img.shape[0] * img.shape[1]; best = None
    for c in cnts:
        ap = cv2.approxPolyDP(c, .02 * cv2.arcLength(c, True), True); a = cv2.contourArea(ap)
        if len(ap) == 4 and .6 * A < a < .999 * A and (best is None or a > best[0]):
            best = (a, ap.reshape(4, 2))
    if best is None:
        return None
    q = best[1].astype(np.float32); s = q.sum(1); d = np.diff(q, axis=1).ravel()
    return [q[s.argmin()], q[d.argmin()], q[s.argmax()], q[d.argmax()]]  # tl, tr, br, bl


# ---------- 2. interpretation ----------
def gemma_read(sess, img_path):
    """Gemma reads the scale note and names objects. Returns parsed dict or None if Ollama is not running."""
    import requests
    prompt = ("Overhead outdoor sketch. Return JSON only: {\"dimension_text\": \"exact written world size note or empty\", "
              "\"objects\": [{\"type\": \"river|bridge|house|forest|road\", \"description\": \"short\", \"material_key\": "
              "\"grass|water|wood|brick|mud|stone\"}]}")
    body = dict(model=GEMMA, think=False, stream=True, format="json", keep_alive="2m",
                options=dict(temperature=0, seed=42, num_ctx=8192, num_predict=1500),
                messages=[dict(role="user", content=prompt, images=[base64.b64encode(Path(img_path).read_bytes()).decode()])])
    t = time.perf_counter(); content = ""
    try:
        with requests.post(f"{OLLAMA}/api/chat", json=body, stream=True, timeout=(3, 300)) as r:
            r.raise_for_status()
            for line in r.iter_lines():
                if line:
                    content += json.loads(line).get("message", {}).get("content", "")
    except Exception as e:
        sess.log("gemma", f"Gemma çalıştırılamadı: {type(e).__name__}")
        return None
    parsed = json.loads(content); wall = round(time.perf_counter() - t, 1)
    sess.path("gemma.json").write_text(json.dumps(dict(prompt=prompt, raw=content, wall_s=wall), ensure_ascii=False, indent=2), encoding="utf-8")
    sess.log("gemma", f"Gemma {wall} s: ölçü notu '{parsed.get('dimension_text', '')}', {len(parsed.get('objects', []))} nesne", wall_s=wall)
    return parsed


def parse_scale(text):
    m = re.search(r"(\d+(?:[.,]\d+)?)\s*m?\s*[x×]\s*(\d+(?:[.,]\d+)?)", text or "")
    return [float(m.group(1).replace(",", ".")), float(m.group(2).replace(",", "."))] if m else None


def interpret(sess, img_path, world_m, mode, model_objects=()):
    """mode: 'cv' (fast) or 'hybrid' (SAM 3.1 + Gemma verify, ~40 s). Writes scene.json + overlay.png."""
    img = cv2.imread(str(img_path)); t = time.perf_counter()
    if mode == "hybrid":
        out = sess.path("hybrid"); shutil.rmtree(out, ignore_errors=True)
        p = subprocess.run([str(SAM_PY), "-u", str(ROOT / "apps/sketch_to_world/hybrid.py"), str(img_path), str(out)],
                           capture_output=True, text=True, timeout=600)
        if p.returncode:
            raise DrawingError("Hibrit çıkarım başarısız: " + p.stderr[-400:])
        masks = {}
        for f in sorted(out.glob("final_*.png")):
            masks.setdefault(f.stem.split("_")[1], []).append((cv2.imread(str(f), 0) > 127).astype(np.uint8) * 255)
        ents = entities_from_masks(masks, world_m, img.shape)
        _, route, _ = extract(img, world_m)
        merge_semantics(ents, list(model_objects))
        scene = dict(schema_version=scene_schema(ents), scene_revision=1, base_revision=0, units="meters", world_size_m=list(world_m),
                     scale_source="studio", original_prompt="", description="Studio: hybrid SAM 3.1 + Gemma", entities=ents, route_m=route)
        err = validate_scene(scene)
        if err:
            raise DrawingError(err)
    else:
        scene, _ = build_scene(img, world_m, "studio", list(model_objects))
    wall = round(time.perf_counter() - t, 1)
    sess.path("scene.json").write_text(json.dumps(scene, indent=2, ensure_ascii=False), encoding="utf-8")
    overlay(img, scene, sess.path("overlay.png"))
    sess.log("interpret", f"{'Hibrit' if mode == 'hybrid' else 'CV'} çıkarım {wall} s: {len(scene['entities']) - 1} nesne, rota {len(scene['route_m'])} nokta",
             wall_s=wall, mode=mode)
    return scene


COLORS = dict(river=(200, 90, 20), bridge=(20, 20, 210), house=(150, 30, 160), forest=(30, 120, 30), road=(20, 80, 150),
              rock=(70, 70, 70), lake=(230, 140, 30), tower=(120, 40, 120), fence=(0, 170, 230), hill=(40, 90, 140))


def overlay(img, scene, out):
    ov = img.copy(); W, H = scene["world_size_m"]
    px = lambda p: (int(p[0] / W * img.shape[1]), int(p[1] / H * img.shape[0]))
    for e in scene["entities"]:
        if e["type"] == "terrain":
            continue
        col = COLORS.get(e["type"], (0, 0, 0))
        if e["type"] in ("road", "fence"):
            cv2.polylines(ov, [np.array([px(p) for p in e["path_m"]])], False, col, 5, cv2.LINE_AA)
        elif e["type"] == "river" and river_bank_polygon(e):  # curved river: channel band of width_m (R-12)
            cv2.polylines(ov, [np.array([px(p) for p in river_bank_polygon(e)])], True, col, 3, cv2.LINE_AA)
        elif e.get("outline_m"):  # schema 3 forest/lake polygon (R-13)
            cv2.polylines(ov, [np.array([px(p) for p in e["outline_m"]])], True, col, 3, cv2.LINE_AA)
        else:
            c = px(e["center_m"]); s = (e["size_m"][0] / W * img.shape[1], e["size_m"][1] / H * img.shape[0])
            cv2.polylines(ov, [cv2.boxPoints(((c[0], c[1]), s, e.get("yaw_deg", 0))).astype(int)], True, col, 3, cv2.LINE_AA)
        for t in e.get("tree_points_m", []):
            cv2.drawMarker(ov, px(t), (20, 90, 20), cv2.MARKER_CROSS, 18, 3)
        lab = px(e["center_m"]); cv2.putText(ov, e["id"], (lab[0] - 40, lab[1] - 8), cv2.FONT_HERSHEY_SIMPLEX, .6, (255, 255, 255), 4, cv2.LINE_AA)
        cv2.putText(ov, e["id"], (lab[0] - 40, lab[1] - 8), cv2.FONT_HERSHEY_SIMPLEX, .6, col, 2, cv2.LINE_AA)
    if scene.get("route_m"):
        cv2.polylines(ov, [np.array([px(p) for p in scene["route_m"]])], False, (230, 0, 230), 3, cv2.LINE_AA)
    cv2.imwrite(str(out), ov)


def edit_entity(sess, entity_id, field, value):
    """User correction before generation (material or delete). Re-validates."""
    scene = json.loads(sess.path("scene.json").read_text(encoding="utf-8"))
    if field == "delete":
        scene["entities"] = [e for e in scene["entities"] if e["id"] != entity_id]
    else:
        for e in scene["entities"]:
            if e["id"] == entity_id:
                e[field] = value; e.setdefault("provenance", {})[field] = "user correction"
    err = validate_scene(scene)
    if err:
        raise DrawingError(err)
    sess.path("scene.json").write_text(json.dumps(scene, indent=2, ensure_ascii=False), encoding="utf-8")
    overlay(cv2.imread(str(sess.path("drawing.png"))), scene, sess.path("overlay.png"))
    sess.log("edit", f"Kullanıcı düzeltmesi: {entity_id} {field} → {value}")
    return scene


# ---------- 3. world ----------
def world_name(sess):
    return f"studio_{sess.id}"


def create_world(sess):
    scene = json.loads(sess.path("scene.json").read_text(encoding="utf-8"))
    fixture = f"studio_{sess.id}"
    (SCENES / f"{fixture}.json").write_text(json.dumps(scene, indent=2, ensure_ascii=False), encoding="utf-8")
    name = world_name(sess)
    if name in STORE.list():
        shutil.rmtree(Path(STORE.folder) / name)
    info = STORE.create(name, fixture)
    sess.log("world", f"Dünya oluşturuldu: {name} r{info['revision']}, {len(info['entities'])} nesne")
    return info


def render(sess, label):
    """Real Unreal render of the current effective world (perspective). Opens an Unreal window for ~30 s."""
    scene = STORE.effective(world_name(sess))
    fix = f"studio_{sess.id}_render"
    # A fresh -game process starts at revision 0 and rejects r2+/base>0 as stale; render the same entities as r1/base 0.
    (SCENES / f"{fix}.json").write_text(json.dumps({**scene, "scene_revision": 1, "base_revision": 0}, ensure_ascii=False), encoding="utf-8")
    out = sess.path(f"render_{label}"); shutil.rmtree(out, ignore_errors=True); out.mkdir()
    t = time.perf_counter()
    subprocess.run([str(UE), str(PROJECT), "/Game/SketchWorld/Maps/Demo", "-game", "-windowed", "-ResX=1280", "-ResY=960", "-WinX=60", "-WinY=60",
                    "-ForceRes", "-unattended", "-nosound", f"-SketchBaseline={fix}.json", f"-SketchRevision={fix}.json",
                    "-SketchCaptureView=perspective", f"-SketchCaptureDir={out}", f"-abslog={out / 'capture.log'}"], timeout=180)
    png = out / "baseline_unreal.png"
    for _ in range(40):
        if png.exists():
            break
        time.sleep(1)
    if not png.exists():
        raise RuntimeError("Unreal görüntüsü alınamadı; capture.log'a bak")
    dst = sess.path(f"render_{label}.png"); shutil.copy(png, dst)
    sess.log("render", f"Unreal görüntüsü ({round(time.perf_counter() - t, 1)} s)", file=dst.name)
    return dst


def play_command(fixture):
    """Command line (list, no shell) for a windowed -game session of a scene fixture. Only a bare fixture name is accepted."""
    if not isinstance(fixture, str) or not re.fullmatch(r"[A-Za-z0-9_\-]{1,80}", fixture):
        raise ValueError("fixture must be a bare scene name (letters, digits, _ or -)")
    return [str(UE), str(PROJECT), "/Game/SketchWorld/Maps/Demo", "-game", "-windowed", "-ResX=1600", "-ResY=900",
            f"-SketchBaseline={fixture}.json", f"-SketchRevision={fixture}.json"]


def play_world(sess):
    """'Play it yourself' (R-16): open the effective world in a non-blocking Unreal game window. Returns the pid."""
    scene = STORE.effective(world_name(sess))
    fixture = f"studio_{sess.id}_play"
    # A fresh -game process starts at revision 0; present the effective world as r1/base 0 (same as render()).
    (SCENES / f"{fixture}.json").write_text(json.dumps({**scene, "scene_revision": 1, "base_revision": 0}, ensure_ascii=False), encoding="utf-8")
    proc = subprocess.Popen(play_command(fixture))
    sess.log("play", "Oyun penceresi açıldı", pid=proc.pid, fixture=fixture)
    return proc.pid


# ---------- 4. playtest ----------
def _route(sess):
    route = json.loads(sess.path("scene.json").read_text(encoding="utf-8")).get("route_m") or []
    if len(route) < 2:
        raise ToolError("Çizimde kırmızı rota bulunamadı")
    return route


def start_playtest(sess, level_job=None):
    """level_job (a finished train_on_level job for this revision) runs 'both_level': frozen ppo_jump vs the level copy."""
    scene = STORE.effective(world_name(sess)); route = _route(sess)
    # R-17: both_jump (learned BC+PPO jump policy + hand-written jump reference); the rule and its numbers are in
    # experiments/rl_product_jump/README.md. MCP run_playtest keeps 'both' as its default.
    job = JOBS.start(world_name(sess), scene["scene_revision"], scene, route, "both_level" if level_job else STUDIO_CONTROLLER,
                     runs=STUDIO_RUNS, seed=STUDIO_SEED, level_job=level_job)
    sess.log("playtest", f"Gerçek Unreal testi başladı (r{scene['scene_revision']}, {STUDIO_RUNS} koşu, seed {STUDIO_SEED})", job=job)
    return job


def train_on_level(sess, steps=65536):
    """R-17 'train on this level': fine-tune a copy of the jump policy on this world (~155 s). Poll playtest_status(job);
    then start_playtest(sess, level_job=job). Trained and tested on the same world, not generalization."""
    scene = STORE.effective(world_name(sess))
    job = JOBS.start_training(world_name(sess), scene["scene_revision"], scene, _route(sess), steps=steps)
    sess.log("train_level", f"Bu seviyede eğitim başladı (r{scene['scene_revision']}, {steps} adım)", job=job)
    return job


def playtest_status(job):
    return JOBS.status(job)


def playtest_cards(result):
    """R-17 report v2: one result card per controller from result.json 'summary' (k/N, median time, fall points)."""
    cards = []
    for s in result.get("summary", []):
        learned = s["controller"].startswith("ppo")
        name = ("PPO (öğrenilmiş)" if learned else "Referans (elle yazılmış, RL değil)") + (" + zıplama" if "_jump" in s["controller"] else "")
        if s["controller"].endswith("_level"):
            name += ", bu dünyada eğitildi (aynı dünyada eğitildi ve test edildi, genelleme değil)"
        t = s["success_sim_s"]
        falls = "; ".join(f"({f['last_support_m'][0]:.1f}, {f['last_support_m'][1]:.1f})" + (f" → {f['fell_into']}" if f.get("fell_into") else "")
                          for f in s["fall_points"] if f.get("last_support_m")) or "–"
        cards.append(dict(controller=name, result="success" if s["successes"] == s["runs"] else "fall" if s["falls"] else "timeout",
                          kn=f"{s['successes']}/{s['runs']} koşu, seed {result['metadata'].get('seed', 0)}",
                          sim=f"medyan {t['median']:.1f} s ({t['min']:.1f}–{t['max']:.1f})" if t else "–",
                          falls=falls, crossed=f"{s['bridge_crossed_runs']}/{s['runs']}", jumps=str(s["jumps"])))
    return cards


def record_video(sess):
    """Rendered Unreal run of the frozen PPO tester with a chase camera -> MP4 (experiments/rl_video/record.py).
    Same policy and physics step as the playtest; opens an Unreal window for ~40 s."""
    world = world_name(sess); rev = STORE.revision(world)
    out = sess.path(f"video_r{rev}"); shutil.rmtree(out, ignore_errors=True)
    t = time.perf_counter()
    p = subprocess.run([sys.executable, "-u", str(ROOT / "experiments/rl_video/record.py"), world, f"studio_{sess.id}", "ppo", str(rev)],
                       capture_output=True, text=True, timeout=900, env={**os.environ, "RL_VIDEO_OUT": str(out)})
    rec = out / "record.json"
    info = json.loads(rec.read_text(encoding="utf-8")) if rec.exists() else {}
    mp4 = out / f"studio_{sess.id}.mp4"
    if p.returncode or not mp4.exists():
        raise RuntimeError("Video kaydı başarısız: " + (p.stdout + p.stderr)[-400:])
    sess.log("video", f"RL videosu r{rev}: {info.get('result')} ({info.get('simulation_s')} s oyun, {info.get('frames')} kare, "
             f"{round(time.perf_counter() - t, 1)} s)", file=str(mp4))
    return mp4, info


# ---------- 5. revision ----------
def plan_revision(sess, img_path, world_m, mode):
    sub = Session(f"{sess.id}_rev"); p, _ = load_drawing(sub, img_path)
    new = interpret(sub, p, world_m, mode)
    old = STORE.effective(world_name(sess))
    ops, matches = diff(old, new)
    prev = STORE.patch(world_name(sess), old["scene_revision"], ops, "preview") if ops else dict(updated=[], created=[], deleted=[])
    finite = lambda m: {**m, "margin": None if math.isinf(m["margin"]) else m["margin"]}  # strict JSON: no Infinity
    matches = [finite(m) for m in matches]
    ambiguous = [m for m in matches if m["ambiguous"]]  # R-14: the user confirms these identities
    if ambiguous:  # R-19a: the derived interpretation marks them too
        by_id = {e["id"]: e for e in new["entities"]}
        for m in ambiguous:
            add_reason(by_id[m["new_extraction_id"]], "ambiguous identity match with the previous revision (R-14)")
        sub.path("scene.json").write_text(json.dumps(new, indent=2, ensure_ascii=False), encoding="utf-8")
    sess.path("revision_plan.json").write_text(json.dumps(dict(ops=ops, matches=matches, ambiguous=ambiguous, expected=old["scene_revision"]), indent=2),
                                               encoding="utf-8")
    shutil.copy(sub.path("overlay.png"), sess.path("revision_overlay.png"))
    amb = f"; belirsiz eşleşme: {', '.join(m['new_extraction_id'] + '→' + m['old_id'] for m in ambiguous)}" if ambiguous else ""
    sess.log("revision", f"İkinci çizim karşılaştırıldı: {len(ops)} değişiklik{amb}", ops=ops, ambiguous=ambiguous)
    return ops, prev


def apply_revision(sess, on_conflict="fail"):
    plan = json.loads(sess.path("revision_plan.json").read_text(encoding="utf-8"))
    r = STORE.patch(world_name(sess), plan["expected"], plan["ops"], "apply", on_conflict)
    sess.log("revision", f"Yama {'uygulandı' if r['applied'] else 'uygulanmadı'} → r{r.get('new_revision')}", result={k: r.get(k) for k in ("applied", "reason", "conflicts")})
    return r


def suggest_bridge_fix(sess):
    w = STORE.inspect(world_name(sess))
    for c in w["bridge_checks"]:
        b = next(e for e in w["entities"] if e["id"] == c["bridge"])
        return [dict(op="update", id=b["id"], set=dict(size_m=[round(c["min_length_to_reach_both_banks_m"] + 5, 2), *b["size_m"][1:]]))], c
    return [], None


def apply_ops(sess, ops):
    rev = STORE.revision(world_name(sess)); r = STORE.patch(world_name(sess), rev, ops, "apply")
    sess.log("patch", f"Düzeltme {'uygulandı' if r['applied'] else 'uygulanmadı'} → r{r.get('new_revision')}", ops=ops)
    return r


def manual_edit(sess, entity_id, value):
    r = STORE.record_manual_edit(world_name(sess), entity_id, "material_type", value)
    sess.log("manual", f"Elle düzenleme: {entity_id} malzeme = {value} (yamalarda korunur)")
    return r
