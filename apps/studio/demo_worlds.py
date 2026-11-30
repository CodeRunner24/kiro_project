"""Open a recorded demo drawing as a fresh, editable Studio world."""

import json
from pathlib import Path
import shutil

import map_tests
import pipeline as P

PRESETS = P.ROOT / "runtime/frankenstein-demo/presets"
KEYS = {"market", "camp", "river", "rocky", "parkour"}


def read(path):
    return json.loads(Path(path).read_text(encoding="utf-8-sig"))


def open_world(session, key, presets=PRESETS):
    if key not in KEYS:
        raise P.ToolError("Unknown demo drawing.")
    folder = presets / key
    if not (folder / "scene.json").is_file():
        raise P.ToolError("This demo drawing has not been prepared. Run the local demo builder first.")
    shutil.copyfile(folder / "drawing.png", session.path("drawing.png"))
    scene = read(folder / "scene.json")
    P._save_scene(session, scene)
    info = P.create_world(session)
    for test in read(folder / "preset.json").get("tests", []):
        map_tests.save(session, info["revision"], **test)
    return info


def plan_redraw(session, revision, presets=PRESETS):
    folder = presets / "market"
    secondary = P.Session(f"{session.id}_demo_redraw")
    shutil.copyfile(folder / "second.png", secondary.path("drawing.png"))
    scene = read(folder / "second.json")
    P.plan_interpreted_revision(session, secondary, scene)
    plan = P.revision_plan(session)
    if plan["expected"] != revision:
        raise P.ToolError("The world changed. Open the current revision and review the second drawing again.")
    # This preset includes a designer-authored marker edit along with its second drawing.
    move = read(folder / "preset.json")["checkpoint_edit"]
    if not any(e["id"] == move["id"] for e in P.STORE.effective(P.world_name(session))["entities"]):
        raise P.ToolError("The market checkpoint is missing.")
    for name in ("ops", "retained_ops"):
        plan[name].append(dict(op="update", id=move["id"], set=dict(center_m=move["center_m"])))
    P.write_json(session.path("revision_plan.json"), plan)
    return plan
