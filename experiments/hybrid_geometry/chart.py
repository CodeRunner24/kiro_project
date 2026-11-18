"""Presentation chart: mean IoU of the four geometry methods on drawing 2 (from results.json / compare.json)."""
import json
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parents[2]
g = json.loads((ROOT / "experiments/gemma_accuracy/artifacts/results.json").read_text(encoding="utf-8"))
c = json.loads((ROOT / "experiments/hybrid_geometry/artifacts/compare.json").read_text(encoding="utf-8"))
rows = [("Gemma\neski prompt", g["A_baseline"]["mean_iou"], "#9aa5ad"),
        ("Gemma + ızgara\n+ yapılandırılmış çıktı", g["B2_grid_structured"]["mean_iou"], "#7d9fbf"),
        ("Yalnız renk\ntabanlı CV", c["cv_only"]["mean_iou"], "#e0a33a"),
        ("Hibrit: SAM 3.1 → Gemma\ndenetimi → SAM kutu", c["hybrid"]["mean_iou"], "#3fa66a")]
fig, ax = plt.subplots(figsize=(11, 5.2), dpi=130)
bars = ax.bar(range(4), [r[1] for r in rows], color=[r[2] for r in rows], width=.62)
for b, r in zip(bars, rows):
    ax.text(b.get_x() + b.get_width() / 2, r[1] + .02, f"{r[1]:.2f}".replace(".", ","), ha="center", fontsize=18, weight="bold")
ax.set_xticks(range(4), [r[0] for r in rows], fontsize=11.5); ax.set_ylim(0, 1.08); ax.set_ylabel("Ortalama IoU (1 = tam örtüşme)", fontsize=12)
ax.set_title("Çizimden nesne geometrisi: hangi yöntem daha doğru?", fontsize=16, weight="bold")
ax.spines[["top", "right"]].set_visible(False)
fig.text(.99, .01, "Çizim 2 (kodla çizilmiş, gerçek konumlar biliniyor) · nehir, köprü, 2 ev, orman, yol · her yöntem 1 koşu", ha="right", va="bottom", fontsize=9, color="#555")
fig.tight_layout(rect=(0, .04, 1, 1)); fig.savefig(ROOT / "experiments/hybrid_geometry/artifacts/iou_chart.png")
print("ok")
