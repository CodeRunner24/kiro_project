"""Import the CC0 Kenney models for R-19b variants and props into /Game/SketchWorld/Kenney/<model> (editor only).
Run: UnrealEditor-Cmd <uproject> -run=pythonscript -script=<this file>   (mvp.ps1 -Action ImportVariants)
Source: staged mirror D:\\sketchworld_models\\assets\\kenney_mirror\\3d (shorepine/kenney @3694c687, CC0 License.txt per kit).
Kit models that use Textures/colormap.png get that texture bound to BaseColorTexture (the glTF import leaves a white placeholder).
"""
import hashlib
import json
import os

import unreal

MIRROR = r"D:\sketchworld_models\assets\kenney_mirror\3d"
DST = "/Game/SketchWorld/Kenney"
MODELS = {  # catalog key -> kit/model (keys match AssetCatalog() in SketchEntity.cpp)
    "tree_fall": "nature/tree_oak_fall", "tree_fall_alt": "nature/tree_default_fall",
    "flower_yellow": "nature/flower_yellowA", "flower_purple": "nature/flower_purpleA", "wheat": "nature/crops_wheatStageB",
    "campfire": "nature/campfire_stones", "tower_hex": "castle/tower-hexagon-base",
    "windmill": "fantasy-town/windmill", "watermill": "fantasy-town/watermill", "lamp": "fantasy-town/lantern",
    "stall": "fantasy-town/stall-red", "tent": "nature/tent_detailedClosed",  # survival/tent rendered as a bare frame
}
tools = unreal.AssetToolsHelpers.get_asset_tools()
mel = unreal.MaterialEditingLibrary
tasks = []
for key, rel in MODELS.items():
    t = unreal.AssetImportTask()
    t.filename = os.path.join(MIRROR, rel.replace("/", os.sep) + ".glb"); t.destination_path = DST
    t.automated = True; t.save = True; t.replace_existing = True
    tasks.append(t)
tools.import_asset_tasks(tasks)
report = {}
for key, rel in MODELS.items():
    model = rel.split("/")[1]; folder = f"{DST}/{model}"; src = os.path.join(MIRROR, rel.replace("/", os.sep) + ".glb")
    assets = unreal.EditorAssetLibrary.list_assets(folder, recursive=True, include_folder=False)
    meshes = [p for p in assets if isinstance(unreal.load_asset(p), unreal.StaticMesh)]
    info = dict(kit=rel.split("/")[0], model=model, source=src, bytes=os.path.getsize(src),
                sha256=hashlib.sha256(open(src, "rb").read()).hexdigest(), static_meshes=[p.split(".")[0] for p in meshes])
    if meshes:
        b = unreal.load_asset(meshes[0]).get_bounding_box()
        info["size_cm"] = [round(b.max.x - b.min.x, 1), round(b.max.y - b.min.y, 1), round(b.max.z - b.min.z, 1)]
    tex = unreal.load_asset(f"{folder}/Textures/colormap") if unreal.EditorAssetLibrary.does_asset_exist(f"{folder}/Textures/colormap") else None
    if tex:
        for p in assets:
            mi = unreal.load_asset(p)
            if isinstance(mi, unreal.MaterialInstanceConstant):
                mel.set_material_instance_texture_parameter_value(mi, "BaseColorTexture", tex)
                mel.update_material_instance(mi); unreal.EditorAssetLibrary.save_loaded_asset(mi)
                info.setdefault("bound_colormap", []).append(p.split(".")[0])
    report[key] = info
    unreal.log(f"SKETCH_VARIANTS {key} {json.dumps(info)}")
out = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "Validation", "import_variants.json")
open(out, "w", encoding="utf-8").write(json.dumps(report, indent=2))
unreal.log("SKETCH_VARIANTS DONE " + str(sum(1 for v in report.values() if v["static_meshes"])) + "/" + str(len(report)))
