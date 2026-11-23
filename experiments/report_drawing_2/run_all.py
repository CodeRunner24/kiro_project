"""New drawing end to end: Gemma (meaning + scale) -> CV geometry -> scene -> Unreal fixture.

    python -u experiments/report_drawing_2/run_all.py
Raw model stream/response saved unchanged in artifacts/. Model unloaded at the end.
"""
import base64
import json
import re
import sys
import time
from pathlib import Path

import cv2
import requests

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
A = HERE / "artifacts"
sys.path.insert(0, str(ROOT / "apps/sketch_to_world"))
from extract import build_scene  # noqa: E402

PROMPT = (ROOT / "experiments/combined_scene_route/artifacts/prompt.txt").read_text(encoding="utf-8")
MODEL = "gemma4:12b"
FIXTURE = ROOT / "unreal/SketchWorld/Content/Scenes/drawing_report_2.json"


def gemma(image_path):
    # Same request settings as experiments/combined_scene_route/probe.py (streaming, think off, 8k context).
    body = dict(model=MODEL, think=False, stream=True, format="json", keep_alive="2m",
                options=dict(temperature=0, seed=42, num_ctx=8192, num_predict=2600),
                messages=[dict(role="user", content=PROMPT, images=[base64.b64encode(image_path.read_bytes()).decode()])])
    t = time.perf_counter()
    parts, content, thinking = [], "", ""
    with requests.post("http://127.0.0.1:11434/api/chat", json=body, stream=True, timeout=(10, 600)) as r:
        r.raise_for_status()
        for line in r.iter_lines():
            if not line:
                continue
            part = json.loads(line); parts.append(part)
            content += part.get("message", {}).get("content", ""); thinking += part.get("message", {}).get("thinking", "")
    (A / "gemma.stream.jsonl").write_text("\n".join(json.dumps(p, ensure_ascii=False) for p in parts), encoding="utf-8")
    raw = dict(parts[-1]); raw["message"] = dict(role="assistant", content=content, thinking=thinking)
    raw["_wall_s"] = round(time.perf_counter() - t, 2)
    return raw


def main():
    img_path = A / "drawing.png"
    raw = gemma(img_path)
    (A / "gemma.raw.json").write_text(json.dumps(raw, indent=2, ensure_ascii=False), encoding="utf-8")
    model = json.loads(raw["message"]["content"])
    (A / "gemma.parsed.json").write_text(json.dumps(model, indent=2, ensure_ascii=False), encoding="utf-8")
    requests.post("http://127.0.0.1:11434/api/generate", json=dict(model=MODEL, keep_alive=0), timeout=60)  # unload from VRAM
    m = re.search(r"(\d+(?:\.\d+)?)\s*m?\s*[x×]\s*(\d+(?:\.\d+)?)", model.get("dimension_text", ""))
    world = [float(m.group(1)), float(m.group(2))] if m else model.get("world_size_m")
    t = time.perf_counter()
    scene, report = build_scene(cv2.imread(str(img_path)), world, "model_read_written_note",
                                [dict(type=o.get("type"), description=o.get("description", ""), material_key=o.get("material_key"),
                                      color_hex=o.get("color_hex")) for o in model.get("objects", [])],
                                source=dict(file=str(img_path.relative_to(ROOT)), synthetic_image=True, made_by="code (make_drawing.py)",
                                            real_phone_photo=False))
    report["cv_seconds"] = round(time.perf_counter() - t, 3)
    report["gemma"] = dict(model=MODEL, wall_s=raw["_wall_s"], load_s=round(raw.get("load_duration", 0) / 1e9, 2),
                           dimension_text=model.get("dimension_text"), world_size_m_used=world,
                           object_types=[o.get("type") for o in model.get("objects", [])])
    FIXTURE.write_text(json.dumps(scene, indent=2, ensure_ascii=False), encoding="utf-8")
    (A / "scene.json").write_text(json.dumps(scene, indent=2, ensure_ascii=False), encoding="utf-8")
    (A / "report.json").write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps(report["gemma"], ensure_ascii=False))
    for e in scene["entities"]:
        print(e["id"], e["center_m"], e["size_m"], e.get("yaw_deg", 0))
    print("route", report.get("route"), "cv_s", report["cv_seconds"])


if __name__ == "__main__":
    main()
