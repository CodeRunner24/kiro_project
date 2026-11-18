"""Drawing B (river widened on paper) -> CV scene -> diff against world 'drawing_report_2' -> patch file for MCP."""
import json
import sys
from pathlib import Path

import cv2

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "apps/sketch_to_world"))
sys.path.insert(0, str(ROOT / "apps/world_mcp"))
from extract import build_scene  # noqa: E402
from revision import diff  # noqa: E402
from world_store import WorldStore  # noqa: E402

A = HERE / "artifacts"
new, rep = build_scene(cv2.imread(str(A / "drawing_b.png")), [60.0, 40.0], "model_read_written_note")
old = WorldStore().effective("drawing_report_2")
ops, matches = diff(old, new)
(A / "revision_b.json").write_text(json.dumps(dict(expected_revision=old["scene_revision"], operations=ops, matches=matches,
                                                   new_scene_route_m=new["route_m"]), indent=2), encoding="utf-8")
print(json.dumps(dict(ops=ops, matches=matches), indent=1))
