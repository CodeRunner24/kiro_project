"""Import the CC0 Kenney GLB models into /Game/SketchWorld/Kenney (editor only).
Run: UnrealEditor-Cmd <uproject> -run=pythonscript -script=<this file>
"""
import json
import os

import unreal

SRC = r"D:\sketchworld_models\assets\kenney_nature"
DST = "/Game/SketchWorld/Kenney"
man = json.load(open(os.path.join(SRC, "manifest.json"), encoding="utf-8"))
tools = unreal.AssetToolsHelpers.get_asset_tools()
tasks = []
for key, info in man["picked"].items():
    t = unreal.AssetImportTask()
    t.filename = info["file"]; t.destination_path = DST; t.automated = True; t.save = True; t.replace_existing = True
    tasks.append(t)
tools.import_asset_tasks(tasks)
report = {}
for key, info in man["picked"].items():
    found = [p for p in unreal.EditorAssetLibrary.list_assets(DST, recursive=True, include_folder=False)
             if p.split("/")[-1].split(".")[0].lower() in (info["model"].lower(), info["model"].lower().replace("-", "_"))]
    meshes = [p for p in found if isinstance(unreal.load_asset(p), unreal.StaticMesh)]
    if meshes:
        m = unreal.load_asset(meshes[0]); b = m.get_bounding_box()
        report[key] = dict(asset=meshes[0].split(".")[0], size_cm=[round(b.max.x - b.min.x, 1), round(b.max.y - b.min.y, 1), round(b.max.z - b.min.z, 1)])
    else:
        report[key] = dict(asset=None, found=found)
unreal.log("SKETCH_ASSETS " + json.dumps(report))
open(os.path.join(SRC, "unreal_import.json"), "w", encoding="utf-8").write(json.dumps(report, indent=2))
