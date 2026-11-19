"""Import the CC0 Kenney mini-character (skeletal mesh + skeleton + animations) for the visible RL tester (R-16).
Run: UnrealEditor-Cmd <uproject> -run=pythonscript -script=<this file>   (mvp.ps1 -Action ImportCharacter)
Source: Kenney Mini Characters (CC0) from the staged mirror. Logs every imported asset path with its class.
"""
import json
import os

import unreal

SRC = r"D:\sketchworld_models\assets\kenney_mirror\3d\mini-characters\character-male-a.glb"
DST = "/Game/SketchWorld/Kenney/mini_character"
if not os.path.isfile(SRC):
    raise RuntimeError(f"missing {SRC}")
task = unreal.AssetImportTask()
task.filename = SRC; task.destination_path = DST; task.automated = True; task.save = True; task.replace_existing = True
unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
report = dict(source=SRC, destination=DST, imported_object_paths=[str(p) for p in task.get_editor_property("imported_object_paths")], assets={})
for path in unreal.EditorAssetLibrary.list_assets(DST, recursive=True, include_folder=False):
    a = unreal.load_asset(path)
    report["assets"].setdefault(a.get_class().get_name(), []).append(path)
for path in report["assets"].get("AnimSequence", []):
    a = unreal.load_asset(path)
    unreal.log(f"SKETCH_CHARACTER anim {path} length {a.get_play_length():.3f} s")
# The glTF import leaves BaseColorTexture on Interchange's white placeholder (same as the Castle Kit, see setup_visuals.py).
mel = unreal.MaterialEditingLibrary
for mi_path in report["assets"].get("MaterialInstanceConstant", []):
    mi = unreal.load_asset(mi_path)
    tex_path = mi_path.split("/Materials/")[0] + "/Textures/colormap"
    tex = unreal.load_asset(tex_path)
    if tex:
        mel.set_material_instance_texture_parameter_value(mi, "BaseColorTexture", tex)
        mel.update_material_instance(mi)
        unreal.EditorAssetLibrary.save_loaded_asset(mi)
        bound = mel.get_material_instance_texture_parameter_value(mi, "BaseColorTexture")
        report.setdefault("bound_textures", {})[mi_path] = bound.get_path_name() if bound else None
        unreal.log(f"SKETCH_CHARACTER {mi_path} BaseColorTexture = {report['bound_textures'][mi_path]}")
report["counts"] = {k: len(v) for k, v in report["assets"].items()}
unreal.log("SKETCH_CHARACTER " + json.dumps(report["counts"]))
out = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "Validation", "import_character.json")
os.makedirs(os.path.dirname(out), exist_ok=True)
open(out, "w", encoding="utf-8").write(json.dumps(report, indent=2))
