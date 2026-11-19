"""Read-only diagnosis of the white tower (R-16): what materials the tower meshes and M_Stone really have.
Run: UnrealEditor-Cmd <uproject> -run=pythonscript -script=<this file>   (does not modify or save any asset)
"""
import json
import os

import unreal

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "artifacts", "tower_inspect.json")
mel = unreal.MaterialEditingLibrary
sms = unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem) or unreal.EditorStaticMeshLibrary  # subsystem is None in a commandlet


def describe_material(m):
    d = dict(path=m.get_path_name(), cls=m.get_class().get_name())
    if isinstance(m, unreal.MaterialInstance):
        d["parent"] = m.get_editor_property("parent").get_path_name() if m.get_editor_property("parent") else None
        d["textures"] = {str(n): (mel.get_material_instance_texture_parameter_value(m, n).get_path_name()
                                  if mel.get_material_instance_texture_parameter_value(m, n) else None)
                         for n in mel.get_texture_parameter_names(m)}
        d["vectors"] = {str(n): str(mel.get_material_instance_vector_parameter_value(m, n)) for n in mel.get_vector_parameter_names(m)}
    if isinstance(m, unreal.Material):
        node = mel.get_material_property_input_node(m, unreal.MaterialProperty.MP_BASE_COLOR)
        d["base_color_node"] = node.get_class().get_name() if node else None
        if isinstance(node, unreal.MaterialExpressionConstant3Vector):
            d["base_color"] = str(node.get_editor_property("constant"))
        if isinstance(node, unreal.MaterialExpressionTextureSample):
            t = node.get_editor_property("texture")
            d["base_color_texture"] = t.get_path_name() if t else None
        d["num_expressions"] = mel.get_num_material_expressions(m)
    return d


report = {}
for key, path in {"tower": "/Game/SketchWorld/Kenney/tower-square-base/StaticMeshes/tower-square-base",
                  "tower_roof": "/Game/SketchWorld/Kenney/tower-hexagon-roof/StaticMeshes/tower-hexagon-roof",
                  "rock": "/Game/SketchWorld/Kenney/rock_largeA/StaticMeshes/rock_largeA"}.items():
    mesh = unreal.load_asset(path)
    mats = [mesh.get_material(i) for i in range(len(mesh.get_editor_property("static_materials")))]
    report[key] = dict(mesh=path, uv_channels=sms.get_num_uv_channels(mesh, 0), materials=[describe_material(m) for m in mats if m])
for name in ("M_Stone", "M_Grass", "M_Water", "M_Wood", "M_Roof"):
    report[name] = describe_material(unreal.load_asset(f"/Game/SketchWorld/Materials/{name}"))
for tex in ("/Game/SketchWorld/Kenney/tower-square-base/Textures/colormap", "/Game/SketchWorld/Kenney/tower-hexagon-roof/Textures/colormap"):
    t = unreal.load_asset(tex)
    report[tex] = dict(size=[t.blueprint_get_size_x(), t.blueprint_get_size_y()], srgb=t.get_editor_property("srgb")) if t else None
os.makedirs(os.path.dirname(OUT), exist_ok=True)
open(OUT, "w", encoding="utf-8").write(json.dumps(report, indent=2))
unreal.log("SKETCH_TOWER_INSPECT " + OUT)
