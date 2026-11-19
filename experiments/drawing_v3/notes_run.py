"""R-13 stretch: house height suggestion from a written note (model reads text, code parses).

    python experiments/drawing_v3/notes_run.py

Makes artifacts/drawing_v3_note.png (code-drawn synthetic: drawing a + the text 'H 6 m' under the right-hand house,
which is house_1 in the CV scene of drawing a), calls notes.read_notes once (raw request/response in
artifacts/notes/notes.gemma.json, never edited), writes artifacts/notes/notes.checked.json with the code-parsed
suggestions, then runs `ollama stop gemma4:12b`. The scene is not changed; a user must confirm the height.
"""
import json
import subprocess
import sys
import time
from pathlib import Path

import cv2

HERE = Path(__file__).resolve().parent
A = HERE / "artifacts"
sys.path.insert(0, str(HERE.parents[1] / "apps/sketch_to_world"))
from notes import GEMMA, attach_heights, parse_height, read_notes  # noqa: E402

NOTE_TEXT, NOTE_ORIGIN_PX = "H 6 m", (868, 250)   # under the house centered at (54, 8) m


def main():
    out = A / "notes"
    if out.exists():
        sys.exit(f"{out} exists; raw model output is never overwritten")
    img = cv2.imread(str(A / "drawing_v3_a.png"))
    cv2.putText(img, NOTE_TEXT, NOTE_ORIGIN_PX, cv2.FONT_HERSHEY_SIMPLEX, 0.8, (30, 30, 30), 2, cv2.LINE_AA)
    cv2.imwrite(str(A / "drawing_v3_note.png"), img)
    scene = json.loads((A / "cv_a/scene.json").read_text(encoding="utf-8"))
    t = time.perf_counter()
    notes = read_notes(A / "drawing_v3_note.png", out)
    wall = round(time.perf_counter() - t, 2)
    stop = subprocess.run(["ollama", "stop", GEMMA], capture_output=True, text=True)
    ps = subprocess.run(["ollama", "ps"], capture_output=True, text=True).stdout.strip()
    suggestions = attach_heights(scene, notes)
    checked = dict(input="drawing_v3_note.png (code-drawn synthetic, not a hand drawing)", drawn_note=dict(text=NOTE_TEXT, origin_px=NOTE_ORIGIN_PX),
                   expected=dict(house_id="house_1", height_m=6.0), model=GEMMA, read_notes_wall_s=wall, runs=1,
                   notes_read=[dict(text=n.get("text"), bbox=n.get("bbox"), parsed_height_m=parse_height(n.get("text"))) for n in notes],
                   suggestions=suggestions, matches_expected=[(s["house_id"], s["height_m"]) for s in suggestions] == [("house_1", 6.0)],
                   scene_changed=False, ollama_stop_returncode=stop.returncode, ollama_ps_after=ps)
    (out / "notes.checked.json").write_text(json.dumps(checked, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps(checked, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
