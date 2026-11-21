"""R-30 paper to world: one command from two drawings of the same map (v1, then the revised v2) to tested Unreal worlds.

  python -u experiments/paper_to_world/run.py --inbox       # your paper photos: inbox/<name>/v1.*, v2.*, info.json
  python -u experiments/paper_to_world/run.py --code-drawn  # the committed code-drawn pairs (not hand drawings or photos)

Per pair (Studio backend apps/studio/pipeline.py, Fast CV): v1 -> world r1 -> a hand-placed tree (WorldStore.place_entity)
-> real Unreal playtest (both_jump, 10 runs, seed 0) -> Unreal render r1 -> v2 -> revision diff + apply -> check the tree
is still in the effective scene and in the render fixture -> playtest -> render r2. Writes artifacts/<name>/run.json.
"""
import argparse
import hashlib
import json
import math
import shutil
import sys
import time
import traceback
from pathlib import Path

import cv2

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "apps/studio"))
import pipeline as P  # noqa: E402
from playtest import TERMINAL, start_problem  # noqa: E402

INBOX = HERE / "inbox"
ART = HERE / "artifacts"
CODE_DRAWN_LABEL = "code-drawn, not a hand drawing or photo"
IMG_EXT = (".jpg", ".jpeg", ".png", ".webp", ".bmp")
CODE_DRAWN = {  # name: (v1, v2, committed scene.json that holds the world size)
    "drawing_2": ("experiments/report_drawing_2/artifacts/drawing.png", "experiments/report_drawing_2/artifacts/drawing_b.png",
                  "experiments/report_drawing_2/artifacts/scene.json"),
    "drawing_v3": ("experiments/drawing_v3/artifacts/drawing_v3_a.png", "experiments/drawing_v3/artifacts/drawing_v3_b.png",
                   "experiments/drawing_v3/artifacts/cv_a/scene.json"),
}
TREE_RULE = ("first house by id; candidates right, left, below, above its footprint at half size + 2.5 m; first point that "
             "passes playtest.start_problem, is >= 3 m from the route and outside every other entity's box (+0.5 m)")
INSTRUCTIONS = f"""No paper photos found in {INBOX}.
Put each pair in its own folder, for example:
  {INBOX / 'my_map' / 'v1.jpg'}   first photo of the paper
  {INBOX / 'my_map' / 'v2.jpg'}   the same paper after your change (e.g. a wider river)
  {INBOX / 'my_map' / 'info.json'} {{"world_m": [100, 75], "hand_tree_m": [x, y], "real_photo": true}}
world_m is the world size you wrote on the paper (meters); it is never guessed. See inbox/README.md."""


def sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def pairs_inbox():
    folders = sorted(d for d in INBOX.iterdir() if d.is_dir()) if INBOX.is_dir() else []
    if not folders:
        sys.exit(INSTRUCTIONS)
    out = []
    for d in folders:
        v = {k: next((f for f in sorted(d.iterdir()) if f.stem.lower() == k and f.suffix.lower() in IMG_EXT), None) for k in ("v1", "v2")}
        info_p = d / "info.json"
        if not (v["v1"] and v["v2"] and info_p.is_file()):
            sys.exit(f"{d}: needs v1.<jpg|png>, v2.<jpg|png> and info.json.\n\n{INSTRUCTIONS}")
        info = json.loads(info_p.read_text(encoding="utf-8"))
        wm = info.get("world_m")
        if not (isinstance(wm, list) and len(wm) == 2 and all(isinstance(x, (int, float)) and x > 0 for x in wm)):
            sys.exit(f"{info_p}: world_m [width, height] in meters is missing; write the size you drew on the paper. "
                     "The world size is never guessed.")
        out.append(dict(name=d.name, v1=v["v1"], v2=v["v2"], world_m=[float(x) for x in wm], hand_tree_m=info.get("hand_tree_m"),
                        real_photo=info.get("real_photo") is True,
                        input_label="real paper photo (marked by the user)" if info.get("real_photo") is True
                        else "not marked as a real photo by the user"))
    return out


def pairs_code_drawn():
    out = []
    for name, (v1, v2, scene) in CODE_DRAWN.items():
        wm = json.loads((ROOT / scene).read_text(encoding="utf-8")).get("world_size_m")
        if not wm:
            sys.exit(f"{scene} has no world_size_m; not guessing")
        out.append(dict(name=name, v1=ROOT / v1, v2=ROOT / v2, world_m=wm, world_m_source=scene, hand_tree_m=None,
                        real_photo=False, input_label=CODE_DRAWN_LABEL))
    return out


def seg_dist(p, a, b):
    ax, ay = b[0] - a[0], b[1] - a[1]
    t = max(0.0, min(1.0, ((p[0] - a[0]) * ax + (p[1] - a[1]) * ay) / max(ax * ax + ay * ay, 1e-9)))
    return math.dist(p, (a[0] + t * ax, a[1] + t * ay))


def tree_point(scene):
    """Land point next to the first house (TREE_RULE); placed by this script on the user's behalf."""
    houses = sorted((e for e in scene["entities"] if e["type"] == "house"), key=lambda e: e["id"])
    if not houses:
        return None, "no house in the drawing"
    h = houses[0]; (cx, cy), (sx, sy) = h["center_m"][:2], h["size_m"][:2]
    route = scene.get("route_m") or []
    others = [e for e in scene["entities"] if e["type"] != "terrain"]
    for p in ([cx + sx / 2 + 2.5, cy], [cx - sx / 2 - 2.5, cy], [cx, cy + sy / 2 + 2.5], [cx, cy - sy / 2 - 2.5]):
        p = [round(p[0], 2), round(p[1], 2)]
        if start_problem(p, scene):
            continue
        if route and min(seg_dist(p, a, b) for a, b in zip(route, route[1:])) < 3.0:
            continue
        if any(all(abs(p[i] - e["center_m"][i]) <= e["size_m"][i] / 2 + 0.5 for i in (0, 1)) for e in others):
            continue
        return p, f"next to {h['id']}"
    return None, f"no free land point next to {h['id']}"


def playtest(sess, dst, label):
    t = time.perf_counter()
    job = P.start_playtest(sess)
    while True:
        st = P.playtest_status(job)
        if st["phase"] in TERMINAL:
            break
        if time.perf_counter() - t > 1200:
            P.JOBS.cancel(job); st = P.playtest_status(job); break
        time.sleep(3)
    wall = round(time.perf_counter() - t, 1)
    folder = Path(P.JOBS.path(job)); out = dst / f"playtest_{label}"; out.mkdir(parents=True, exist_ok=True)
    for f in ("result.json", "result.png", "status.json", "terminal.log"):
        if (folder / f).exists():
            shutil.copy(folder / f, out / f)
    res = st.get("result") or {}
    if res:
        P.record_timeline(sess, P.STORE.revision(P.world_name(sess)), job, res)
    summary = [dict(controller=s["controller"], successes=s["successes"], runs=s["runs"], falls=s.get("falls"),
                    label=s["label"]) for s in res.get("summary", [])]
    print(f"  playtest {label}: job {job} {st['phase']} {wall} s " + ", ".join(f"{s['controller']} {s['label']}" for s in summary), flush=True)
    return dict(job_id=job, phase=st["phase"], message=st.get("message"), wall_s=wall, controller=P.STUDIO_CONTROLLER,
                runs_per_controller=P.STUDIO_RUNS, seed=P.STUDIO_SEED, summary=summary,
                scene_sha256=res.get("metadata", {}).get("scene_sha256"), files=sorted(p.name for p in out.iterdir()))


def render(sess, dst, label, tree_id):
    t = time.perf_counter()
    png = P.render(sess, label)
    fixture = P.SCENES / f"studio_{sess.id}_render.json"
    doc = json.loads(fixture.read_text(encoding="utf-8"))
    shutil.copy(png, dst / f"render_{label}.png")
    (dst / f"render_{label}_scene.json").write_text(json.dumps(doc, indent=2, ensure_ascii=False), encoding="utf-8")
    return dict(png=f"render_{label}.png", scene=f"render_{label}_scene.json", wall_s=round(time.perf_counter() - t, 1),
                tree_in_render_scene=any(e["id"] == tree_id for e in doc["entities"]))


def tree_overlay(img_path, scene, tree, out):
    img = cv2.imread(str(img_path)); H, W = img.shape[:2]
    P.overlay(img, scene, out)
    ov = cv2.imread(str(out)); wm = scene["world_size_m"]
    px = (int(tree["center_m"][0] / wm[0] * W), int(tree["center_m"][1] / wm[1] * H))
    cv2.circle(ov, px, 26, (0, 0, 230), 4); cv2.putText(ov, "hand-placed tree", (px[0] - 90, px[1] - 34), cv2.FONT_HERSHEY_SIMPLEX, .7, (0, 0, 230), 2)
    cv2.imwrite(str(out), ov)


def labels(scene):
    return sorted(f"{e['id']}:{e['type']}" for e in scene["entities"])


def run_pair(pair):
    name = pair["name"]; sid = f"p2w_{name}"; dst = ART / name
    for d in (P.SESSIONS / sid, P.SESSIONS / f"{sid}_rev", dst):  # this script's own runtime/session and artifact folders
        shutil.rmtree(d, ignore_errors=True)
    dst.mkdir(parents=True)
    rec = dict(pair=name, input_label=pair["input_label"], real_photo=pair["real_photo"], world_m=pair["world_m"],
               world_m_source=pair.get("world_m_source", "info.json (user)"), mode="cv (Fast CV)",
               inputs={k: dict(source=str(Path(pair[k]).resolve().relative_to(ROOT)) if Path(pair[k]).resolve().is_relative_to(ROOT) else Path(pair[k]).name,
                               sha256=sha256(pair[k]), copy=f"input_{k}{Path(pair[k]).suffix.lower()}") for k in ("v1", "v2")},
               started=time.strftime("%Y-%m-%d %H:%M:%S"), steps={}, errors=[])
    for k in ("v1", "v2"):
        shutil.copy(pair[k], dst / rec["inputs"][k]["copy"])
    t0 = time.perf_counter()
    sess = P.Session(sid); world = P.world_name(sess)
    try:
        t = time.perf_counter(); img, note = P.load_drawing(sess, pair["v1"])
        scene = P.interpret(sess, img, pair["world_m"], "cv")
        info = P.create_world(sess)
        shutil.copy(img, dst / "v1_rectified.png"); shutil.copy(sess.path("overlay.png"), dst / "v1_overlay.png")
        shutil.copy(sess.path("scene.json"), dst / "v1_scene.json")
        rec["steps"]["world_r1"] = dict(frame_note=note, revision=info["revision"], entities=len(info["entities"]), labels=labels(scene),
                                        route_points=len(scene.get("route_m") or []), wall_s=round(time.perf_counter() - t, 1))
        eff = P.STORE.effective(world)
        if pair["hand_tree_m"]:
            pt, who, rule = pair["hand_tree_m"], "user (info.json hand_tree_m)", "point given by the user"
        else:
            pt, rule = tree_point(eff); who = "script on the user's behalf (experiments/paper_to_world/run.py)"
            if pt is None:
                raise RuntimeError(f"tree point: {rule}")
            rule = f"{rule}: {TREE_RULE}"
        tree = P.STORE.place_entity(world, "forest", pt, source="manual_add", provenance=dict(by=who, rule=rule))
        rec["tree"] = dict(id=tree["id"], center_m=tree["center_m"], size_m=tree["size_m"], placed_by=who, rule=rule)
        print(f"[{name}] r1 world {len(info['entities'])} entities; tree {tree['id']} at {pt} ({who})", flush=True)
        tree_overlay(img, P.STORE.effective(world), tree, dst / "v1_overlay_tree.png")
        rec["steps"]["playtest_r1"] = playtest(sess, dst, "r1")
        try:
            rec["steps"]["render_r1"] = render(sess, dst, "r1", tree["id"])
        except Exception as e:
            rec["errors"].append(f"render_r1: {e}")
        t = time.perf_counter(); ops, prev = P.plan_revision(sess, pair["v2"], pair["world_m"], "cv")
        plan = P.revision_plan(sess)
        r = P.apply_revision(sess)
        shutil.copy(sess.path("revision_plan.json"), dst / "revision_plan.json")
        shutil.copy(sess.path("revision_overlay.png"), dst / "v2_overlay.png")
        sub = P.Session(f"{sid}_rev"); shutil.copy(sub.path("drawing.png"), dst / "v2_rectified.png"); shutil.copy(sub.path("scene.json"), dst / "v2_scene.json")
        eff2 = P.STORE.effective(world)
        rec["steps"]["revision"] = dict(ops=len(ops), ambiguous=len(plan["ambiguous"]), reshaped=len(plan["reshaped"]),
                                        conflicts=len(r.get("conflicts") or []), applied=r.get("applied"), no_change=r.get("no_change", False),
                                        reason=r.get("reason"), new_revision=r.get("new_revision"),
                                        gate_note="ambiguous/shape-change matches (Studio gate) accepted by the script on the user's behalf"
                                        if plan["ambiguous"] or plan["reshaped"] else None,
                                        labels=labels(json.loads(sub.path("scene.json").read_text(encoding="utf-8"))),
                                        wall_s=round(time.perf_counter() - t, 1))
        rec["tree_in_effective_r2"] = any(e["id"] == tree["id"] and e["center_m"] == tree["center_m"] for e in eff2["entities"])
        rec["tree_in_base_r2"] = any(e["id"] == tree["id"] for e in P.STORE.base(world)["entities"])
        tree_overlay(dst / "v2_rectified.png", eff2, tree, dst / "v2_overlay_tree.png")
        (dst / "effective_r2.json").write_text(json.dumps(eff2, indent=2, ensure_ascii=False), encoding="utf-8")
        print(f"[{name}] revision: {len(ops)} ops, applied={r.get('applied')} -> r{r.get('new_revision')}; tree kept={rec['tree_in_effective_r2']}", flush=True)
        rec["steps"]["playtest_r2"] = playtest(sess, dst, "r2")
        try:
            rec["steps"]["render_r2"] = render(sess, dst, "r2", tree["id"])
        except Exception as e:
            rec["errors"].append(f"render_r2: {e}")
    except Exception as e:
        rec["errors"].append(f"{type(e).__name__}: {e}")
        (dst / "error.txt").write_text(traceback.format_exc(), encoding="utf-8")
        print(f"[{name}] FAILED: {e}", flush=True)
    rr = rec["steps"].get("render_r2", {})
    rec["tree_survived"] = bool(rec.get("tree_in_effective_r2") and not rec.get("tree_in_base_r2") and rr.get("tree_in_render_scene"))
    rec["wall_s"] = round(time.perf_counter() - t0, 1)
    shutil.copy(sess.path("log.jsonl"), dst / "session_log.jsonl")
    (dst / "run.json").write_text(json.dumps(rec, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"[{name}] done in {rec['wall_s']} s; tree_survived={rec['tree_survived']}; errors={len(rec['errors'])}", flush=True)
    return rec


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--inbox", action="store_true", help="paper photo pairs in experiments/paper_to_world/inbox/<name>/")
    g.add_argument("--code-drawn", action="store_true", help="the committed code-drawn pairs (drawing 2 -> 2-B, v3-A -> v3-B)")
    a = ap.parse_args()
    pairs = pairs_inbox() if a.inbox else pairs_code_drawn()
    recs = [run_pair(p) for p in pairs]
    ok = all(r["tree_survived"] and not r["errors"] for r in recs)
    print("ALL PAIRS OK" if ok else "SOME PAIRS FAILED (see run.json)", flush=True)
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
