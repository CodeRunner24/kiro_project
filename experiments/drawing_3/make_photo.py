"""Synthetic 'phone photo' of drawing 3: paper on a wooden table, perspective, uneven light, blur, JPEG.
This is NOT a real photo; it only tests the frame-detection + rectification path of the studio.
"""
from pathlib import Path

import cv2
import numpy as np

A = Path(__file__).resolve().parent / "artifacts"
rng = np.random.default_rng(5)
paper = cv2.imread(str(A / "drawing.png"))
H, W = 1500, 2000
table = np.zeros((H, W, 3), np.float32)
grain = (np.sin(np.arange(W)[None, :] / 9.0 + rng.normal(0, .4, (H, 1))) * 14)[..., None]
table[:] = np.array((50, 85, 125), np.float32) + grain + rng.normal(0, 6, (H, W, 1))
margin = cv2.copyMakeBorder(paper, 40, 40, 40, 40, cv2.BORDER_CONSTANT, value=(238, 244, 248))  # white paper border
h, w = margin.shape[:2]
src = np.float32([[0, 0], [w, 0], [w, h], [0, h]])
dst = np.float32([[330, 260], [1690, 330], [1770, 1300], [210, 1220]])
M = cv2.getPerspectiveTransform(src, dst)
warped = cv2.warpPerspective(margin, M, (W, H)).astype(np.float32)
mask = cv2.warpPerspective(np.full((h, w), 255, np.uint8), M, (W, H))
shadow = cv2.GaussianBlur(cv2.warpPerspective(np.full((h, w), 255, np.uint8), M, (W, H)), (0, 0), 25)
out = table * (1 - .35 * shadow[..., None] / 255.0)
out[mask > 0] = warped[mask > 0]
yy, xx = np.mgrid[0:H, 0:W]
light = 1.08 - .28 * ((xx - 600) ** 2 + (yy - 400) ** 2) / (W ** 2)
out = np.clip(cv2.GaussianBlur(out * light[..., None], (3, 3), 0) + rng.normal(0, 3, out.shape), 0, 255).astype(np.uint8)
cv2.imwrite(str(A / "photo_synthetic.jpg"), out, [cv2.IMWRITE_JPEG_QUALITY, 82])
print("ok")
