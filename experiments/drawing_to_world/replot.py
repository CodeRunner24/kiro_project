"""Redraw a finished MCP playtest plot and copy its result into this experiment."""
import json
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "apps/world_mcp"))
import playtest_worker as w  # noqa: E402

job = sys.argv[1]
src = ROOT / "apps/world_mcp/runs" / job
req = json.loads((src / "request.json").read_text(encoding="utf-8"))
res = json.loads((src / "result.json").read_text(encoding="utf-8"))
w.plot(src, req["scene"], req, res["results"])
out = Path(__file__).resolve().parent / "artifacts/playtest"
out.mkdir(parents=True, exist_ok=True)
for name in ("result.json", "result.png", "request.json"):
    shutil.copy(src / name, out / name)
print("ok", out)
