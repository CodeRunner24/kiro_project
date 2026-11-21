"""R-32 input: drawing 2 (code-drawn, experiments/report_drawing_2/artifacts/drawing.png, read-only) plus a yellow moon
disc and a legend row 'haunted'. Code-drawn, not a hand drawing or phone photo.
Output: artifacts/drawing_kiroween.png and artifacts/drawing_kiroween.truth.json (what was added, in pixels).
"""
import json
from pathlib import Path

import cv2

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
SRC = ROOT / "experiments/report_drawing_2/artifacts/drawing.png"
OUT = HERE / "artifacts"
MOON = dict(center_px=[95, 90], radius_px=44, bgr=[80, 225, 252])  # the house wall yellow of drawing 2
LEGEND = dict(box_px=[20, 165, 300, 250], label="haunted")


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    img = cv2.imread(str(SRC))
    cv2.circle(img, tuple(MOON["center_px"]), MOON["radius_px"], tuple(MOON["bgr"]), -1, cv2.LINE_AA)
    cv2.circle(img, tuple(MOON["center_px"]), MOON["radius_px"], (30, 30, 30), 2, cv2.LINE_AA)
    x0, y0, x1, y1 = LEGEND["box_px"]
    cv2.rectangle(img, (x0, y0), (x1, y1), (30, 30, 30), 2)
    cv2.putText(img, "LEGEND", (x0 + 10, y0 + 24), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (30, 30, 30), 2, cv2.LINE_AA)
    # symbol: a small grey gravestone (no palette colour of the extractor), then the label
    cv2.rectangle(img, (x0 + 14, y0 + 40), (x0 + 40, y0 + 76), (120, 120, 120), -1)
    cv2.ellipse(img, (x0 + 27, y0 + 40), (13, 10), 0, 180, 360, (120, 120, 120), -1)
    cv2.putText(img, "= " + LEGEND["label"], (x0 + 52, y0 + 68), cv2.FONT_HERSHEY_SIMPLEX, 0.9, (30, 30, 30), 2, cv2.LINE_AA)
    cv2.imwrite(str(OUT / "drawing_kiroween.png"), img)
    (OUT / "drawing_kiroween.truth.json").write_text(json.dumps(dict(
        source=str(SRC.relative_to(ROOT)).replace("\\", "/"), input_kind="code-drawn, not a hand drawing or photo",
        moon=MOON, legend=LEGEND, world_size_m=[60, 40]), indent=2), encoding="utf-8")
    print("ok")


if __name__ == "__main__":
    main()
