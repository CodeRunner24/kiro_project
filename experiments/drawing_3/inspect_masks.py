import json
from pathlib import Path

import cv2
import numpy as np

A = Path(__file__).resolve().parent / "artifacts"
img = cv2.imread(str(A / "drawing.png")); ov = img.copy()
cols = dict(house=(200, 0, 200), tower=(0, 0, 255), river=(255, 0, 0), rock=(60, 60, 60), lake=(255, 128, 0), road=(0, 90, 160),
            fence=(0, 200, 255), bridge=(0, 160, 0), hill=(120, 60, 0), forest=(0, 120, 0), tree=(0, 255, 0))
for f in sorted((A / "hybrid").glob("final_*.png")):
    typ = f.stem.split("_")[1]; m = cv2.imread(str(f), 0)
    cnts, _ = cv2.findContours((m > 127).astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    cv2.drawContours(ov, cnts, -1, cols.get(typ, (0, 0, 0)), 3)
    x, y, w, h = cv2.boundingRect(np.vstack(cnts)); cv2.putText(ov, f.stem[6:], (x, max(12, y - 4)), cv2.FONT_HERSHEY_SIMPLEX, .5, cols.get(typ, (0, 0, 0)), 2)
cv2.imwrite(str(A / "hybrid_overlay.png"), ov)
v = json.loads((A / "hybrid" / "verify.gemma.json").read_text(encoding="utf-8"))
print(v["content"][:1500])
