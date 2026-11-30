"""Import the CC0 Kenney models for R-19b variants and props into /Game/SketchWorld/Kenney/<model> (editor only).
Run: UnrealEditor-Cmd <uproject> -run=pythonscript -script=<this file>   (mvp.ps1 -Action ImportVariants)
Source: staged mirror D:\\sketchworld_models\\assets\\kenney_mirror\\3d (shorepine/kenney @3694c687, CC0 License.txt per kit).
Kit models that use Textures/colormap.png get that texture bound to BaseColorTexture (the glTF import leaves a white placeholder).
R-32: env SKETCH_IMPORT_SET=graveyard imports the Graveyard Kit models of the 'haunted' variant instead (and creates the
M_Haunted ground material); env SKETCH_IMPORT_OUT sets the JSON report path (default Validation/import_variants.json).
mvp.ps1 sets both from -ImportSet / -ImportOut.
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
WORLD_DRESSING = {
    "stall_green": "fantasy-town/stall-green",
    "stall_plain": "fantasy-town/stall",
    "market_bench": "fantasy-town/stall-bench",
    "market_cart": "fantasy-town/cart",
    "well_stone": "fantasy-town/fountain-round",
    "tent_open": "nature/tent_detailedOpen",
    "tent_small": "nature/tent_smallClosed",
    "river_grass": "nature/grass_leafsLarge",
    "pine_wide": "nature/tree_pineDefaultB",
    "oak_dark": "nature/tree_oak_dark",
    "rock_round": "nature/rock_largeB",
    "rock_slab": "nature/rock_largeD",
}
GRAVEYARD = {  # R-32 haunted variant (Kenney Graveyard Kit, CC0)
    "tree_haunted": "graveyard/pine-crooked", "tree_haunted_alt": "graveyard/pine-fall-crooked",
    "pumpkin": "graveyard/pumpkin", "pumpkin_carved": "graveyard/pumpkin-carved",
    "gravestone": "graveyard/gravestone-round", "gravestone_cross": "graveyard/gravestone-cross",
    "lantern_candle": "graveyard/lantern-candle",
}
HAUNTED_RGB = (0.035, 0.05, 0.03)  # M_Haunted: dark desaturated grass
SET = os.environ.get("SKETCH_IMPORT_SET") or "variants"
SETS = {"variants": MODELS, "graveyard": GRAVEYARD, "world_dressing": WORLD_DRESSING}
if SET not in SETS:
    raise RuntimeError(f"Unknown import set {SET!r}. Choose {', '.join(SETS)}")
SELECTED = SETS[SET]
OUT = os.environ.get("SKETCH_IMPORT_OUT") or os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "Validation", "import_variants.json")
tools = unreal.AssetToolsHelpers.get_asset_tools()
mel = unreal.MaterialEditingLibrary
tasks = []
for key, rel in SELECTED.items():
    t = unreal.AssetImportTask()
    t.filename = os.path.join(MIRROR, rel.replace("/", os.sep) + ".glb"); t.destination_path = DST
    t.automated = True; t.save = True; t.replace_existing = True
    tasks.append(t)
tools.import_asset_tasks(tasks)
report = {}
for key, rel in SELECTED.items():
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
if SET == "graveyard":  # same flat-colour pattern as the R-19b variant materials in setup_visuals.py
    path = "/Game/SketchWorld/Materials/M_Haunted"
    m = unreal.load_asset(path) if unreal.EditorAssetLibrary.does_asset_exist(path) else \
        tools.create_asset("M_Haunted", "/Game/SketchWorld/Materials", unreal.Material, unreal.MaterialFactoryNew())
    mel.delete_all_material_expressions(m)
    c3 = mel.create_material_expression(m, unreal.MaterialExpressionConstant3Vector, -400, 0)
    c3.set_editor_property("constant", unreal.LinearColor(*HAUNTED_RGB, 1.0))
    c1 = mel.create_material_expression(m, unreal.MaterialExpressionConstant, -400, 200)
    c1.set_editor_property("r", 0.95)
    mel.connect_material_property(c3, "", unreal.MaterialProperty.MP_BASE_COLOR)
    mel.connect_material_property(c1, "", unreal.MaterialProperty.MP_ROUGHNESS)
    mel.recompile_material(m)
    report["M_Haunted"] = dict(material=path, base_color_linear=list(HAUNTED_RGB), roughness=0.95,
                               saved=bool(unreal.EditorAssetLibrary.save_loaded_asset(m)))
os.makedirs(os.path.dirname(os.path.abspath(OUT)), exist_ok=True)
open(OUT, "w", encoding="utf-8").write(json.dumps(report if SET == "variants" else dict(set=SET, models=report), indent=2))
unreal.log("SKETCH_VARIANTS DONE " + str(sum(1 for v in report.values() if v.get("static_meshes"))) + "/" + str(len(SELECTED)))
