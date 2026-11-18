import json
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
for f in ["experiments/drawing_to_world/artifacts/playtest/result.json", "experiments/report_drawing_2/artifacts/playtest/result.json"]:
    r = json.loads((ROOT / f).read_text(encoding="utf-8"))
    print(f, r["metadata"]["world"])
    for x in r["results"]:
        print("  ", x["controller"], x["result"], x["simulation_s"], x["floor_sequence"], [c["crossed"] for c in x["bridge_crossings"]], x["mean_deviation_m"])
