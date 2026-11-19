"""R-04 + R-15 stretch evidence: a material edit made in the Unreal Editor survives a drawing revision.

The "user" edit is made through Unreal's own MCP (ObjectTools.set_properties on house_1's Body material), not
by the builder. pull_editor_edits turns it into a recorded manual edit; then the drawing_v3 a -> b revision
(river widened, house_1 moved) is applied and synced, and the house material is read back from the editor.

    python experiments/editor_live/pull_edits.py [--world editor_pull]
Outputs: artifacts/pull/*.json, *.png. Refuses to reuse an existing store world.
"""
import argparse
import json
import pathlib
import sys
import time

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "apps" / "world_mcp"))
from editor_sync import EditorSync, OBJECT, SW, pull_editor_edits  # noqa: E402
from world_store import WorldStore  # noqa: E402

OUT = HERE / "artifacts" / "pull"
OPS = ROOT / "experiments" / "drawing_v3" / "artifacts" / "revision" / "ops.json"
STONE = "/Game/SketchWorld/Materials/M_Stone.M_Stone"
TARGET = "house_1"


def save(name, data):
    (OUT / name).write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--world", default="editor_pull")
    a = ap.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    store, sync = WorldStore(), EditorSync()
    if a.world in store.list():
        sys.exit(f"World {a.world!r} already exists in the store; pass a new --world")
    t0 = time.perf_counter()
    res = dict(world=a.world, fixture="Content/Scenes/drawing_v3_a.json", ops=str(OPS.relative_to(ROOT)), runs=1,
               started_utc=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()))
    sync.editor.call(SW, "clear_generated", builder=sync.find_builder())
    store.create(a.world, "drawing_v3_a")
    r1 = sync.sync(store.effective(a.world))
    res["sync_r1"] = dict(applied=r1["applied"], verified=r1["verified"], wall_s=r1["wall_s"])
    path = dict(sync.labels())[TARGET]
    res["house_before"] = sync.body_material(path)
    # The user's edit, made in the editor through Unreal's MCP.
    res["user_edit"] = dict(tool=f"{OBJECT}.set_properties", instance=path + ".Body",
                            result=sync.editor.call(OBJECT, "set_properties", instance=dict(refPath=path + ".Body"),
                                                    values=json.dumps(dict(OverrideMaterials=[dict(refPath=STONE)]))))
    res["house_after_user_edit"] = sync.body_material(path)
    res["capture_user_edit"] = sync.capture(store.effective(a.world)["world_size_m"], "overview", str(OUT / "user_edit_overview.png"))
    preview = pull_editor_edits(store, sync, a.world, "preview")
    save("pull_preview.json", preview)
    applied = pull_editor_edits(store, sync, a.world, "apply")
    save("pull_apply.json", applied)
    res["pull"] = dict(proposals=preview["proposals"], skipped=preview["skipped"], recorded=len(applied["recorded"]),
                       overrides_after=store.overrides(a.world))
    rev = store.revision(a.world)
    patch = store.patch(a.world, rev, json.loads(OPS.read_text(encoding="utf-8")), "apply")
    save("patch_r2.json", patch)
    res["patch"] = dict(applied=patch.get("applied"), new_revision=patch.get("new_revision"),
                        updated=[u["id"] for u in patch.get("updated", [])], conflicts=patch.get("conflicts"),
                        preserved_user_overrides=patch.get("preserved_user_overrides"))
    scene2 = store.effective(a.world)
    r2 = sync.sync(scene2)
    save("sync_r2.json", r2)
    res["sync_r2"] = dict(applied=r2["applied"], verified=r2["verified"], wall_s=r2["wall_s"])
    res["house_scene_material_type_r2"] = next(e["material_type"] for e in scene2["entities"] if e["id"] == TARGET)
    path2 = dict(sync.labels())[TARGET]
    res["house_actor_same"] = path2 == path
    res["house_after_r2_sync"] = sync.body_material(path2)
    res["edit_survived"] = res["house_after_r2_sync"] == STONE and res["house_scene_material_type_r2"] == "stone"
    res["capture_r2"] = sync.capture(scene2["world_size_m"], "overview", str(OUT / "r2_overview.png"))
    res["total_s"] = round(time.perf_counter() - t0, 3)
    save("results.json", res)
    print(json.dumps({k: res[k] for k in ("house_before", "house_after_user_edit", "pull", "patch", "sync_r2",
                                         "house_after_r2_sync", "house_actor_same", "edit_survived", "total_s")}, indent=1))


if __name__ == "__main__":
    main()
