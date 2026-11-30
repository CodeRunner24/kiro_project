"""Sketch World Studio backend: one session = one drawing -> world -> tests -> revisions.

Pure Python (no Reflex) so it can be tested and reused. Every step calls the same code the experiments,
MCP tools and tests use; nothing here invents results.
"""
import base64
from concurrent.futures import ThreadPoolExecutor
import copy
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
from extract import build_scene, entities_from_masks, merge_semantics, route_from_mask, route_mask, scene_schema, DrawingError  # noqa: E402
from route_contract import RouteError  # noqa: E402
from revision import diff  # noqa: E402
from legend import add_reason  # noqa: E402
from world_store import (WorldStore, ToolError, bridge_checks, river_bank_polygon, route_crossing_checks,
                         scene_sha256, write_json)  # noqa: E402
from crossing_repairs import crossing_repairs  # noqa: E402
from playtest import Playtests, start_problem, validate_route  # noqa: E402
from playtest_summary import water_at  # noqa: E402
from gameplay_ink import scan_gameplay_ink  # noqa: E402
from playtest_bundle import export_playtest  # noqa: E402
from route_obstacles import rock_repairs  # noqa: E402
from kiro_checks import validate_scene, VARIANTS, OUTLINE_TYPES, YAW_TYPES  # noqa: E402

SCENES = ROOT / "unreal/SketchWorld/Content/Scenes"
SESSIONS = ROOT / "runtime/studio_sessions"   # outside the app dir: Reflex dev reload watches apps/studio
SAM_PY = Path(r"D:\sketchworld_models\sam3-env\Scripts\python.exe")
UE = Path(os.environ.get("SKETCHWORLD_ENGINE_ROOT") or r"D:\epic\UE_5.8") / "Engine/Binaries/Win64/UnrealEditor.exe"
PROJECT = ROOT / "unreal/SketchWorld/SketchWorld.uproject"
OLLAMA = "http://127.0.0.1:11434"
GEMMA = "gemma4:12b"
EXAMPLES = {
    "Kroki 1 (image generation)": ROOT / "experiments/combined_scene_route/artifacts/rectified.png",
    "Kroki 2 (eğik köprü, 2 ev)": ROOT / "experiments/report_drawing_2/artifacts/drawing.png",
    "Kroki 2-B (nehir genişletildi)": ROOT / "experiments/report_drawing_2/artifacts/drawing_b.png",
    "Kroki 3 (lejant: kaya, göl, kule, çit, tepe)": ROOT / "experiments/drawing_3/artifacts/drawing.png",
    "Kroki v3-A (kıvrımlı nehir, kodla çizildi)": ROOT / "experiments/drawing_v3/artifacts/drawing_v3_a.png",
}
REV_EXAMPLES = {"Kroki 2-B (nehir genişletildi)": EXAMPLES["Kroki 2-B (nehir genişletildi)"],
                "Kroki v3-B (kodla çizildi)": ROOT / "experiments/drawing_v3/artifacts/drawing_v3_b.png"}
# English button labels (the Turkish keys stay the identifiers; none of these is a real hand drawing or phone photo).
EXAMPLE_EN = {"Kroki 1 (image generation)": "Drawing 1 (image-generated)",
              "Kroki 2 (eğik köprü, 2 ev)": "Drawing 2 (tilted bridge, 2 houses; code-drawn)",
              "Kroki 2-B (nehir genişletildi)": "Drawing 2-B (wider river; code-drawn)",
              "Kroki 3 (lejant: kaya, göl, kule, çit, tepe)": "Drawing 3 (legend: rock, lake, tower, fence, hill; code-drawn)",
              "Kroki v3-A (kıvrımlı nehir, kodla çizildi)": "Drawing v3-A (curved river, code-drawn)",
              "Kroki v3-B (kodla çizildi)": "Drawing v3-B (code-drawn)"}
VARIANT_THUMBS = HERE / "assets/variants"   # make_thumbnails.py: Unreal captures of the variants_v1 fixture
GAMEPLAY_SYMBOLS = {"checkpoint": (0.55, 0.55, 0.9), "collectible": (0.48, 0.48, 0.48)}
ASSET_KITS = {
    "market": dict(en="Village market", tr="Köy pazarı", preview="road_dirt.png",
                   symbols_en="Striped stall · stone-ring well · ochre road",
                   symbols_tr="Çizgili tezgâh · taş halka kuyu · toprak yol",
                   collision_en="Stalls and wells block movement. Road style is visual.",
                   collision_tr="Tezgâh ve kuyu hareketi engeller. Yol stili görseldir.",
                   variants={"terrain": "dry_grass", "house": "timber_gable", "stall": "green_awning", "road": "dirt"}),
    "camp": dict(en="Pine camp", tr="Çam kampı", preview="forest_pine.png",
                 symbols_en="Triangular tent · flames · evergreen",
                 symbols_tr="Üçgen çadır · alev · çam",
                 collision_en="Tents and tree trunks block movement. Campfires are visual.",
                 collision_tr="Çadır ve ağaç gövdesi hareketi engeller. Kamp ateşi görseldir.",
                 variants={"forest": "pine", "tent": "open", "road": "dirt"}),
    "river": dict(en="Riverside", tr="Nehir kıyısı", preview="bridge_wood.png",
                  symbols_en="Blue water · cross-bank deck · grey rock",
                  symbols_tr="Mavi su · iki kıyı arası tabliye · gri kaya",
                  collision_en="The deck supports the character. Rocks block movement.",
                  collision_tr="Tabliye karakteri taşır. Kayalar hareketi engeller.",
                  variants={"bridge": "wood", "rock": "round", "road": "cobble"}),
}
# Types a flagged point/region entity may be changed to before the world is built (R-19c). Linear types and the
# terrain keep their type: their geometry fields do not translate.
CHANGEABLE_TYPES = ["forest", "meadow", "field", "sand", "lake", "house", "tower", "rock", "hill", "bridge",
                    "windmill", "watermill", "well", "tent", "stall", "campfire", "lamp"]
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


def _save_route(sess, mask, world_m):
    start = time.perf_counter()
    error = None
    try:
        points = route_from_mask(mask, world_m)
    except RouteError as exc:
        points, error = [], str(exc)
    status = "extracted" if points else "invalid" if error else "missing"
    record = dict(status=status, route_m=points, world_size_m=list(world_m),
                  image_size_px=[mask.shape[1], mask.shape[0]], error=error,
                  wall_s=round(time.perf_counter() - start, 4))
    sess.path("route.json").write_text(json.dumps(record, indent=2, ensure_ascii=False), encoding="utf-8")
    sess.log("route", f"Kırmızı rota: {status}, {len(points)} nokta", **record)
    return points


def _run_hybrid(img_path, output, mask_path):
    (output / "progress.txt").unlink(missing_ok=True)
    command = [str(SAM_PY), "-u", str(ROOT / "apps/sketch_to_world/hybrid.py"), str(img_path), str(output)]
    if mask_path is not None:
        command.extend(["--route-mask", str(mask_path)])
    p = subprocess.run(command, capture_output=True, encoding="utf-8", errors="replace", timeout=600,
                       env={**os.environ, "PYTHONUTF8": "1"})
    output.mkdir(parents=True, exist_ok=True)
    (output / "terminal.log").write_text(p.stdout + p.stderr, encoding="utf-8")
    if p.returncode:
        raise DrawingError("Hibrit çıkarım başarısız: " + p.stderr[-400:])


def hybrid_stage(sess):
    path = sess.path("hybrid/progress.txt")
    return path.read_text(encoding="utf-8") if path.exists() else ""


def scene_from_hybrid_masks(out, mask, world_m, route, warnings, model_objects=(), *, drawing=None):
    """Turn the saved model masks into a scene on the same rectified pixel grid as the route."""
    masks = {}
    sources = {}
    source_file = out / "final_sources.json"
    mask_metadata = json.loads(source_file.read_text(encoding="utf-8")) if source_file.is_file() else {}
    log_file = out / "hybrid_log.json"
    legend_bbox = json.loads(log_file.read_text(encoding="utf-8")).get("legend_bbox_px") if log_file.is_file() else None
    red = mask > 127
    for f in sorted(out.glob("final_*.png")):
        typ = f.stem.split("_")[1]
        pixels = cv2.imread(str(f), cv2.IMREAD_GRAYSCALE)
        if pixels is None or pixels.shape != mask.shape:
            raise DrawingError(f"Model mask does not match the rectified image: {f.name}")
        candidate = pixels > 127
        if not candidate.any():
            continue
        if typ in ("river", "road", "fence") and np.count_nonzero(candidate & red) > .5 * np.count_nonzero(candidate):
            warnings.append(f"Ignored {f.name}: most of the mask is the red gameplay route")
            continue
        masks.setdefault(typ, []).append(candidate.astype(np.uint8) * 255)
        sources.setdefault(typ, []).append(mask_metadata.get(f.name))
    notes = {}
    ents = entities_from_masks(masks, world_m, mask.shape, sources=sources, warnings=warnings, rectified_bgr=drawing,
                               scene_notes=notes, legend_bbox=legend_bbox)
    if any(.0004 <= np.count_nonzero(moon) / mask.size <= .06 for moon in masks.get("moon", [])):
        notes.update(time_of_day="night", theme_provenance={"time_of_day": "hybrid: verified moon mask"})
    types = {e["type"] for e in ents}
    market = bool(types & {"stall", "field", "well", "windmill"}) and "river" not in types
    camp = bool(types & {"tent", "campfire"})
    typical = {
        "house": ("timber_gable", "stone_gable"),
        "stall": ("red_awning", "green_awning", "open_counter"),
        "tent": ("open", "compact", "closed"),
        "rock": ("round", "slab"),
    }
    for e in ents:
        if e["type"] == "road" and market:
            e["variant"] = "cobble"
        elif e["type"] == "forest" and camp:
            e["variant"] = "pine"
        elif e["type"] in typical:
            looks = typical[e["type"]]
            number = int(e["id"].rsplit("_", 1)[1]) - 1
            e.setdefault("variant", looks[number % len(looks)])
        if "variant" in e:
            e["provenance"].setdefault("variant", "Studio catalog default")
    merge_semantics(ents, list(model_objects))
    scene = dict(schema_version=scene_schema(ents), scene_revision=1, base_revision=0, units="meters",
                 world_size_m=list(world_m), scale_source="studio", original_prompt="",
                 description="Studio: hybrid SAM 3.1 + Gemma", entities=ents, route_m=route, **notes)
    err = validate_scene(scene)
    if err:
        raise DrawingError(err)
    return scene


def save_crossing_checks(sess, scene, route_m=None):
    route = scene.get("route_m", []) if route_m is None else route_m
    checks = route_crossing_checks(scene["entities"], route)
    record = dict(scene_revision=scene["scene_revision"], route_points=len(route), crossings=checks)
    sess.path("crossing_checks.json").write_text(json.dumps(record, indent=2), encoding="utf-8")
    return checks


def _save_world_crossing_checks(sess, world):
    return save_crossing_checks(sess, STORE.effective(world))


def interpret(sess, img_path, world_m, mode, model_objects=()):
    """Save the route separately even when scene extraction fails."""
    img = cv2.imread(str(img_path))
    if img is None:
        raise DrawingError("Görsel okunamadı")
    t = time.perf_counter()
    mask = route_mask(cv2.cvtColor(img, cv2.COLOR_BGR2HSV))
    mask_path = sess.path("route_mask.png")
    if not cv2.imwrite(str(mask_path), mask):
        raise DrawingError("Kırmızı rota maskesi kaydedilemedi")
    sess.path("crossing_checks.json").unlink(missing_ok=True)
    warnings = []
    error = None
    try:
        if mode == "hybrid":
            out = sess.path("hybrid")
            with ThreadPoolExecutor(max_workers=1) as executor:
                model = executor.submit(_run_hybrid, img_path, out, mask_path if mask.any() else None)
                route = _save_route(sess, mask, world_m)
                model.result()
            scene = scene_from_hybrid_masks(out, mask, world_m, route, warnings, model_objects, drawing=img)
        else:
            route = _save_route(sess, mask, world_m)
            scene, _ = build_scene(img, world_m, "studio", list(model_objects), route_m=route, warnings=warnings)
    except (ValueError, OSError, subprocess.TimeoutExpired) as exc:
        error = str(exc)
        raise
    finally:
        sess.path("scene_diagnostics.json").write_text(
            json.dumps(dict(mode=mode, warnings=warnings, error=error), indent=2, ensure_ascii=False), encoding="utf-8")
        for warning in warnings:
            sess.log("scene_warning", warning)
    wall = round(time.perf_counter() - t, 1)
    sess.path("scene.json").write_text(json.dumps(scene, indent=2, ensure_ascii=False), encoding="utf-8")
    overlay(img, scene, sess.path("overlay.png"))
    save_crossing_checks(sess, scene)
    sess.log("interpret", f"{'Hibrit' if mode == 'hybrid' else 'CV'} çıkarım {wall} s: {len(scene['entities']) - 1} nesne, rota {len(scene['route_m'])} nokta",
             wall_s=wall, mode=mode)
    return scene


COLORS = dict(river=(200, 90, 20), bridge=(20, 20, 210), house=(150, 30, 160), forest=(30, 120, 30), road=(20, 80, 150),
              rock=(70, 70, 70), lake=(230, 140, 30), tower=(120, 40, 120), fence=(0, 170, 230), hill=(40, 90, 140),
              meadow=(55, 135, 70), field=(45, 120, 125), sand=(75, 145, 185), windmill=(65, 75, 165),
              watermill=(120, 105, 75), well=(115, 110, 110), campfire=(15, 90, 195), tent=(100, 125, 10),
              lamp=(15, 115, 185), stall=(155, 65, 180), checkpoint=(118, 70, 25), collectible=(15, 149, 211))


def _shape(ov, e, px, W, H, col, th):
    if e["type"] in GAMEPLAY_SYMBOLS:
        kind = cv2.MARKER_DIAMOND if e['type'] == 'collectible' else cv2.MARKER_SQUARE
        cv2.drawMarker(ov, px(e['center_m']), col, kind, 18, th, cv2.LINE_AA)
    elif e["type"] in ("road", "fence"):
        cv2.polylines(ov, [np.array([px(p) for p in e["path_m"]])], False, col, th + 2, cv2.LINE_AA)
    elif e["type"] == "river" and river_bank_polygon(e):  # curved river: channel band of width_m (R-12)
        cv2.polylines(ov, [np.array([px(p) for p in river_bank_polygon(e)])], True, col, th, cv2.LINE_AA)
    elif e.get("outline_m"):  # schema 3 forest/lake polygon (R-13)
        cv2.polylines(ov, [np.array([px(p) for p in e["outline_m"]])], True, col, th, cv2.LINE_AA)
    else:
        box = cv2.boxPoints((tuple(e["center_m"][:2]), tuple(e["size_m"][:2]), e.get("yaw_deg", 0)))
        cv2.polylines(ov, [np.array([px(p) for p in box])], True, col, th, cv2.LINE_AA)


def overlay(img, scene, out, selected=None, stall=None):
    """Extracted entities over the drawing. selected: id drawn with a yellow halo (Studio inspector, R-18).
    Entities with needs_confirmation (R-19a) get an orange halo and a '?' next to their id."""
    ov = img.copy(); W, H = scene["world_size_m"]
    px = lambda p: (int(p[0] / W * img.shape[1]), int(p[1] / H * img.shape[0]))
    for e in scene["entities"]:
        if e["type"] == "terrain":
            continue
        if e.get("needs_confirmation"):
            _shape(ov, e, px, W, H, (0, 140, 255), 9)
        if e["id"] == selected:
            _shape(ov, e, px, W, H, (0, 230, 255), 13)
    for e in scene["entities"]:
        if e["type"] == "terrain":
            continue
        col = COLORS.get(e["type"], (0, 0, 0))
        _shape(ov, e, px, W, H, col, 3)
        for t in e.get("tree_points_m", []):
            cv2.drawMarker(ov, px(t), (20, 90, 20), cv2.MARKER_CROSS, 18, 3)
        if e["type"] == "road" and e["id"] != selected:
            continue
        name = e["id"] + (" ?" if e.get("needs_confirmation") else "")
        lab = px(e["center_m"]); cv2.putText(ov, name, (lab[0] - 40, lab[1] - 8), cv2.FONT_HERSHEY_SIMPLEX, .6, (255, 255, 255), 4, cv2.LINE_AA)
        cv2.putText(ov, name, (lab[0] - 40, lab[1] - 8), cv2.FONT_HERSHEY_SIMPLEX, .6, col, 2, cv2.LINE_AA)
    if scene.get("route_m"):
        cv2.polylines(ov, [np.array([px(p) for p in scene["route_m"]])], False, (230, 0, 230), 3, cv2.LINE_AA)
        cv2.circle(ov, px(scene['route_m'][0]), 6, (59, 148, 29), 2, cv2.LINE_AA)
    if stall is not None:
        cv2.drawMarker(ov, px(stall), (0, 255, 255), cv2.MARKER_TILTED_CROSS, 26, 7, cv2.LINE_AA)
        cv2.drawMarker(ov, px(stall), (0, 65, 210), cv2.MARKER_TILTED_CROSS, 26, 3, cv2.LINE_AA)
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
    _save_scene(sess, scene)
    sess.log("edit", f"Kullanıcı düzeltmesi: {entity_id} {field} → {value}")
    return scene


def _scene(sess):
    return json.loads(sess.path("scene.json").read_text(encoding="utf-8"))


def _save_scene(sess, scene):
    err = validate_scene(scene)
    if err:
        raise DrawingError(err)
    sess.path("scene.json").write_text(json.dumps(scene, indent=2, ensure_ascii=False), encoding="utf-8")
    overlay(cv2.imread(str(sess.path("drawing.png"))), scene, sess.path("overlay.png"))
    save_crossing_checks(sess, scene)


def correct_route(sess, mode, points, revision):
    world = world_name(sess)
    scene = STORE.effective(world) if revision else _scene(sess)
    if scene['scene_revision'] != revision and revision:
        raise ToolError('The world changed. Open the route editor again.')
    width, height = scene['world_size_m']
    selected = [[round(u * width, 3), round(v * height, 3)] for u, v in points]
    current = scene.get('route_m', [])
    if mode == 'start' and len(selected) == 1 and len(current) >= 2:
        route = selected + current[1:]
    elif mode == 'redraw':
        route = selected
    else:
        raise ToolError('Select a route start or trace at least two points.')
    validate_route(route, scene)
    if revision:
        change = apply_ops(sess, [dict(op='world', set=dict(route_m=route))], expected_revision=revision)
        if not change['applied']:
            raise ToolError(change.get('reason') or 'The new route matches the current route.')
    else:
        _save_scene(sess, {**scene, 'route_m': route})
        change = None
    write_json(sess.path('manual_route.json'), route)
    return change


def edit_gameplay_symbol(sess, mode, selected, points, revision):
    if mode not in (*GAMEPLAY_SYMBOLS, 'move-symbol', 'delete-symbol'):
        raise ToolError('Choose a gameplay symbol tool.')
    world = world_name(sess)
    scene = STORE.effective(world) if revision else _scene(sess)
    if revision and scene['scene_revision'] != revision:
        raise ToolError('The world changed. Select the gameplay symbol again.')
    by_id = {e['id']: e for e in scene['entities']}
    entity = by_id.get(selected)
    if mode in ('move-symbol', 'delete-symbol') and (not entity or entity['type'] not in GAMEPLAY_SYMBOLS):
        raise ToolError('Select a checkpoint or collectible first.')
    if mode == 'delete-symbol':
        operation = dict(op='delete', id=selected)
    else:
        if len(points) != 1:
            raise ToolError('Select one point on the drawing.')
        width, height = scene['world_size_m']
        u, v = points[0]
        center = [round(u * width, 3), round(v * height, 3), 0.]
        if start_problem(center[:2], scene) or water_at(center[:2], scene):
            raise ToolError('Place the symbol on walkable land inside the map.')
        if any((mode != 'move-symbol' or e['id'] != selected) and e['type'] in GAMEPLAY_SYMBOLS
               and math.dist(center[:2], e['center_m'][:2]) < .6 for e in scene['entities']):
            raise ToolError('Leave at least 0.6 m between gameplay symbols.')
        if mode == 'move-symbol':
            operation = dict(op='update', id=selected, set={'center_m': center})
        else:
            i = 1
            while f'{mode}_{i}' in by_id:
                i += 1
            symbol = dict(id=f'{mode}_{i}', type=mode, center_m=center, size_m=list(GAMEPLAY_SYMBOLS[mode]),
                          material_type='stone', drawing_color='', description='Gameplay symbol authored on the Studio drawing.',
                          provenance={'geometry': 'Studio gameplay symbol'})
            operation = dict(op='add', entity=symbol)
    if revision:
        result = apply_ops(sess, [operation], expected_revision=revision)
        if not result['applied']:
            raise ToolError(result.get('reason') or 'Game symbol edit could not be saved.')
        return result
    if operation['op'] == 'delete':
        scene['entities'].remove(entity)
    elif operation['op'] == 'update':
        entity.update(operation['set'])
    else:
        scene['entities'].append(operation['entity'])
    _save_scene(sess, scene)
    return None


def gameplay_ink_candidates(sess):
    scene = _scene(sess)
    image = cv2.imread(str(sess.path('drawing.png')))
    if image is None:
        raise DrawingError('Load a drawing before scanning gameplay marks.')
    return scan_gameplay_ink(image, scene['world_size_m'])


def confirm_water(sess, river_geometry=None):
    scene = _scene(sess)
    if not scene.get("water_needs_confirmation"):
        raise DrawingError("There is no pending river check")
    if river_geometry is not None:
        top_x, bottom_x, width = river_geometry
        world_width, height = scene["world_size_m"]
        if (not all(math.isfinite(value) for value in river_geometry) or not .5 <= width <= 200
                or min(top_x, bottom_x) <= width / 2 or max(top_x, bottom_x) >= world_width - width / 2):
            raise DrawingError("Enter a river width and top/bottom positions that leave land on both sides")
        river = dict(id="river_1", type="river", center_m=[(top_x + bottom_x) / 2, height / 2, 0.0],
                     size_m=[abs(top_x - bottom_x) + width, height, .2], material_type="water",
                     drawing_color="blue", provenance={"geometry": "user confirmed river"})
        if top_x != bottom_x:
            river.update(path_m=[[top_x, 0.0], [bottom_x, height]], width_m=width)
            scene["schema_version"] = 3
        scene["entities"].append(river)
    scene.pop("water_needs_confirmation", None)
    _save_scene(sess, scene)
    sess.log("edit", "Nehir kullanıcının verdiği ölçülerle eklendi" if river_geometry else "Kullanıcı nehir olmadığını onayladı")


def select_overlay(sess, entity_id):
    """Overlay with one entity highlighted (Studio linked selection, R-18). Returns the png path."""
    out = sess.path("overlay_selected.png")
    world = world_name(sess)
    scene = STORE.effective(world) if world in STORE.list() else _scene(sess)
    overlay(cv2.imread(str(world_drawing(sess, scene["scene_revision"]))), scene, out, entity_id)
    return out


# ---------- 2b. human in the loop (R-19c) ----------
def confirmations(scene):
    """Entities the extraction flagged (R-19a) and the user has not confirmed yet: [(id, type, reason)]."""
    return [dict(id=e["id"], type=e["type"], reason=e.get("confirmation_reason", ""),
                 proposal_m=_bridge_proposal(e)) for e in scene["entities"] if e.get("needs_confirmation")]


def _bridge_proposal(e):
    """R-20: proposed deck length (m) of a bridge flagged bridge_end_short_of_bank, else None."""
    if e["type"] != "bridge" or "bridge_end_short_of_bank" not in e.get("confirmation_reason", ""):
        return None
    p = e.get("provenance", {}).get("bridge_end_check", {}).get("proposed_length_m")
    return float(p) if p is not None else None


def _extension_provenance(e, check, revision):
    """Provenance stored with a size_m user choice (R-20)."""
    prov = e.get("provenance", {})
    return dict(reason="bridge_end_short_of_bank", drawn_size_m=prov.get("drawn_size_m", e["size_m"]),
                proposed_length_m=check["proposed_length_m"],
                min_length_to_reach_both_banks_m=check["min_length_to_reach_both_banks_m"],
                bank_margin_m=check["bank_margin_m"], revision=revision)


def extend_bridge(sess, bridge_id, built=False):
    """'Extend to reach both banks' (R-20): the user's choice, never applied silently. Before the build the interpretation
    gets the proposed length (drawn size kept in provenance) and create_world stores it as a size_m user_choice override;
    after the build the override is recorded at once. Either way later drawing revisions do not silently overwrite it."""
    if built:
        world = world_name(sess)
        w = STORE.inspect(world)
        c = next((x for x in w["bridge_checks"] if x["bridge"] == bridge_id), None)
        if c is None:
            raise DrawingError(f"{bridge_id} crosses no river; nothing to extend")
        if c["proposed_length_m"] is None:
            raise DrawingError(f"{bridge_id} is not across the river; no length to propose")
        b = next(e for e in w["entities"] if e["id"] == bridge_id)
        size = [c["proposed_length_m"], *b["size_m"][1:]]
        base_b = next(e for e in STORE.base(world)["entities"] if e["id"] == bridge_id)
        prov = _extension_provenance(base_b, c, w["revision"])
        STORE.record_manual_edit(world, bridge_id, "size_m", size, source="user_choice", provenance=prov)
        _save_world_crossing_checks(sess, world)
        old = b["size_m"][0]
    else:
        scene = _scene(sess); b = next(e for e in scene["entities"] if e["id"] == bridge_id)
        c = next((x for x in bridge_checks(scene["entities"]) if x["bridge"] == bridge_id), None)
        if b["type"] != "bridge" or c is None:
            raise DrawingError(f"{bridge_id} is not a bridge over a river; nothing to extend")
        if c["proposed_length_m"] is None:
            raise DrawingError(f"{bridge_id} is not across the river; no length to propose")
        prov = b.setdefault("provenance", {})
        old = prov.get("drawn_size_m", b["size_m"])[0]
        if "drawn_size_m" not in prov:
            prov["drawn_size_m"] = list(b["size_m"])
            prov["bridge_end_check"] = {k: c[k] for k in ("west_end_over_land_m", "east_end_over_land_m",
                                                          "min_length_to_reach_both_banks_m", "bank_margin_m",
                                                          "proposed_length_m", "river")}
        b["size_m"] = [c["proposed_length_m"], *b["size_m"][1:]]
        prov["size_m"] = "user_choice"
        prov["length"] = (f"user_choice: extend to reach both banks (R-20): {old} -> {c['proposed_length_m']} m = "
                          f"min {c['min_length_to_reach_both_banks_m']} + 2 x {c['bank_margin_m']} m")
        b["needs_confirmation"] = False
        _save_scene(sess, scene)
    sess.log("choice", f"Kullanıcı seçimi: {bridge_id} iki kıyıya uzatıldı {old} → {c['proposed_length_m']} m "
                       f"(en az {c['min_length_to_reach_both_banks_m']} m + 2 x {c['bank_margin_m']} m pay)"
             + (" — dünyaya kullanıcı seçimi olarak kaydedildi" if built else ""),
             bridge=bridge_id, drawn_m=old, proposed_m=c["proposed_length_m"])
    return c["proposed_length_m"]


def confirm_entity(sess, entity_id):
    scene = _scene(sess); e = next(x for x in scene["entities"] if x["id"] == entity_id)
    e["needs_confirmation"] = False
    e.setdefault("provenance", {})["confirmation"] = f"user confirmed ({e.get('confirmation_reason', '')})"
    _save_scene(sess, scene)
    sess.log("confirm", f"Kullanıcı onayladı: {entity_id} ({e['type']})")
    return scene


def change_type(sess, entity_id, new_type):
    """User correction of a flagged point/region entity before the world exists. The entity gets the next free id of the
    new type (no world identity exists yet); fields the new type does not allow are dropped; the contract re-validates."""
    if new_type not in CHANGEABLE_TYPES:
        raise DrawingError(f"type must be one of {CHANGEABLE_TYPES}")
    scene = _scene(sess); e = next(x for x in scene["entities"] if x["id"] == entity_id)
    if e["type"] not in CHANGEABLE_TYPES:
        raise DrawingError(f"{e['type']} keeps its type (its geometry fields do not translate)")
    old = e["type"]
    change_entity_type(e, new_type, {x["id"] for x in scene["entities"]})
    _save_scene(sess, scene)
    sess.log("confirm", f"Kullanıcı türü değiştirdi: {entity_id} ({old}) → {e['id']} ({new_type})")
    return e["id"]


def change_entity_type(e, new_type, taken):
    old, entity_id = e['type'], e['id']
    i = 1
    while f"{new_type}_{i}" in taken:
        i += 1
    e.update(id=f"{new_type}_{i}", type=new_type, needs_confirmation=False)
    if new_type != "forest":
        e.pop("tree_points_m", None)
    if new_type not in OUTLINE_TYPES:
        e.pop("outline_m", None)
    if new_type not in ("house", "bridge", "tower", "rock"):
        e.pop("yaw_deg", None)
    if e.get("variant") not in VARIANTS.get(new_type, []):
        e.pop("variant", None)
    if new_type == "hill":
        e["size_m"][2] = min(e["size_m"][2], round(0.35 * min(e["size_m"][:2]), 2))
    e.setdefault("provenance", {})["type"] = f"user changed type {old} -> {new_type} (was {entity_id})"
    e["provenance"].setdefault("user_type_from", old)


def retain_type_corrections(old, new):
    """Carry an explicit type choice to a unique nearby detection on a redraw."""
    candidates = copy.deepcopy(new['entities'])
    used = set()
    for entity in old['entities']:
        source = entity.get('provenance', {}).get('user_type_from')
        if not source or source == entity['type']:
            continue
        near = [e for e in candidates if e['id'] not in used and e['type'] in (source, entity['type'])
                and math.dist(e['center_m'][:2], entity['center_m'][:2]) <= 2.0]
        if len(near) != 1:
            continue
        match = near[0]
        if match['type'] != entity['type']:
            change_entity_type(match, entity['type'], {e['id'] for e in candidates})
        match.setdefault('provenance', {})['user_type_from'] = source
        used.add(match['id'])
    candidate = {**new, 'entities': candidates}
    return new if validate_scene(candidate) else candidate


def variant_groups(scene):
    """One choice group per type present that has look variants: type, entity ids, the current common variant ('' = standard)."""
    out = []
    for typ, options in VARIANTS.items():
        ents = [e for e in scene["entities"] if e["type"] == typ]
        if ents:
            cur = {e.get("variant", "") for e in ents}
            out.append(dict(type=typ, ids=[e["id"] for e in ents], options=list(options), current=cur.pop() if len(cur) == 1 else "mixed",
                            user_choice=any(e.get("provenance", {}).get("variant") == "user_choice" for e in ents)))
    return out


def thumb_name(typ, variant):
    return f"{'ground' if typ in ('terrain', 'meadow') else typ}_{variant}.png"


def set_variant(sess, typ, variant, built=False):
    """The user's look choice for every entity of a type (R-19c). Stored in the interpretation with provenance
    'user_choice'; create_world turns it into a world-store override, and if the world exists it is recorded at once,
    so later drawing revisions never silently overwrite it. variant '' = standard look (only before the world exists)."""
    if variant and variant not in VARIANTS.get(typ, []):
        raise DrawingError(f"variant for {typ} must be one of: {', '.join(VARIANTS.get(typ, [])) or 'none'}")
    if built and not variant:
        raise DrawingError("The standard look can be restored only before the world is built; pick a variant")
    scene = _scene(sess); ids = []
    for e in scene["entities"]:
        if e["type"] == typ:
            prov = e.setdefault("provenance", {})
            prov.pop("asset_kit", None)
            if variant:
                e["variant"] = variant; prov["variant"] = "user_choice"
            else:
                e.pop("variant", None); prov.pop("variant", None)
            ids.append(e["id"])
    _save_scene(sess, scene)
    if built:
        world = world_name(sess)
        for e in STORE.effective(world)["entities"]:
            if e["type"] == typ:
                STORE.record_manual_edit(world, e["id"], "variant", variant, source="user_choice")
    sess.log("choice", f"Kullanıcı seçimi: {typ} görünümü = {variant or 'standart'} ({', '.join(ids)})"
             + (" — dünyaya kullanıcı seçimi olarak kaydedildi" if built else ""), type=typ, variant=variant, ids=ids)
    return ids


def apply_asset_kit(sess, key):
    kit = ASSET_KITS.get(key)
    if not kit:
        raise DrawingError("Choose a known asset kit.")
    scene = _scene(sess)
    chosen = []
    for entity in scene["entities"]:
        variant = kit["variants"].get(entity["type"])
        provenance = entity.setdefault("provenance", {})
        if variant and (provenance.get("variant") != "user_choice" or provenance.get("asset_kit")):
            entity["variant"] = variant
            provenance.update(variant="user_choice", asset_kit=key)
            chosen.append(entity["id"])
    _save_scene(sess, scene)
    sess.log("choice", f"Asset kit {key}: {', '.join(chosen)}", kit=key, ids=chosen)
    return chosen


# ---------- 2c. written height notes (R-13 stretch, apps/sketch_to_world/notes.py) ----------
def read_height_notes(sess):
    """One Gemma call reads the written notes; code parses heights and picks the house within 8 m. Raw reply:
    <session>/notes/notes.gemma.json (never edited); derived: notes.checked.json. Returns the suggestions."""
    from notes import attach_heights, read_notes
    out = sess.path("notes"); t = time.perf_counter()
    notes = read_notes(sess.path("drawing.png"), out)
    sugg = attach_heights(_scene(sess), notes)
    (out / "notes.checked.json").write_text(json.dumps(dict(notes=notes, suggestions=sugg), indent=2, ensure_ascii=False), encoding="utf-8")
    sess.log("notes", f"Gemma notları okudu ({round(time.perf_counter() - t, 1)} s): {len(notes)} not, {len(sugg)} yükseklik önerisi")
    return sugg


def height_suggestions(sess):
    p = sess.path("notes") / "notes.checked.json"
    return json.loads(p.read_text(encoding="utf-8"))["suggestions"] if p.exists() else []


def confirm_height(sess, entity_id):
    s = next(x for x in height_suggestions(sess) if x["house_id"] == entity_id)
    scene = _scene(sess); e = next(x for x in scene["entities"] if x["id"] == entity_id)
    e["size_m"][2] = s["height_m"]
    e.setdefault("provenance", {})["height"] = f"user confirmed note '{s['note_text']}' ({s['source']})"
    _save_scene(sess, scene)
    sess.log("edit", f"Kullanıcı yüksekliği onayladı: {entity_id} = {s['height_m']} m (not '{s['note_text']}')")
    return scene


# ---------- 3. world ----------
def world_name(sess):
    return f"studio_{sess.id}"


def create_world(sess):
    scene = json.loads(sess.path("scene.json").read_text(encoding="utf-8"))
    if scene.get("water_needs_confirmation"):
        raise DrawingError("Confirm the river before building the world")
    fixture = f"studio_{sess.id}"
    extended = [e for e in scene["entities"] if e.get("provenance", {}).get("size_m") == "user_choice"]
    base = json.loads(json.dumps(scene))
    for e in base["entities"]:  # R-20: the base revision keeps the drawn length; the extension is the user's override
        if e.get("provenance", {}).get("size_m") == "user_choice":
            e["size_m"] = list(e["provenance"]["drawn_size_m"])
    (SCENES / f"{fixture}.json").write_text(json.dumps(base, indent=2, ensure_ascii=False), encoding="utf-8")
    name = world_name(sess)
    if name in STORE.list():
        shutil.rmtree(Path(STORE.folder) / name)
    info = STORE.create(name, fixture)
    write_json(sess.path("drawing_reference_0001.json"), dict(scene=base, drawing="drawing.png"))
    chosen = [e for e in scene["entities"] if e.get("variant") and e.get("provenance", {}).get("variant") == "user_choice"]
    for e in chosen:  # R-19c: look choices become user overrides, kept across drawing revisions
        STORE.record_manual_edit(name, e["id"], "variant", e["variant"], source="user_choice")
    for e in extended:  # R-20: 'extend to reach both banks' becomes a size_m user choice with provenance
        check = dict(e["provenance"]["bridge_end_check"], proposed_length_m=e["size_m"][0])
        STORE.record_manual_edit(name, e["id"], "size_m", e["size_m"], source="user_choice",
                                 provenance=_extension_provenance(e, check, info["revision"]))
    chosen = chosen + extended
    sess.path("timeline.json").unlink(missing_ok=True)
    unconfirmed = len(confirmations(scene))
    sess.log("world", f"Dünya oluşturuldu: {name} r{info['revision']}, {len(info['entities'])} nesne"
             + (f", {len(chosen)} kullanıcı seçimi" if chosen else "") + (f", {unconfirmed} onaylanmamış" if unconfirmed else ""))
    _save_world_crossing_checks(sess, name)
    return STORE.inspect(name) if chosen else info


def render(sess, label, *, offscreen=False, pose=None):
    """Real Unreal render of the current effective world (perspective). Opens an Unreal window for ~30 s."""
    scene = STORE.effective(world_name(sess))
    fix = f"studio_{sess.id}_render"
    # A fresh -game process starts at revision 0 and rejects r2+/base>0 as stale; render the same entities as r1/base 0.
    (SCENES / f"{fix}.json").write_text(json.dumps({**scene, "scene_revision": 1, "base_revision": 0}, ensure_ascii=False), encoding="utf-8")
    out = sess.path(f"render_{label}"); shutil.rmtree(out, ignore_errors=True); out.mkdir()
    t = time.perf_counter()
    shaders = ROOT / "runtime/shader_work"
    window = ["-RenderOffscreen", "-ddc=NoZenLocalFallback", f"-shaderworkingdir={shaders}"] if offscreen else ["-windowed", "-WinX=60", "-WinY=60"]
    if offscreen:
        shaders.mkdir(parents=True, exist_ok=True)
    command = [str(UE), str(PROJECT), "/Game/SketchWorld/Maps/Demo", "-game", *window, "-ResX=1280", "-ResY=960",
               "-ForceRes", "-unattended", "-nosound", f"-SketchBaseline={fix}.json", f"-SketchRevision={fix}.json",
               "-SketchCaptureView=perspective", f"-SketchCaptureDir={out}", f"-abslog={out / 'capture.log'}"]
    if pose:
        command.append(f"-SketchCapturePose={pose}")
    env = os.environ.copy()
    if not env.get("UE-LocalDataCachePath"):
        cache = ROOT / "runtime/ue_ddc"
        cache.mkdir(parents=True, exist_ok=True)
        env["UE-LocalDataCachePath"] = str(cache)
    print(subprocess.list2cmdline(command), flush=True)
    process = subprocess.run(command, timeout=180, env=env)
    png = out / "baseline_unreal.png"
    if process.returncode and not png.exists():
        raise RuntimeError(f"Unreal capture exited with code {process.returncode}. See {out / 'capture.log'}")
    for _ in range(40):
        if png.exists():
            break
        time.sleep(1)
    if not png.exists():
        raise RuntimeError("Unreal görüntüsü alınamadı; capture.log'a bak")
    dst = sess.path(f"render_{label}.png"); shutil.copy(png, dst)
    sess.log("render", f"Unreal görüntüsü ({round(time.perf_counter() - t, 1)} s)", file=dst.name)
    return dst


def editor_status(timeout=3):
    """(reachable, reason): is the SketchWorld Unreal Editor's own MCP server answering (R-15)?"""
    from unreal_editor import UnrealEditor, EditorUnavailable, URL
    try:
        UnrealEditor(timeout=timeout).call("editor_toolset.toolsets.scene.SceneTools", "get_current_level")
        return True, ""
    except EditorUnavailable:
        return False, f"Unreal Editor did not answer at {URL}. Open unreal/SketchWorld/SketchWorld.uproject."
    except Exception as e:  # editor answered but the tool failed
        return False, f"Unreal Editor MCP error: {str(e)[:160]}"


def editor_show(sess):
    """'Show in Unreal Editor' (R-15): sync the effective world into the open editor level (stable ids, transient actors),
    verify the actor labels, then capture the engine-rendered viewport. A sync is not a playtest."""
    from editor_sync import EditorSync
    scene = STORE.effective(world_name(sess)); sync = EditorSync()
    r = sync.sync(scene)
    if "error" in r:
        raise RuntimeError(f"{r['error']}: {r['message']}")
    out = sess.path(f"editor_r{scene['scene_revision']}_{int(time.time())}.png")
    cap = sync.capture(scene["world_size_m"], "perspective", out_path=str(out))
    if "error" in cap:
        raise RuntimeError(f"{cap['error']}: {cap['message']}")
    s = r.get("summary") or {}
    sess.log("editor", f"Unreal Editor'e aktarıldı r{scene['scene_revision']}: doğrulandı={r['verified']}, "
             f"eksik {len(r['missing'])}, fazla {len(r['extra'])}, {r['wall_s']} s; görüntü sha256 {cap['sha256'][:12]}",
             verified=r["verified"], summary=s, capture=cap)
    return out, r, cap


def editor_transforms(sess, mode='preview', token=None, on_conflict='fail'):
    from editor_sync import EditorSync, stage_editor_transforms
    world = world_name(sess)
    result = stage_editor_transforms(STORE, EditorSync(), world, mode, token, on_conflict)
    patch = result.get('patch', {})
    if patch.get('applied'):
        patch['crossing_checks_after'] = _save_world_crossing_checks(sess, world)
        sess.log('editor', f"Editor transforms saved as r{patch['new_revision']}", operations=result['operations'])
    return result


def export_scene(sess):
    scene = STORE.effective(world_name(sess))
    return f"{world_name(sess)}-r{scene['scene_revision']}.json", {**scene, 'scene_revision': 1, 'base_revision': 0}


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
    route = scene.get("route_m") or []
    # Unreal spawns at the route start only when it passes the same water/house rule (ASketchWorldBuilder::IsBlockedStart).
    problem = start_problem(route[0], scene) if route else None
    bank = bool(problem) and ("water" in problem or "house" in problem)  # the engine-limit rule only applies to RL resets
    note = f"; rota başlangıcı kullanılamadı ({problem}), oyuncu kıyıda başlar" if bank else ""
    sess.log("play", "Oyun penceresi açıldı" + note, pid=proc.pid, fixture=fixture, start_problem=problem)
    return proc.pid


def race_ghost(result, job):
    """R-33 ghost JSON from a playtest result: ppo_jump run 0 (a replay of a recorded run, not a new run)."""
    run = next((r for r in result.get("results", []) if r.get("controller") == "ppo_jump" and r.get("run") == 0 and r.get("trace")), None)
    if run is None:
        raise ToolError("Bu testte öğrenen test edicinin (ppo_jump) 0. koşusu yok")
    t0 = run["trace"][0]["simulation_time_s"]
    return dict(ghosts=[dict(label=f"learned tester (PPO), recorded run, job {job}", learned=True, result=run["result"], samples=[
        [round(s["simulation_time_s"] - t0, 4), *s["position"], *s["velocity"], 1 if s["grounded"] else 0] for s in run["trace"]])],
        start_delay_s=0)


def race_world(sess):
    """'Race the tester' (R-33): play the effective world next to the learned tester's recorded run 0 of the latest playtest
    of the current revision (-SketchGhosts + -SketchRace). Returns the pid."""
    scene = STORE.effective(world_name(sess)); revision = scene["scene_revision"]
    job = current_playtest_job(sess, revision)
    status = JOBS.status(job, include_trace=True)
    if "result" not in status:
        raise ToolError(f"Test sonucu okunamadı (job {job}, {status.get('phase')})")
    ghost = sess.path("race_ghost.json")
    ghost.write_text(json.dumps(race_ghost(status["result"], job)), encoding="utf-8")
    fixture = f"studio_{sess.id}_play"
    (SCENES / f"{fixture}.json").write_text(json.dumps({**scene, "scene_revision": 1, "base_revision": 0}, ensure_ascii=False), encoding="utf-8")
    proc = subprocess.Popen(play_command(fixture) + [f"-SketchGhosts={ghost.resolve()}", "-SketchRace"])
    sess.log("race", f"Yarış penceresi açıldı (r{revision}, hayalet: ppo_jump koşu 0, job {job})", pid=proc.pid,
             fixture=fixture, job=job)
    return proc.pid


# ---------- 4. playtest ----------
def current_playtest_job(sess, revision):
    path = sess.path("timeline.json")
    entries = json.loads(path.read_text(encoding="utf-8")) if path.exists() else []
    for entry in entries:
        if entry["revision"] == revision:
            return entry["job"]
    raise ToolError(f"r{revision} için henüz test yok: önce test et")


def export_current_playtest(sess):
    revision = STORE.revision(world_name(sess))
    return export_playtest(JOBS, current_playtest_job(sess, revision))


def _route(sess):
    world = world_name(sess)
    scene = STORE.effective(world) if world in STORE.list() else _scene(sess)
    route = scene.get("route_m") or []
    if len(route) < 2:
        raise ToolError("Çizimde kırmızı rota bulunamadı")
    return route


TESTERS = ("both", "both_jump")  # R-18 tester choice: walking tester / jumping tester (each: learned PPO + hand-written reference)


def start_playtest(sess, level_job=None, controller=None):
    """level_job (a finished train_on_level job for this revision) runs 'both_level': frozen ppo_jump vs the level copy.
    controller: 'both' (walking) or 'both_jump' (jumping); default STUDIO_CONTROLLER."""
    scene = STORE.effective(world_name(sess)); route = _route(sess)
    controller = controller or STUDIO_CONTROLLER
    if controller not in TESTERS:
        raise ToolError(f"tester must be one of {TESTERS}")
    save_crossing_checks(sess, scene, route)
    # R-17: both_jump (learned BC+PPO jump policy + hand-written jump reference); the rule and its numbers are in
    # experiments/rl_product_jump/README.md. MCP run_playtest keeps 'both' as its default.
    job = JOBS.start(world_name(sess), scene["scene_revision"], scene, route, "both_level" if level_job else controller,
                     runs=STUDIO_RUNS, seed=STUDIO_SEED, level_job=level_job)
    sess.log("playtest", f"Gerçek Unreal testi başladı (r{scene['scene_revision']}, {controller}, {STUDIO_RUNS} koşu, seed {STUDIO_SEED})", job=job)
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


def playtest_cards(result, lang="tr"):
    """R-17 report v2: one result card per controller from result.json 'summary' (k/N, median time, fall points)."""
    tr = lang == "tr"; cards = []
    for s in result.get("summary", []):
        learned = s["controller"].startswith("ppo")
        if tr:
            name = ("PPO (öğrenilmiş)" if learned else "Referans (elle yazılmış, RL değil)") + (" + zıplama" if "_jump" in s["controller"] else "")
        else:
            name = ("PPO (learned)" if learned else "Reference (hand-written, not RL)") + (" + jump" if "_jump" in s["controller"] else "")
        if s["controller"].endswith("_level"):
            name += (", bu dünyada eğitildi (aynı dünyada eğitildi ve test edildi, genelleme değil)" if tr else
                     ", trained on this world (trained and tested on the same world, not generalization)")
        t = s["success_sim_s"]
        falls = "; ".join(f"({f['last_support_m'][0]:.1f}, {f['last_support_m'][1]:.1f})" + (f" → {f['fell_into']}" if f.get("fell_into") else "")
                          for f in s["fall_points"] if f.get("last_support_m")) or "–"
        median = "medyan" if tr else "median"
        cards.append(dict(controller=name, result="success" if s["successes"] == s["runs"] else "fall" if s["falls"] else "timeout",
                          kn=f"{s['successes']}/{s['runs']} {'koşu' if tr else 'runs'}, seed {result['metadata'].get('seed', 0)}",
                          sim=f"{median} {t['median']:.1f} s ({t['min']:.1f}–{t['max']:.1f})" if t else "–",
                          falls=falls, crossed=f"{s['bridge_crossed_runs']}/{s['runs']}", jumps=str(s["jumps"])))
    return cards


def playtest_badge(result, lang="en"):
    """Short timeline badge from result.json 'summary' (R-18): per controller crossed k/N, fell at x=…, or timeout.
    'crossed' is used only when every run reached the goal; the x is the last grounded point of the first fall."""
    tr = lang == "tr"; parts = []; worst = "success"
    for s in result.get("summary", []):
        who = "PPO" if s["controller"].startswith("ppo") else ("ref" if not tr else "referans")
        kn = f"{s['successes']}/{s['runs']}"
        if s["successes"] == s["runs"]:
            parts.append(f"{who} {'geçti' if tr else 'crossed'} {kn}")
        elif s["falls"]:
            f = next((f for f in s["fall_points"] if f.get("last_support_m")), None)
            at = f" x={f['last_support_m'][0]:.1f}" if f else ""
            parts.append(f"{who} {kn}, {'düştü' if tr else 'fell at'}{at}"); worst = "fall"
        else:
            parts.append(f"{who} {kn}, {'zaman aşımı' if tr else 'timeout'}"); worst = "fall" if worst == "fall" else "timeout"
    return " · ".join(parts), worst


def playtest_verdict(result, entities, lang="en"):
    """R-29 plain-language result for the monster's speech bubble and the crossing meter, from result.json 'summary'.
    The meter shows the learned tester (first 'ppo*' controller). Pure: no file or store access."""
    tr = lang == "tr"; summary = result.get("summary", [])
    learned = next((s for s in summary if s["controller"].startswith("ppo")), summary[0] if summary else None)
    lines = []
    for s in summary:
        c = s["controller"]
        mode = ("zıplayarak" if tr else "with jumps") if "_jump" in c else ("yürüyerek" if tr else "walking")
        if c.startswith("ppo"):
            label = f"{mode}, öğrenilmiş karakter (PPO)" if tr else f"{mode}, learned tester (PPO)"
        else:
            label = f"{mode}, elle yazılmış referans, RL değil" if tr else f"{mode}, hand-written reference, not RL"
        if c.endswith("_level"):
            label += (", bu dünyada eğitildi (aynı dünyada eğitildi ve test edildi, genelleme değil)" if tr else
                      ", trained on this world (trained and tested on the same world, not generalization)")
        lines.append(dict(label=label, kn=f"{s['successes']}/{s['runs']}",
                          cls="success" if s["successes"] == s["runs"] else "fall" if s["falls"] else "timeout"))
    k, n = (learned["successes"], learned["runs"]) if learned else (0, 0)
    all_success = bool(summary) and all(s["successes"] == s["runs"] for s in summary)
    learned_fail = k < n
    crossed = f"{n} koşudan {k} tanesi karşıya geçti." if tr else f"{k} of {n} runs crossed."
    if all_success:
        lead = "Yaşıyor!" if tr else "It's alive!"
        if len(summary) > 1:
            sentence = (f"İki karakter için de {n} koşudan {k} tanesi karşıya geçti." if tr else
                        f"{k} of {n} runs crossed, for both testers.")
        else:
            sentence = crossed
    elif learned_fail and learned["falls"] > 0:
        f = next((f for f in learned["fall_points"] if f.get("fell_into")), None)
        kind = next((e.get("type") for e in entities if f and e.get("id") == f["fell_into"]), None)
        if kind in ("river", "lake"):
            lead = "Karakter suya düştü." if tr else f"The tester fell into the {kind}."
        else:
            lead = "Karakter düştü." if tr else "The tester fell."
        sentence = crossed
    elif learned_fail:
        lead = "Karakter hedefe zamanında ulaşamadı." if tr else "The tester did not reach the goal in time."
        sentence = crossed
    else:
        other = next(s for s in summary if s["successes"] < s["runs"])
        k2, n2 = other["successes"], other["runs"]
        lead = "Öğrenilmiş karakter geçti." if tr else "The learned tester crossed."
        sentence = (f"{n} koşudan {k} tanesi geçti; elle yazılmış referans (RL değil) {n2} koşudan {k2} tanesini geçti." if tr else
                    f"{k} of {n} runs crossed; the hand-written reference (not RL) crossed {k2} of {n2}.")
    meta = result.get("metadata", {})
    return dict(lead=lead, sentence=sentence, k=k, n=n, seed=meta.get("seed", 0), jitter_m=meta.get("jitter_radius_m"),
                all_success=all_success, learned_fail=learned_fail, lines=lines)


def bridge_sketch(check):
    """R-29 to-scale bridge sketch for one bridge_checks entry: river and deck positions in % of a span
    max(bridge, river) * 1.4. Pure; None when there is no check."""
    if check is None:
        return None
    bridge, river = check["bridge_length_m"], check["river_width_m"]
    span = max(bridge, river) * 1.4
    river_left = (span - river) / 2
    deck_left = river_left - check["west_end_over_land_m"]
    deck_right = river_left + river + check["east_end_over_land_m"]
    pct = lambda v: round(min(100.0, max(0.0, v / span * 100)), 2)  # noqa: E731
    return dict(river_left=pct(river_left), river_width=pct(river), deck_left=pct(deck_left),
                deck_width=pct(deck_right - deck_left), ok=bool(check["reaches_both_banks"]),
                bridge_m=round(bridge, 1), river_m=round(river, 1))


def record_timeline(sess, revision, job, result):
    """Store one playtest per revision for the Studio timeline (the latest test of a revision wins)."""
    p = sess.path("timeline.json"); items = json.loads(p.read_text(encoding="utf-8")) if p.exists() else []
    items = [x for x in items if x["revision"] != revision]
    items.append(dict(revision=revision, job=job, summary=result.get("summary", []), metadata=dict(seed=result["metadata"].get("seed", 0))))
    items[-1]["obstacles"] = dict(metadata={"scene_sha256": result["metadata"].get("scene_sha256")},
                                  route=result.get("route", {}),
                                  results=[{"stalled_at": r["stalled_at"]} for r in result.get("results", []) if r.get("stalled_at")])
    p.write_text(json.dumps(sorted(items, key=lambda x: x["revision"]), indent=2), encoding="utf-8")
    return items


def timeline(sess, lang="en"):
    """[{revision, badge, cls, job}] for r1..rN of the session world; revisions without a playtest say so."""
    p = sess.path("timeline.json"); items = {x["revision"]: x for x in (json.loads(p.read_text(encoding="utf-8")) if p.exists() else [])}
    name = world_name(sess)
    n = STORE.revision(name) if name in STORE.list() else 0
    out = []
    for r in range(1, n + 1):
        if r in items:
            text, cls = playtest_badge(items[r], lang)
            out.append(dict(revision=f"r{r}", badge=text, cls=cls, job=items[r]["job"]))
        else:
            out.append(dict(revision=f"r{r}", badge="test yok" if lang == "tr" else "not tested", cls="none", job=""))
    return out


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
def _drawing_reference(sess, revision):
    for path in sorted(sess.dir.glob("drawing_reference_*.json"), reverse=True):
        if int(path.stem.rsplit("_", 1)[1]) <= revision:
            return json.loads(path.read_text(encoding="utf-8"))
    return dict(scene=STORE.base(world_name(sess), revision), drawing="drawing.png")


def world_drawing(sess, revision):
    if world_name(sess) in STORE.list():
        return sess.path(_drawing_reference(sess, revision)["drawing"])
    return sess.path("drawing.png")


def transform_entity(sess, entity_id, geometry, expected_revision):
    world = world_name(sess)
    scene = STORE.effective(world)
    entity = next((e for e in scene["entities"] if e["id"] == entity_id), None)
    if not entity or entity["type"] not in YAW_TYPES:
        raise DrawingError("Select a point object such as a house, tent or stall")
    fields = {"center_m": [float(geometry["x"]), float(geometry["y"]), entity["center_m"][2]]}
    if "yaw" in geometry:
        fields["yaw_deg"] = float(geometry["yaw"])
        fields["size_m"] = [float(geometry[key]) for key in ("length", "width", "height")]
    return apply_ops(sess, [dict(op="update", id=entity_id, set=fields)], expected_revision=expected_revision,
                     origin='studio_transform')


def undo_revision(sess, expected_revision, target_revision):
    world = world_name(sess)
    reference = _drawing_reference(sess, target_revision)
    result = STORE.revert(world, target_revision, expected_revision)
    new_revision = result["revision"]
    write_json(sess.path(f"drawing_reference_{new_revision:04d}.json"), reference)
    result["crossing_checks_after"] = _save_world_crossing_checks(sess, world)
    sess.log("revision", f"r{target_revision} geri yüklendi → r{new_revision}")
    return dict(result, new_revision=new_revision)


def plan_revision(sess, img_path, world_m, mode):
    sub = Session(f"{sess.id}_rev"); p, _ = load_drawing(sub, img_path)
    new = interpret(sub, p, world_m, mode)
    return plan_interpreted_revision(sess, sub, new)


def protect_drawn_geometry(ops, history, reference, current):
    """Make conflicts with a versioned hand edit explicit when the paper is redrawn."""
    baseline = {e['id']: e for e in reference['entities']}
    effective = {e['id']: e for e in current['entities']}
    active = []
    restored_revision = current['scene_revision']
    for entry in reversed(history):
        if entry['revision'] > restored_revision:
            continue
        if entry['source'].startswith('revert_world:'):
            restored_revision = int(entry['source'].split(':', 1)[1])
        elif entry['source'] in ('editor_transform', 'studio_transform'):
            active.append(entry)
    remembered = {}
    for entry in reversed(active):
        for edit in entry['operations']:
            remembered.setdefault(edit['id'], {}).update(edit['set'])
    protected = {eid: {key: value for key, value in fields.items()
                       if effective[eid].get(key) == value and baseline[eid].get(key) != value}
                 for eid, fields in remembered.items() if eid in baseline and eid in effective}
    kept_ops, conflicts = [], []
    for op in ops:
        fields = protected.get(op.get('id'), {})
        if fields and op['op'] == 'delete':
            conflicts.append(dict(entity=op['id'], property='*', user_value=fields, patch_value='deleted'))
            continue
        if fields and op['op'] == 'update':
            changes = dict(op['set'])
            unset = list(op.get('unset', []))
            for key, value in fields.items():
                if key in changes and changes[key] != value:
                    conflicts.append(dict(entity=op['id'], property=key, user_value=value, patch_value=changes.pop(key)))
                elif key in unset:
                    unset.remove(key)
                    conflicts.append(dict(entity=op['id'], property=key, user_value=value, patch_value=None))
            if changes or unset:
                kept_ops.append(dict(op='update', id=op['id'], set=changes, **({'unset': unset} if unset else {})))
            continue
        kept_ops.append(op)
    return kept_ops, conflicts, {eid: {key: 'manual transform' for key in fields} for eid, fields in protected.items() if fields}


def plan_interpreted_revision(sess, sub, new):
    world = world_name(sess)
    current = STORE.effective(world)
    revision = current["scene_revision"]
    old = _drawing_reference(sess, revision)["scene"]
    old = {**old, 'entities': [e for e in old['entities'] if e['type'] not in GAMEPLAY_SYMBOLS]}
    new = retain_type_corrections(old, new)
    saved_route = sess.path('manual_route.json')
    if saved_route.is_file() and current.get('route_m') == json.loads(saved_route.read_text(encoding='utf-8')):
        try:
            validate_route(new.get('route_m', []), new)
        except ToolError:
            new = {**new, 'route_m': current['route_m']}
    ids = {e["id"] for e in current["entities"]}
    ops, matches = diff(old, new, reserved_ids=ids)
    retained_ops, geometry_conflicts, transformed = protect_drawn_geometry(ops, STORE.history(world), old, current)
    preserved = STORE.inspect(world)['user_override_sources']
    for entity, fields in transformed.items():
        preserved.setdefault(entity, {}).update(fields)
    prev = STORE.patch(world, revision, ops, "preview") if ops else dict(updated=[], created=[], deleted=[])
    prior = {e["id"]: dict(e) for e in old["entities"]}
    next_reference = dict(old)
    for op in ops:
        if op["op"] == "world":
            next_reference.update(op["set"])
        elif op["op"] == "delete":
            prior.pop(op["id"], None)
        elif op["op"] == "add":
            prior[op["entity"]["id"]] = op["entity"]
        else:
            entity = prior[op["id"]]
            entity.update(op["set"])
            for field in op.get("unset", []):
                entity.pop(field, None)
    next_reference["entities"] = list(prior.values())
    finite = lambda m: {**m, "margin": None if math.isinf(m["margin"]) else m["margin"]}  # strict JSON: no Infinity
    matches = [finite(m) for m in matches]
    ambiguous = [m for m in matches if m["ambiguous"]]  # R-14: the user confirms these identities
    reshaped = [m for m in matches if m.get("shape_change")]  # R-12/R-13: straight <-> curved river, outline added/removed
    if ambiguous or reshaped:  # R-19a: the derived interpretation marks them too
        by_id = {e["id"]: e for e in new["entities"]}
        for m in ambiguous:
            add_reason(by_id[m["new_extraction_id"]], "ambiguous identity match with the previous revision (R-14)")
        for m in reshaped:
            add_reason(by_id[m["new_extraction_id"]], f"shape changed since the previous revision: {m['shape_change']} (R-12/R-13)")
        sub.path("scene.json").write_text(json.dumps(new, indent=2, ensure_ascii=False), encoding="utf-8")
    drawing_name = f"revision_candidate_r{revision}.png"
    shutil.copyfile(sub.path("drawing.png"), sess.path(drawing_name))
    write_json(sess.path("revision_plan.json"), dict(ops=ops, matches=matches, ambiguous=ambiguous, reshaped=reshaped,
               expected=revision, conflicts=prev.get("conflicts", []) + geometry_conflicts, preserved=preserved,
               geometry_conflicts=geometry_conflicts, retained_ops=retained_ops,
               water_pending=bool(new.get("water_needs_confirmation")),
               reference=dict(scene=next_reference, drawing=drawing_name)))
    updated_ids = {o["id"] for o in ops if o["op"] == "update"} | {o["entity"]["id"] for o in ops if o["op"] == "add"}
    deleted_ids = {o["id"] for o in ops if o["op"] == "delete"}
    route_changed = any(o["op"] == "world" and "route_m" in o["set"] for o in ops)
    marked = {**new, "entities": [e for e in next_reference["entities"] if e["id"] in updated_ids]
              + [e for e in old["entities"] if e["id"] in deleted_ids],
              "route_m": new.get("route_m", []) if route_changed else []}
    overlay(cv2.imread(str(sub.path("drawing.png"))), marked, sess.path("revision_overlay.png"))
    amb = f"; belirsiz eşleşme: {', '.join(m['new_extraction_id'] + '→' + m['old_id'] for m in ambiguous)}" if ambiguous else ""
    sess.log("revision", f"İkinci çizim karşılaştırıldı: {len(ops)} değişiklik{amb}", ops=ops, ambiguous=ambiguous)
    return ops, prev


def revision_plan(sess):
    p = sess.path("revision_plan.json")
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else None


def confirm_revision_water(sess, river_geometry):
    sub = Session(f"{sess.id}_rev")
    confirm_water(sub, river_geometry)
    return plan_interpreted_revision(sess, sub, _scene(sub))


def apply_revision(sess, on_conflict="fail"):
    plan = json.loads(sess.path("revision_plan.json").read_text(encoding="utf-8"))
    if plan.get("water_pending"):
        raise DrawingError("Confirm the river before applying the drawing revision")
    if plan.get('geometry_conflicts') and on_conflict == 'fail':
        raise DrawingError('Choose whether to keep the manual transform or use the new drawing.')
    ops = plan.get('retained_ops', plan['ops']) if on_conflict == 'keep_user' else plan['ops']
    if not ops:  # the same world drawn again (e.g. R-20: an extension kept as a user choice): nothing to patch
        sess.log("revision", f"Yama gerekmedi: çizimde değişiklik yok, r{plan['expected']} ve seçimlerin aynen kaldı")
        return dict(applied=False, no_change=True, new_revision=plan["expected"], conflicts=[],
                    reason="No changes: both drawings describe the same world.")
    r = STORE.patch(world_name(sess), plan["expected"], ops, "apply", on_conflict)
    if r["applied"]:
        if "reference" in plan:
            write_json(sess.path(f"drawing_reference_{r['new_revision']:04d}.json"), plan["reference"])
        r["crossing_checks_after"] = _save_world_crossing_checks(sess, world_name(sess))
    sess.log("revision", f"Yama {'uygulandı' if r['applied'] else 'uygulanmadı'} → r{r.get('new_revision')}", result={k: r.get(k) for k in ("applied", "reason", "conflicts")})
    return r


def suggest_bridge_fix(sess):
    w = STORE.inspect(world_name(sess))
    for c in w["bridge_checks"]:
        if c["proposed_length_m"] is None:  # deck not across the river: no length fixes it
            continue
        b = next(e for e in w["entities"] if e["id"] == c["bridge"])
        # R-20 rule: min_length_to_reach_both_banks_m + 2 x bank_margin_m (1.0 m)
        return [dict(op="update", id=b["id"], set=dict(size_m=[c["proposed_length_m"], *b["size_m"][1:]]))], c
    return [], None


def obstacle_repairs(sess, scene):
    path = sess.path("timeline.json")
    if not path.exists():
        return []
    entries = json.loads(path.read_text(encoding="utf-8"))
    record = next((e.get("obstacles") for e in entries if e["revision"] == scene["scene_revision"]), None)
    return rock_repairs(scene, record) if record and record["results"] else []


def preview_crossing_repairs(sess):
    world = world_name(sess)
    scene = STORE.effective(world)
    revision = scene["scene_revision"]
    drawing = cv2.imread(str(world_drawing(sess, revision)))
    options = []
    for i, choice in enumerate([*crossing_repairs(scene), *obstacle_repairs(sess, scene)]):
        candidate = choice.pop("scene")
        preview = STORE.patch(world, revision, choice["operations"], "preview")
        if preview.get("reason"):
            continue
        entity_id = choice.get("bridge") or choice["entity"]
        path = sess.path(f"crossing_r{revision}_{i}.png")
        before = sess.path(f"crossing_r{revision}_{i}_before.png")
        overlay(drawing, scene, before, entity_id, stall=choice.get("marker"))
        overlay(drawing, candidate, path, entity_id)
        options.append(dict(**choice, preview=path.name, original=before.name,
                            bridge_length_m=next((e["size_m"][0] for e in candidate["entities"] if e["id"] == choice.get("bridge")), None)))
    write_json(sess.path("crossing_repair_plan.json"),
               dict(revision=revision, scene_sha256=scene_sha256(scene), options=options))
    return options


def apply_crossing_repair(sess, kind):
    path = sess.path("crossing_repair_plan.json")
    if not path.is_file():
        raise ToolError("Open a route repair preview first")
    plan = json.loads(path.read_text(encoding="utf-8"))
    choice = next((option for option in plan["options"] if option["kind"] == kind), None)
    if choice is None:
        raise ToolError("Select a proposed repair first")
    world = world_name(sess)
    if scene_sha256(STORE.effective(world)) != plan["scene_sha256"]:
        raise ToolError("World changed. Open a fresh route repair preview.")
    return apply_ops(sess, choice["operations"], expected_revision=plan["revision"])


def mcp_fix_call(sess, ops):
    """The same fix as a sketch-world MCP call, for the Kiro agent to run (the Studio cannot drive the agent)."""
    return (f"apply_scene_patch(world=\"{world_name(sess)}\", expected_revision={STORE.revision(world_name(sess))}, "
            f"operations={json.dumps(ops)}, mode=\"preview\")")


def apply_ops(sess, ops, *, expected_revision=None, origin='apply_scene_patch'):
    world = world_name(sess)
    rev = STORE.revision(world) if expected_revision is None else expected_revision
    r = STORE.patch(world, rev, ops, "apply", origin=origin)
    if r["applied"]:
        r["crossing_checks_after"] = _save_world_crossing_checks(sess, world)
    sess.log("patch", f"Düzeltme {'uygulandı' if r['applied'] else 'uygulanmadı'} → r{r.get('new_revision')}", ops=ops)
    return r


def manual_edit(sess, entity_id, value):
    r = STORE.record_manual_edit(world_name(sess), entity_id, "material_type", value)
    sess.log("manual", f"Elle düzenleme: {entity_id} malzeme = {value} (yamalarda korunur)")
    return r
