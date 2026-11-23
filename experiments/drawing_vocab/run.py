"""R-19a end to end: richer legend vocabulary + human-in-the-loop flags on a code-drawn synthetic drawing.

    python experiments/drawing_vocab/make_drawing.py   # input + truth (run first)
    python experiments/drawing_vocab/run.py models     # SAM 3.1 + gemma4:12b runs (hybrid, legend read, legend SAM), then ollama stop
    python experiments/drawing_vocab/run.py derive     # code only: interpretation.checked.json + measure.json + overlay.png from the raw outputs
    python experiments/drawing_vocab/run.py report     # RESULTS.html (Turkish, images embedded)

Raw model outputs stay untouched in artifacts/hybrid/, artifacts/legend/legend.gemma.json and artifacts/legend_sam/.
Derived files: artifacts/legend/legend.checked.json, artifacts/interpretation.checked.json, artifacts/scene_base.checked.json.
"""
import base64
import html
import json
import math
import subprocess
import sys
import time
from pathlib import Path

import cv2
import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
A = HERE / "artifacts"
for p in ("apps/sketch_to_world", "scripts"):
    sys.path.insert(0, str(ROOT / p))
from extract import entities_from_masks, extract, region_outline, scene_schema, bbox  # noqa: E402
from legend import (GEMMA, LEGEND_OPTIONS, CONTRACT_TYPES, NEW_TYPES, REGION_TYPES, assign_symbols, confirmation_reasons, flag,  # noqa: E402
                    legend_frame, map_label, read_legend)
from kiro_checks import validate_scene  # noqa: E402

SAM_PY = Path(r"D:\sketchworld_models\sam3-env\Scripts\python.exe")
IMG = A / "drawing_vocab.png"
LABEL = "code-drawn synthetic image (not a hand drawing or photo)"


def jload(p):
    return json.loads(Path(p).read_text(encoding="utf-8"))


def jsave(p, d):
    Path(p).parent.mkdir(parents=True, exist_ok=True)
    Path(p).write_text(json.dumps(d, indent=2, ensure_ascii=False), encoding="utf-8")


def load_masks(folder):
    masks = {}
    for f in sorted(Path(folder).glob("final_*.png")):
        masks.setdefault(f.stem.split("_")[1], []).append((f.name, (cv2.imread(str(f), 0) > 127).astype(np.uint8) * 255))
    return masks


# ---------- models ----------
def cmd_models():
    for d in ("hybrid", "legend", "legend_sam"):
        if (A / d).exists():
            sys.exit(f"artifacts/{d} exists; raw model output is never overwritten")
    run = {}
    t = time.perf_counter()
    p = subprocess.run([str(SAM_PY), "-u", str(ROOT / "apps/sketch_to_world/hybrid.py"), str(IMG), str(A / "hybrid")],
                       capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=1500, cwd=str(ROOT))
    (A / "hybrid.stdout.log").write_text(p.stdout + "\n--- stderr ---\n" + p.stderr, encoding="utf-8")
    run["hybrid"] = dict(returncode=p.returncode, wall_s=round(time.perf_counter() - t, 1))
    if p.returncode:
        jsave(A / "run_info.json", run); sys.exit("hybrid failed; see artifacts/hybrid.stdout.log")
    t = time.perf_counter()
    leg = read_legend(IMG, A / "legend")
    run["legend_read"] = dict(wall_s=round(time.perf_counter() - t, 2), model=GEMMA, options=LEGEND_OPTIONS)
    derive_legend(leg)
    t = time.perf_counter()
    p = subprocess.run([str(SAM_PY), "-u", str(ROOT / "apps/sketch_to_world/legend_sam.py"), str(IMG), str(A / "legend/legend.checked.json"), str(A / "legend_sam")],
                       capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=1500, cwd=str(ROOT))
    (A / "legend_sam.stdout.log").write_text(p.stdout + "\n--- stderr ---\n" + p.stderr, encoding="utf-8")
    run["legend_sam"] = dict(returncode=p.returncode, wall_s=round(time.perf_counter() - t, 1))
    stop = subprocess.run(["ollama", "stop", GEMMA], capture_output=True, text=True)
    run["ollama_stop_returncode"] = stop.returncode
    run["ollama_ps_after"] = subprocess.run(["ollama", "ps"], capture_output=True, text=True).stdout.strip()
    run["models"] = dict(segmentation="SAM 3.1 (checkpoint ref D:/sketchworld_models/sam31_checkpoint.json, confidence 0.5)",
                         language=f"{GEMMA} via Ollama, think=False, temperature 0, seed 42 (hybrid verify num_ctx 12288; legend read num_ctx 8192)")
    run["input"] = LABEL; run["runs"] = 1
    jsave(A / "run_info.json", run)
    print(json.dumps(run, indent=2, ensure_ascii=False))


def cmd_legend_sam():
    """Run 2 of the legend SAM step only (no Gemma call): re-derive legend.checked.json from the raw legend read, then SAM."""
    if (A / "legend_sam").exists():
        sys.exit("artifacts/legend_sam exists; not overwriting")
    derive_legend()
    t = time.perf_counter()
    p = subprocess.run([str(SAM_PY), "-u", str(ROOT / "apps/sketch_to_world/legend_sam.py"), str(IMG), str(A / "legend/legend.checked.json"), str(A / "legend_sam")],
                       capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=1500, cwd=str(ROOT))
    (A / "legend_sam.stdout.log").write_text(p.stdout + "\n--- stderr ---\n" + p.stderr, encoding="utf-8")
    run = jload(A / "run_info.json")
    run["legend_sam_run1"] = run.pop("legend_sam", None)
    run["legend_sam"] = dict(returncode=p.returncode, wall_s=round(time.perf_counter() - t, 1), run=2,
                             change="legend frame snapped to the drawn border; symbols paired with Gemma's entries by legend layout (assign_symbols)")
    jsave(A / "run_info.json", run)
    print(p.stdout[-500:])


def derive_legend(leg=None):
    """legend.gemma.json (raw) -> legend.checked.json: grid boxes -> px, label mapping, symbol box snapped by CV."""
    raw = jload(A / "legend/legend.gemma.json")
    leg = leg if leg is not None else json.loads(raw["content"])
    img = cv2.imread(str(IMG)); h, w = img.shape[:2]
    g2p = lambda b: [b[0] / 1000 * w, b[1] / 1000 * h, b[2] / 1000 * w, b[3] / 1000 * h]
    ok = lambda b: isinstance(b, list) and len(b) == 4 and all(isinstance(v, (int, float)) for v in b)
    lb, lb_how = legend_frame(img, g2p(leg["legend_bbox"])) if ok(leg.get("legend_bbox")) else (None, "no legend box")
    entries = [dict(label=e["label"], gemma_symbol_bbox_grid=e.get("symbol_bbox"), map=map_label(e["label"]))
               for e in leg.get("entries", []) if isinstance(e, dict) and isinstance(e.get("label"), str)]
    with_box = [r for r in entries if ok(r["gemma_symbol_bbox_grid"])]
    if lb and with_box:
        for r, (b, how) in zip(with_box, assign_symbols(img, lb, [g2p(r["gemma_symbol_bbox_grid"]) for r in with_box])):
            r["symbol_box_px"], r["symbol_box_how"] = b, how
    # Run 1 (artifacts/run1/) used refine_symbol_box per entry inside Gemma's own legend box; several entries snapped to the same symbol.
    out = dict(source="derived from legend.gemma.json (raw, not edited)", method="run 2: legend_frame + assign_symbols",
               legend_bbox_px=[round(v, 1) for v in lb] if lb else None, legend_bbox_how=lb_how, entries=entries,
               questions=[dict(label=r["label"], status=r["map"]["status"], question=r["map"]["question"], options=r["map"].get("options", r["map"]["candidates"]))
                          for r in entries if r["map"]["status"] != "mapped"])
    jsave(A / "legend/legend.checked.json", out)
    return out


# ---------- derive ----------
def ent_box_px(e, sx, sy):
    c, s = e["center_m"], e["size_m"]
    return [(c[0] - s[0] / 2) / sx, (c[1] - s[1] / 2) / sy, (c[0] + s[0] / 2) / sx, (c[1] + s[1] / 2) / sy]


def box_iou(a, b):
    ix = max(0.0, min(a[2], b[2]) - max(a[0], b[0])); iy = max(0.0, min(a[3], b[3]) - max(a[1], b[1]))
    u = (a[2] - a[0]) * (a[3] - a[1]) + (b[2] - b[0]) * (b[3] - b[1]) - ix * iy
    return ix * iy / u if u > 0 else 0.0


def footprint(e, shape, world):
    sx, sy = world[0] / shape[1], world[1] / shape[0]; m = np.zeros(shape, np.uint8)
    if e.get("outline_m"):
        cv2.fillPoly(m, [np.round(np.array([[x / sx, y / sy] for x, y in e["outline_m"]])).astype(np.int32)], 255)
    else:
        c, s = e["center_m"], e["size_m"]; cv2.ellipse(m, ((c[0] / sx, c[1] / sy), (s[0] / sx, s[1] / sy), 0), 255, -1)
    return m > 0


def cmd_derive():
    truth = jload(A / "truth.json"); world = truth["world_size_m"]
    img = cv2.imread(str(IMG)); h, w = img.shape[:2]; sx, sy = world[0] / w, world[1] / h
    leg = derive_legend()
    srcs = jload(A / "hybrid/final_sources.json") if (A / "hybrid/final_sources.json").exists() else {}
    hm = load_masks(A / "hybrid")
    masks = {t: [m for _, m in v] for t, v in hm.items()}
    sources = {t: [srcs.get(n) for n, _ in v] for t, v in hm.items()}
    base = entities_from_masks(masks, world, img.shape, sources)
    _, route, _ = extract(img, world)
    for e in base:
        e["origin"] = "hybrid (SAM 3.1 + Gemma verify)"
    # new-type proposals from the legend SAM step
    label_of = {r["map"]["type"]: r["map"] for r in leg["entries"] if r["map"]["status"] == "mapped"}
    # New-type proposals. (1) hybrid masks that Gemma typed with a word outside the contract (it learns symbols from the legend),
    # mapped through the same synonym table; (2) the legend SAM step (text prompt + legend symbol as exemplar).
    raw = []
    for typ, items in hm.items():
        if typ in CONTRACT_TYPES or typ == "tree":
            continue
        mp = map_label(typ)
        for name, mk in items:
            raw.append((mp["type"] if mp["status"] == "mapped" else "unknown", mk, f"hybrid/{name}", "hybrid: Gemma 'missing' box -> SAM 3.1 box prompt", mp))
    for typ, items in load_masks(A / "legend_sam").items():
        for name, mk in items:
            raw.append((typ, mk, f"legend_sam/{name}", "legend symbol -> SAM 3.1 (text + exemplar)", label_of.get(typ)))
    kept = []
    for typ, mk, name, origin, mp in raw:
        j = next((i for i, q in enumerate(kept) if q[0] == typ and ((q[1] > 0) & (mk > 0)).sum() > .5 * ((q[1] > 0) | (mk > 0)).sum()), None)
        if j is None:
            kept.append([typ, mk, [name], [origin], mp])
        else:
            kept[j][2].append(name); kept[j][3].append(origin)
    props, count = [], {}
    for typ, mk, names, origins, mp in sorted(kept, key=lambda q: (q[0], bbox(q[1])[0])):
        x0, y0, x1, y1 = bbox(mk); count[typ] = count.get(typ, 0) + 1
        e = dict(id=f"{typ}_{count[typ]}", type=typ, center_m=[round((x0 + x1) / 2 * sx, 3), round((y0 + y1) / 2 * sy, 3), 0.0],
                 size_m=[round((x1 - x0) * sx, 3), round((y1 - y0) * sy, 3), 0.0], origin=" + ".join(dict.fromkeys(origins)),
                 provenance=dict(geometry=f"SAM 3.1 mask bbox ({', '.join(names)})", label=(mp or {}).get("label")), mask_area_px=int(mk.sum() // 255))
        if typ in REGION_TYPES:
            ol = region_outline(mk, sx, sy)
            if ol:
                e["outline_m"] = ol
        e["_label"] = mp
        props.append(e)
    # type conflicts: a proposal and a hybrid entity on the same spot
    conflicts = []
    for p in props:
        pb = ent_box_px(p, sx, sy)
        for b in base:
            if b["type"] in ("terrain", "river"):
                continue
            o = box_iou(pb, ent_box_px(b, sx, sy))
            if o > 0.3:
                conflicts.append((p, b, round(o, 3)))
    for p in props:
        r = confirmation_reasons(p, p["mask_area_px"], w * h, label=p.pop("_label"),
                                 conflict="; ".join(f"overlaps {b['type']} {b['id']} from the hybrid step (box IoU {o}): which is it?" for q, b, o in conflicts if q is p) or None)
        flag(p, r)
    for q, b, o in conflicts:
        flag(b, [x for x in b["confirmation_reason"].split("; ") if x] + [f"overlaps legend symbol {q['type']} {q['id']} (box IoU {o}): which is it?"])
    scene = dict(schema_version=scene_schema(base), scene_revision=1, base_revision=0, units="meters", world_size_m=world,
                 scale_source="user (declared for the code-drawn input)", original_prompt="", source_image=dict(file="drawing_vocab.png", kind=LABEL),
                 description="Hybrid base entities (contract v3 types only); new legend types are proposals in interpretation.checked.json",
                 entities=base, route_m=route)
    err = validate_scene(scene)
    jsave(A / "scene_base.checked.json", scene)
    interp = dict(input=LABEL, contract_check_of_base_scene=err or "valid", entities=base + props,
                  flagged=[dict(id=e["id"], type=e["type"], origin=e["origin"], reason=e["confirmation_reason"]) for e in base + props if e["needs_confirmation"]],
                  questions=leg["questions"], legend=[dict(label=r["label"], **{k: r["map"][k] for k in ("status", "type", "candidates")},
                                                           symbol_box_px=r.get("symbol_box_px"), symbol_box_how=r.get("symbol_box_how")) for r in leg["entries"]])
    jsave(A / "interpretation.checked.json", interp)
    # measurement against truth
    allents = base + props
    rows = []
    for t in truth["objects"]:
        tb = [t["bbox_m"][0] / sx, t["bbox_m"][1] / sy, t["bbox_m"][2] / sx, t["bbox_m"][3] / sy]
        tc = ((t["bbox_m"][0] + t["bbox_m"][2]) / 2, (t["bbox_m"][1] + t["bbox_m"][3]) / 2)
        same = [e for e in allents if e["type"] == t["type"] or (e["type"] == "unknown" and e["provenance"].get("label") == t.get("label"))]
        best = max(same, key=lambda e: box_iou(tb, ent_box_px(e, sx, sy)), default=None)
        row = dict(type=t["type"], truth_bbox_m=t["bbox_m"])
        if best is not None and box_iou(tb, ent_box_px(best, sx, sy)) > 0.1:
            row.update(found=best["id"], origin=best["origin"], box_iou=round(box_iou(tb, ent_box_px(best, sx, sy)), 3),
                       center_error_m=round(math.dist(tc, best["center_m"][:2]), 3), needs_confirmation=best["needs_confirmation"],
                       reason=best["confirmation_reason"])
            if t.get("mask"):
                tm = cv2.imread(str(A / t["mask"]), 0) > 127
                fp = footprint(best, tm.shape, world)
                row["region_iou"] = round(float((tm & fp).sum()) / max(int((tm | fp).sum()), 1), 3)
        else:
            other = max(allents, key=lambda e: box_iou(tb, ent_box_px(e, sx, sy)) if e["type"] not in ("terrain",) else -1)
            o = box_iou(tb, ent_box_px(other, sx, sy))
            row.update(found=None, overlapping_entity=(f"{other['id']} ({other['type']}, box IoU {round(o, 3)})" if o > 0.1 else None))
        rows.append(row)
    matched_ids = {r["found"] for r in rows if r.get("found")}
    extra = [dict(id=e["id"], type=e["type"], origin=e["origin"], needs_confirmation=e["needs_confirmation"]) for e in allents
             if e["type"] != "terrain" and e["id"] not in matched_ids]
    found = [r for r in rows if r.get("found")]
    new_rows = [r for r in rows if r["type"] in NEW_TYPES]
    summary = dict(truth_objects=len(rows), found_same_type=len(found), new_type_objects=len(new_rows),
                   new_type_found=sum(1 for r in new_rows if r.get("found")),
                   mean_box_iou_found=round(float(np.mean([r["box_iou"] for r in found])), 3) if found else None,
                   mean_center_error_m_found=round(float(np.mean([r["center_error_m"] for r in found])), 3) if found else None,
                   flagged=len(interp["flagged"]), questions=len(interp["questions"]), unmatched_predictions=len(extra),
                   predictions_by_origin={o: dict(total=sum(1 for e in allents if e["origin"] == o and e["type"] != "terrain"),
                                                  matched_truth=sum(1 for e in allents if e["origin"] == o and e["id"] in matched_ids))
                                          for o in sorted({e["origin"] for e in allents})})
    jsave(A / "measure.json", dict(input=LABEL, runs=1, summary=summary, per_object=rows, unmatched_predictions=extra,
                                   shrine_label=next((dict(status=r["map"]["status"], question=r["map"]["question"]) for r in leg["entries"]
                                                      if r["label"].strip().lower() == "shrine"), "not read by Gemma")))
    draw_overlay(img, allents, route, world, A / "overlay.png")
    print(json.dumps(summary, indent=2))


def draw_overlay(img, ents, route, world, out):
    ov = img.copy(); sx, sy = world[0] / img.shape[1], world[1] / img.shape[0]
    for e in ents:
        if e["type"] == "terrain":
            continue
        col = (0, 0, 230) if e["needs_confirmation"] else (0, 160, 0)
        if e.get("outline_m"):
            cv2.polylines(ov, [np.array([[int(x / sx), int(y / sy)] for x, y in e["outline_m"]])], True, col, 2)
        else:
            b = ent_box_px(e, sx, sy); cv2.rectangle(ov, (int(b[0]), int(b[1])), (int(b[2]), int(b[3])), col, 2)
        c = (int(e["center_m"][0] / sx) - 30, int((e["center_m"][1] - e["size_m"][1] / 2) / sy) - 4)
        txt = e["id"] + (" ?" if e["needs_confirmation"] else "")
        cv2.putText(ov, txt, c, cv2.FONT_HERSHEY_SIMPLEX, .45, (255, 255, 255), 3, cv2.LINE_AA); cv2.putText(ov, txt, c, cv2.FONT_HERSHEY_SIMPLEX, .45, col, 1, cv2.LINE_AA)
    cv2.imwrite(str(out), ov)


# ---------- report ----------
def img64(name):
    p = A / name
    return f'<img src="data:image/png;base64,{base64.b64encode(p.read_bytes()).decode()}" style="max-width:100%">' if p.exists() else f"<p>{name} yok</p>"


def table(rows, head):
    return ("<table><tr>" + "".join(f"<th>{html.escape(str(x))}</th>" for x in head) + "</tr>" +
            "".join("<tr>" + "".join(f"<td>{html.escape(str(x))}</td>" for x in r) + "</tr>" for r in rows) + "</table>")


def _run1_note():
    p = A / "run1/measure.json"
    if not p.exists():
        return ""
    s = jload(p)["summary"]
    return (f"<p class='note'><b>Koşu 1 (artifacts/run1/)</b>: sembol kutuları Gemma'nın kendi lejant kutusu içinde tek tek yakalandı; Gemma'nın kutuları kaymıştı ve "
            f"çadır, kamp ateşi ve kuyu aynı sembole oturdu. Sonuç: aynı türde bulunan {s['found_same_type']}/{s['truth_objects']}, yeni türde {s['new_type_found']}/{s['new_type_objects']}, "
            f"eşleşmeyen tahmin {s['unmatched_predictions']}. <b>Koşu 2</b> (bu sayfa) koşu 1'e bakıldıktan sonra yapılan iki değişiklikle aynı görüntüde çalıştı: lejant kutusu çizili çerçeveye "
            f"oturtuldu ve semboller Gemma'nın yerleşimine göre bire bir eşlendi (Gemma tekrar çağrılmadı, yalnız SAM adımı yeniden koştu); hibrit adımda Gemma'nın yeni tür adıyla "
            f"verdiği maskeler de öneri olarak eklendi. Aynı görüntü olduğu için koşu 2 bağımsız bir test değildir.</p>")


def cmd_report():
    M, R, I = jload(A / "measure.json"), jload(A / "run_info.json"), jload(A / "interpretation.checked.json")
    s = M["summary"]
    obj = [[r["type"], r.get("found") or "—", r.get("origin", r.get("overlapping_entity") or ""), r.get("box_iou", ""), r.get("region_iou", ""),
            r.get("center_error_m", ""), "evet" if r.get("needs_confirmation") else ("hayır" if r.get("found") else ""), r.get("reason", "")] for r in M["per_object"]]
    css = ("body{font-family:Segoe UI,Arial,sans-serif;max-width:1200px;margin:24px auto;padding:0 16px;color:#222}"
           "table{border-collapse:collapse;margin:8px 0 18px}td,th{border:1px solid #bbb;padding:4px 7px;font-size:13px}th{background:#eef}"
           ".g{display:grid;grid-template-columns:1fr 1fr;gap:12px}.note{background:#fff6dd;border-left:4px solid #e0a800;padding:8px 12px}")
    body = f"""<h1>Zengin lejant sözlüğü + insan onayı (R-19a)</h1>
<p class="note"><b>Girdi kodla çizilmiş sentetik bir görüntüdür</b> (insan çizimi ya da fotoğraf değildir); gerçek konumlar <code>truth.json</code>'da.
1 çalıştırma. Modeller: {html.escape(json.dumps(R.get("models"), ensure_ascii=False))}. Süreler: hibrit {R["hybrid"]["wall_s"]} s, lejant okuma
{R["legend_read"]["wall_s"]} s, lejant SAM {R["legend_sam"]["wall_s"]} s. Sonra <code>ollama stop</code>; ollama ps: <code>{html.escape(R.get("ollama_ps_after", ""))}</code>.</p>
<div class="g"><div>{img64("drawing_vocab.png")}<p>Girdi</p></div><div>{img64("overlay.png")}<p>Yorum: yeşil = güvenilir, kırmızı + "?" = kullanıcı onayı istiyor</p></div></div>
<h2>Özet</h2><p>Gerçek nesne {s["truth_objects"]}, aynı türde bulunan {s["found_same_type"]}; yeni türde nesne {s["new_type_objects"]}, bulunan {s["new_type_found"]};
bulunanlarda ortalama kutu IoU {s["mean_box_iou_found"]}, ortalama merkez hatası {s["mean_center_error_m_found"]} m; onay isteyen {s["flagged"]}, soru {s["questions"]},
eşleşmeyen tahmin {s["unmatched_predictions"]}.</p>
{_run1_note()}
<h2>Lejant okuma ve eşleme</h2>{table([[l["label"], l["status"], l["type"] or "", ", ".join(l["candidates"]), l.get("symbol_box_how") or ""] for l in I["legend"]],
                                     ["etiket (Gemma)", "durum", "tür (kod)", "adaylar", "sembol kutusu"])}
<h2>Kullanıcıya sorular</h2>{table([[q["label"], q["status"], q["question"]] for q in I["questions"]], ["etiket", "durum", "soru"])}
<h2>Nesne başına ölçüm</h2>{table(obj, ["gerçek tür", "bulunan", "kaynak / örtüşen", "kutu IoU", "bölge IoU", "merkez hatası m", "onay?", "neden"])}
<h2>Onay isteyenler</h2>{table([[f["id"], f["type"], f["origin"], f["reason"]] for f in I["flagged"]], ["id", "tür", "kaynak", "neden"])}
<h2>Eşleşmeyen tahminler</h2>{table([[x["id"], x["type"], x["origin"], x["needs_confirmation"]] for x in M["unmatched_predictions"]], ["id", "tür", "kaynak", "onay?"])}
<h2>Sınırlar</h2><ul><li>Yeni türler (değirmen, çadır, ...) henüz sahne sözleşmesinde yok (R-19b, FEAT-003); burada yalnız öneri olarak çıkıyor, Unreal'da kurulmuyor.</li>
<li>SAM'in lejant sembolünü örnek (exemplar) alan sorgusu çok sayıda yanlış pozitif verdi (özellikle kamp ateşi); hassasiyet düşük, tümü onay istiyor.</li>
<li>Hibrit orman = ağaç maskeleri + Gemma'nın çayıra verdiği 'forest' kutusu; tek bir dev kutu oldu ve çizili ağaç içerdiği için onay istemedi (bölünmüş bölge kuralı açık iş).
Hibrit 'lake' aslında kuyu; kuyu önerisiyle çakıştığı için ikisi de onay istiyor.</li>
<li>Tek sentetik çizim; genelleme iddiası yok. Gerçek el çizimi üzerinde ölçülmedi.</li></ul>"""
    (HERE / "RESULTS.html").write_text(f"<!doctype html><html lang='tr'><head><meta charset='utf-8'><title>R-19a sonuçları</title><style>{css}</style></head><body>{body}</body></html>",
                                       encoding="utf-8")
    print("wrote RESULTS.html")


if __name__ == "__main__":
    dict(models=cmd_models, legend_sam=cmd_legend_sam, derive=cmd_derive, report=cmd_report)[sys.argv[1]]()
