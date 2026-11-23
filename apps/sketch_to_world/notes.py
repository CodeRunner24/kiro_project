"""Written notes on a drawing -> house height suggestions (R-13 stretch). Spec: .kiro/specs/drawing-intelligence-v3/.

Gemma 4 12B only reads the text and points at it with a grid box; code parses the number and picks the house.
The raw request/response is written to <out_dir>/notes.gemma.json and never edited. attach_heights() does not
change the scene: it returns suggestions that the user must confirm (Studio applies them).
"""
import base64
import json
import math
import re
import time
from pathlib import Path

import cv2

GEMMA = "gemma4:12b"
OLLAMA = "http://127.0.0.1:11434"
FLOOR_M = 3.0
HEIGHT_RANGE_M = (2.0, 30.0)
MAX_NOTE_DISTANCE_M = 8.0
SOURCE = f"drawing note read by {GEMMA} — needs user confirmation"
PROMPT = ("Overhead outdoor sketch with a labelled 0..1000 grid (x right, y down). List ONLY the handwritten or printed text "
          "notes on the map, exactly as written, each with a tight grid box around the text. Do not describe drawn objects. "
          "Return JSON only: {\"notes\": [{\"text\": \"...\", \"bbox\": [xmin, ymin, xmax, ymax]}]}")
OPTIONS = dict(temperature=0, seed=42, num_ctx=8192, num_predict=800)


def grid(img):
    """0..1000 grid labels every 100 units (same layout as hybrid.grid)."""
    g = img.copy(); h, w = g.shape[:2]
    for i in range(0, 1001, 100):
        x, y = int(i / 1000 * (w - 1)), int(i / 1000 * (h - 1))
        cv2.line(g, (x, 0), (x, h), (160, 160, 160), 1); cv2.line(g, (0, y), (w, y), (160, 160, 160), 1)
        cv2.putText(g, str(i), (x + 2, 14), cv2.FONT_HERSHEY_SIMPLEX, .42, (60, 60, 200), 1)
        cv2.putText(g, str(i), (2, y - 3 if i else 28), cv2.FONT_HERSHEY_SIMPLEX, .42, (60, 60, 200), 1)
    return g


def read_notes(img_path, out_dir):
    """One Gemma call that reads the written notes. Returns the parsed notes list ([] if the reply has none)."""
    import requests
    out = Path(out_dir); out.mkdir(parents=True, exist_ok=True)
    g = grid(cv2.imread(str(img_path)))
    cv2.imwrite(str(out / "notes.input.png"), g)
    body = dict(model=GEMMA, think=False, stream=True, format="json", keep_alive="2m", options=OPTIONS,
                messages=[dict(role="user", content=PROMPT, images=[base64.b64encode(cv2.imencode(".png", g)[1]).decode()])])
    t = time.perf_counter(); content = ""
    with requests.post(f"{OLLAMA}/api/chat", json=body, stream=True, timeout=(10, 600)) as r:
        r.raise_for_status()
        for line in r.iter_lines():
            if line:
                content += json.loads(line).get("message", {}).get("content", "")
    wall = round(time.perf_counter() - t, 2)
    (out / "notes.gemma.json").write_text(json.dumps(dict(model=GEMMA, options=OPTIONS, think=False, prompt=PROMPT, image="notes.input.png",
                                                          content=content, wall_s=wall), indent=2, ensure_ascii=False), encoding="utf-8")
    notes = json.loads(content).get("notes", [])
    return [n for n in notes if isinstance(n, dict) and isinstance(n.get("text"), str)]


_NUM = r"(\d+(?:[.,]\d+)?)"


def parse_height(text):
    """'6 m', 'H 6 m', 'h=6m', '2 floors', '2 kat' -> meters (floors x 3 m); None outside 2..30 m or for other text."""
    if not isinstance(text, str):
        return None
    t = text.strip().lower()
    if re.search(_NUM + r"\s*m?\s*[x×]\s*" + _NUM, t):   # a world-size note such as '60 m x 40 m'
        return None
    m = re.fullmatch(r"(?:h\s*[=:]?\s*)?" + _NUM + r"\s*m", t)
    if m:
        v = float(m.group(1).replace(",", "."))
    else:
        m = re.fullmatch(_NUM + r"\s*(?:floors?|kat(?:lı|li)?)", t)
        if not m:
            return None
        v = float(m.group(1).replace(",", ".")) * FLOOR_M
    return v if HEIGHT_RANGE_M[0] <= v <= HEIGHT_RANGE_M[1] else None


def attach_heights(scene, notes):
    """Height notes -> suggestions for the nearest house (center within 8 m of the note box center). Scene unchanged."""
    W, H = scene["world_size_m"]
    houses = [e for e in scene["entities"] if e["type"] == "house"]
    out = []
    for n in notes:
        h, b = parse_height(n.get("text")), n.get("bbox")
        if h is None or not (isinstance(b, list) and len(b) == 4 and all(isinstance(v, (int, float)) for v in b)) or not houses:
            continue
        c = ((b[0] + b[2]) / 2000 * W, (b[1] + b[3]) / 2000 * H)
        e = min(houses, key=lambda q: math.dist(q["center_m"][:2], c))
        d = math.dist(e["center_m"][:2], c)
        if d <= MAX_NOTE_DISTANCE_M:
            out.append(dict(house_id=e["id"], height_m=h, note_text=n["text"], note_center_m=[round(c[0], 2), round(c[1], 2)],
                            distance_m=round(d, 2), source=SOURCE))
    return out
