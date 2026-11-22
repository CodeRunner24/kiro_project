"""Create a dedicated Drawing 2-B world for the Level Doctor exercise."""

import argparse
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "apps/world_mcp"))
from world_store import ToolError, WorldStore  # noqa: E402

REVISION = ROOT / "experiments/report_drawing_2/artifacts/revision_b.json"
TREE_POINT = [58.24, 21.28]  # Drawing 2 placement from the R-30 paper-to-world run.


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--world", default="doctor_2b_user")
    args = parser.parse_args()
    store = WorldStore()
    operations = json.loads(REVISION.read_text(encoding="utf-8"))["operations"]
    try:
        world = store.create(args.world, "drawing_report_2")
        revision = world["revision"]
        store.patch(args.world, revision, operations, mode="preview")
        store.patch(args.world, revision, operations, mode="apply")
        tree = store.place_entity(args.world, "forest", TREE_POINT,
                                  provenance={"tool": "prepare_world.py", "reference": "R-30 drawing_2"})
        prepared = store.inspect(args.world)
    except ToolError as error:
        parser.exit(2, f"{error}\n")
    print(json.dumps({"world": args.world, "revision": prepared["revision"],
                      "tree": tree["id"], "route_m": store.effective(args.world)["route_m"],
                      "bridge_checks": prepared["bridge_checks"]}, indent=2))


if __name__ == "__main__":
    main()
