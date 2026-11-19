"""Drawing 3 world -> real Unreal playtest along the drawn red route (same functions as the MCP tools)."""
import json
import shutil
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "apps/world_mcp"))
from world_store import WorldStore  # noqa: E402
from playtest import Playtests  # noqa: E402

A = Path(__file__).resolve().parent / "artifacts"
store, jobs = WorldStore(), Playtests()
if "drawing_3" in store.list():
    shutil.rmtree(Path(store.folder) / "drawing_3")
store.create("drawing_3", "drawing_3")
scene = store.effective("drawing_3"); route = json.loads((A / "scene.json").read_text())["route_m"]
job = jobs.start("drawing_3", 1, scene, route, "both")
while (st := jobs.status(job))["phase"] not in ("completed", "failed", "cancelled"):
    time.sleep(3)
if st["phase"] == "completed":
    shutil.copy(st["files"]["plot"], A / "playtest.png"); shutil.copy(st["files"]["result"], A / "playtest_result.json")
    for r in st["result"]["results"]:
        print(r["controller"], r["result"], r["simulation_s"], r["floor_sequence"], [c["crossed"] for c in r["bridge_crossings"]])
else:
    print(st)
