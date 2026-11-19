"""Frankenstein diagram: each body part is a real component of Sketch World. Drawn by code (matplotlib)."""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, Polygon, Circle, Ellipse, Rectangle, PathPatch
from matplotlib.path import Path as MPath

import sys

LANG = "en" if "--en" in sys.argv else "tr"
ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "docs" / "frankenstein_en.png" if LANG == "en" else Path(__file__).resolve().parent / "artifacts" / "frankenstein.png"
SKIN, SKIN_D, DARK, STITCH = "#8fbf6a", "#6e9e4f", "#1f2a24", "#2b2b2b"
fig, ax = plt.subplots(figsize=(16, 12), dpi=110)
ax.set_xlim(0, 160); ax.set_ylim(0, 120); ax.axis("off")
fig.patch.set_facecolor("#14161c"); ax.set_facecolor("#14161c")

# Night lab background: moon + lightning
ax.add_patch(Circle((140, 106), 8, color="#f4efd2", alpha=.9))
ax.plot([18, 22, 17, 24, 20], [118, 108, 106, 96, 90], color="#d9e7ff", lw=2.5, alpha=.8)
ax.plot([156, 152, 157, 150], [80, 74, 72, 64], color="#d9e7ff", lw=2, alpha=.6)

def stitches(x0, y0, x1, y1, n=7):
    ax.plot([x0, x1], [y0, y1], color=STITCH, lw=2.2, zorder=9)
    for i in range(n + 1):
        t = i / n; x, y = x0 + (x1 - x0) * t, y0 + (y1 - y0) * t
        dx, dy = -(y1 - y0), (x1 - x0); L = (dx * dx + dy * dy) ** .5 or 1
        ax.plot([x - dx / L * 1.2, x + dx / L * 1.2], [y - dy / L * 1.2, y + dy / L * 1.2], color=STITCH, lw=2, zorder=9)

# Legs (scene contract + world store)
for x in (66, 84):
    ax.add_patch(FancyBboxPatch((x, 6), 12, 26, boxstyle="round,pad=0.6,rounding_size=2", fc="#3b4a63", ec=DARK, lw=3, zorder=3))
    ax.add_patch(FancyBboxPatch((x - 2, 3), 16, 6, boxstyle="round,pad=0.4,rounding_size=1.5", fc="#2a2a2a", ec=DARK, lw=3, zorder=4))
ax.text(72, 19, "{ }", ha="center", va="center", fontsize=22, color="#ffd479", family="monospace", zorder=5, weight="bold")
ax.text(90, 19, "r1→r2", ha="center", va="center", fontsize=12, color="#ffd479", family="monospace", zorder=5, weight="bold")

# Torso (RL body) — jacket
torso = Polygon([[58, 32], [102, 32], [106, 70], [54, 70]], closed=True, fc="#4a4f5c", ec=DARK, lw=3, zorder=3)
ax.add_patch(torso)
ax.add_patch(Polygon([[72, 70], [80, 56], [88, 70]], closed=True, fc="#c9c3b3", ec=DARK, lw=2, zorder=4))  # shirt
# RL "neural" pattern on belly
nodes = [(64, 38), (64, 46), (75, 36), (75, 42), (75, 48), (86, 39), (86, 47), (96, 43)]
for a in nodes[:2]:
    for b in nodes[2:5]: ax.plot(*zip(a, b), color="#7fd1ff", lw=1, alpha=.7, zorder=5)
for a in nodes[2:5]:
    for b in nodes[5:7]: ax.plot(*zip(a, b), color="#7fd1ff", lw=1, alpha=.7, zorder=5)
for a in nodes[5:7]: ax.plot(*zip(a, nodes[7]), color="#7fd1ff", lw=1, alpha=.7, zorder=5)
for n in nodes: ax.add_patch(Circle(n, 1.3, color="#7fd1ff", zorder=6))

# Heart (Unreal) glowing in chest
for r, a in [(7.5, .12), (6, .22), (4.6, .35)]:
    ax.add_patch(Circle((70, 60), r, color="#ff5a5a", alpha=a, zorder=5))
heart = MPath([(70, 55.5), (64.5, 60), (65, 64.5), (70, 62.5), (75, 64.5), (75.5, 60), (70, 55.5)],
              [MPath.MOVETO, MPath.CURVE3, MPath.CURVE3, MPath.CURVE3, MPath.CURVE3, MPath.CURVE3, MPath.CURVE3])
ax.add_patch(PathPatch(heart, fc="#e8323c", ec="#7a0d12", lw=2, zorder=6))
ax.add_patch(Circle((70, 60.4), 1.6, fc="white", ec="#7a0d12", lw=1.2, zorder=7))
ax.text(70, 60.3, "U", ha="center", va="center", fontsize=9, weight="bold", color="#111", zorder=8)

# Arms (Kiro MCP) + hands holding the drawing
ax.add_patch(Polygon([[54, 68], [40, 52], [34, 40], [40, 37], [47, 48], [58, 58]], fc="#4a4f5c", ec=DARK, lw=3, zorder=2))
ax.add_patch(Polygon([[106, 68], [120, 52], [126, 40], [120, 37], [113, 48], [102, 58]], fc="#4a4f5c", ec=DARK, lw=3, zorder=2))
ax.add_patch(Circle((36, 37), 4, fc=SKIN, ec=DARK, lw=3, zorder=3)); ax.add_patch(Circle((124, 37), 4, fc=SKIN, ec=DARK, lw=3, zorder=3))
stitches(44, 50, 50, 56, 4); stitches(116, 50, 110, 56, 4)
# Paper drawing in left hand
ax.add_patch(Rectangle((16, 20), 22, 17, angle=-8, fc="#f6efdf", ec=DARK, lw=2.5, zorder=6))
ax.add_patch(Rectangle((25.5, 18.5), 3.4, 17, angle=-8, fc="#3a8ee6", ec="none", zorder=7))
ax.add_patch(Rectangle((22, 27.5), 10, 2.2, angle=-8, fc="#d8a868", ec="#6b4a22", lw=1, zorder=8))
ax.add_patch(Circle((19.5, 32), 2.2, fc="#5bb04f", ec="#2e6d27", lw=1, zorder=8))
ax.plot([17.5, 22, 30, 36], [24, 28.5, 27.5, 22], color="#e3262f", lw=2, zorder=9)
ax.add_patch(Polygon([[33, 31.5], [35, 34], [37, 31.2]], fc="#f7d34a", ec=DARK, lw=1, zorder=8))
# Right hand: mini Unreal world cube
ax.add_patch(Polygon([[124, 28], [132, 32], [132, 40], [124, 36]], fc="#79b85a", ec=DARK, lw=2, zorder=6))
ax.add_patch(Polygon([[124, 28], [116, 32], [116, 40], [124, 36]], fc="#5c9744", ec=DARK, lw=2, zorder=6))
ax.add_patch(Polygon([[124, 36], [132, 40], [124, 44], [116, 40]], fc="#a3d47f", ec=DARK, lw=2, zorder=6))
ax.plot([118, 130], [39, 41], color="#3a8ee6", lw=3, zorder=7)

# Neck + bolts (Kiro steering / hooks)
ax.add_patch(Rectangle((73, 69), 14, 6, fc=SKIN_D, ec=DARK, lw=3, zorder=4))
for x, lab in ((68, "L"), (92, "R")):
    ax.add_patch(Rectangle((x - 3 if x < 80 else x - 1, 70.5), 4, 3, fc="#b9bec7", ec=DARK, lw=2, zorder=5))
    ax.add_patch(Circle((x - 3.5 if x < 80 else x + 3.5, 72), 2, fc="#d6dae0", ec=DARK, lw=2, zorder=6))

# Head (drawing + vision: Gemma, SAM, CV)
ax.add_patch(FancyBboxPatch((63, 74), 34, 30, boxstyle="round,pad=0.4,rounding_size=4", fc=SKIN, ec=DARK, lw=3.5, zorder=4))
ax.add_patch(Rectangle((62.5, 98), 35, 8, fc="#1d1d1d", ec=DARK, lw=3, zorder=5))           # flat-top hair
for x in range(64, 97, 4): ax.add_patch(Polygon([[x, 98], [x + 2, 95], [x + 4, 98]], fc="#1d1d1d", zorder=5))
stitches(66, 94, 94, 94, 9)                                                                    # forehead scar
# Brain window showing LLM / SAM
ax.add_patch(FancyBboxPatch((70, 99.5), 20, 5.5, boxstyle="round,pad=0.2,rounding_size=1.5", fc="#f2a6c8", ec="#7b2e55", lw=2, zorder=7))
ax.text(80, 102.2, "Gemma · SAM", ha="center", va="center", fontsize=10, weight="bold", color="#5a1b3b", zorder=8)
# Eyes = CV (camera lenses)
for x in (72, 88):
    ax.add_patch(Circle((x, 87), 4.2, fc="#e8f1f5", ec=DARK, lw=2.5, zorder=6))
    ax.add_patch(Circle((x, 87), 2.3, fc="#2f6fb5", ec=DARK, lw=1.5, zorder=7))
    ax.add_patch(Circle((x + .8, 87.8), .7, fc="white", zorder=8))
ax.plot([67, 77], [91.5, 92.3], color=DARK, lw=3.5, zorder=6); ax.plot([83, 93], [92.3, 91.5], color=DARK, lw=3.5, zorder=6)
ax.plot([80, 79, 81], [85, 81, 81], color=SKIN_D, lw=2.5, zorder=6)                                # nose
ax.plot([72, 76, 80, 84, 88], [78, 77.2, 77.6, 77.2, 78], color=DARK, lw=3, zorder=6)              # mouth
stitches(91, 80, 95, 86, 3)

# Callouts
def label(xy, text_xy, title, body, color):
    sx = text_xy[0] + (13 if xy[0] > text_xy[0] else -13)
    ax.annotate("", xy=xy, xytext=(sx, text_xy[1] - 2.2), arrowprops=dict(arrowstyle="-|>", color=color, lw=2.2, shrinkA=0, shrinkB=4), zorder=10)
    ax.text(*text_xy, title, fontsize=15, weight="bold", color=color, ha="center", va="bottom", zorder=11)
    ax.text(text_xy[0], text_xy[1] - .6, body, fontsize=10.5, color="#e8ecef", ha="center", va="top", zorder=11, linespacing=1.35)

TEXT = {
    "tr": ["SKETCH WORLD — parçalardan doğan canavar",
           ("BEYİN: Görsel modeller", "Gemma 4 12B → tür, açıklama, ölçü notu\nSAM 3.1 → nesne maskeleri"),
           ("GÖZLER: CV", "renk maskesi, iskelet, açı\nkesin geometri (metre)"),
           ("KALP: Unreal Engine 5.8", "C++ dünya, çarpışma,\nCharacterMovement fiziği"),
           ("GÖVDE: RL test karakteri", "PPO politikası, 31 sensör\ngerçek fizikte rotayı yürür"),
           ("CIVATALAR: Kiro", "steering · hooks · specs\nher değişiklikte testler"),
           ("KOLLAR: Kiro MCP", "inspect · patch · playtest\ndünyayı bozar ve düzeltir"),
           ("EL: Kâğıt çizim", "nehir, köprü, ev, orman\nkırmızı rota"),
           ("BACAKLAR: Sahne sözleşmesi", "doğrulanmış JSON, revizyonlar,\nelle düzenleme korunur")],
    "en": ["SKETCH WORLD — a monster stitched from parts",
           ("BRAIN: Vision models", "Gemma 4 12B → labels, size note\nSAM 3.1 → object masks"),
           ("EYES: Computer vision", "color masks, skeletons, angles\nexact geometry in meters"),
           ("HEART: Unreal Engine 5.8", "C++ world, collision,\nCharacterMovement physics"),
           ("BODY: RL tester", "PPO policy, 31 sensors\nwalks the route in real physics"),
           ("BOLTS: Kiro", "steering · hooks · specs\nchecks on every change"),
           ("ARMS: Kiro MCP", "inspect · patch · playtest\nbreaks and fixes the world"),
           ("HAND: Paper drawing", "river, bridge, house, forest\nred route"),
           ("LEGS: Scene contract", "validated JSON, revisions,\nmanual edits kept")],
}[LANG]
spots = [((80, 101), (40, 104), "#f2a6c8"), ((72, 87), (34, 84), "#8ec5ff"), ((70, 60), (22, 66), "#ff7b7b"),
         ((86, 43), (138, 62), "#7fd1ff"), ((95, 72), (138, 86), "#d6dae0"), ((116, 52), (142, 46), "#ffd479"),
         ((24, 21), (14, 12), "#f6efdf"), ((78, 18), (118, 14), "#ffd479")]
for (xy, txy, color), (title, body) in zip(spots, TEXT[1:]):
    label(xy, txy, title, body, color)
ax.text(80, 116, TEXT[0], ha="center", fontsize=24, weight="bold", color="#c9f29b")
ax.text(80, 112.2, "Kiroween 2026 · Frankenstein", ha="center", fontsize=12, color="#9aa7b0")
fig.savefig(OUT, facecolor=fig.get_facecolor(), bbox_inches="tight", pad_inches=.2)
print(OUT)
