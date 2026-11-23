"""Create the translucent ghost material for the R-31 ghost replays: /Game/SketchWorld/Materials/M_Ghost.
Run: UnrealEditor-Cmd <uproject> -run=pythonscript -script=<this file>   (mvp.ps1 -Action GhostMaterial)
Vector parameter 'Tint' (base colour Tint^2.5, 0.35 x that as emissive glow), scalar parameter 'Opacity' (default 0.45).
"""
import json
import os

import unreal

FOLDER, NAME = "/Game/SketchWorld/Materials", "M_Ghost"
PATH = f"{FOLDER}/{NAME}"
lib, mel = unreal.EditorAssetLibrary, unreal.MaterialEditingLibrary
if lib.does_asset_exist(PATH):
    lib.delete_asset(PATH)
m = unreal.AssetToolsHelpers.get_asset_tools().create_asset(NAME, FOLDER, unreal.Material, unreal.MaterialFactoryNew())
m.set_editor_property("blend_mode", unreal.BlendMode.BLEND_TRANSLUCENT)
m.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_DEFAULT_LIT)
m.set_editor_property("used_with_skeletal_mesh", True)
tint = mel.create_material_expression(m, unreal.MaterialExpressionVectorParameter, -700, 0)
tint.set_editor_property("parameter_name", "Tint")
tint.set_editor_property("default_value", unreal.LinearColor(0.55, 0.95, 1.0, 1.0))
opacity = mel.create_material_expression(m, unreal.MaterialExpressionScalarParameter, -700, 300)
opacity.set_editor_property("parameter_name", "Opacity")
opacity.set_editor_property("default_value", 0.45)
# Tint^2.5 deepens pale tints, so ghosts read as coloured, not white, in bright sunlight.
deep = mel.create_material_expression(m, unreal.MaterialExpressionPower, -500, 0)
deep.set_editor_property("const_exponent", 2.5)
mel.connect_material_expressions(tint, "", deep, "Base")
glow = mel.create_material_expression(m, unreal.MaterialExpressionMultiply, -350, 150)
glow.set_editor_property("const_b", 0.35)
mel.connect_material_expressions(deep, "", glow, "A")
mel.connect_material_property(deep, "", unreal.MaterialProperty.MP_BASE_COLOR)
mel.connect_material_property(glow, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)
mel.connect_material_property(opacity, "", unreal.MaterialProperty.MP_OPACITY)
mel.recompile_material(m)
saved = lib.save_asset(PATH)
report = dict(asset=PATH, saved=bool(saved), blend_mode=str(m.get_editor_property("blend_mode")), opacity=0.45)
unreal.log("SKETCH_GHOST_MATERIAL " + json.dumps(report))
out = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "Validation", "make_ghost_material.json")
os.makedirs(os.path.dirname(out), exist_ok=True)
open(out, "w", encoding="utf-8").write(json.dumps(report, indent=2))
