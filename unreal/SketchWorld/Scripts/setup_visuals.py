"""World look (R-16). Run with UnrealEditor-Cmd -run=pythonscript -script=<this file>  (mvp.ps1 -Action Visuals).

Updates existing assets only; it never creates or saves a new map:
- M_Water: deeper blue, low roughness, slight emissive.
- M_Grass: two greens blended by world-position noise (~7 m patches).
- Castle Kit tower meshes: bind the imported colormap texture to BaseColorTexture. The glTF import left the
  instance on Interchange's T_White_srgb, which is why towers rendered white.
"""
import unreal

ROOT = '/Game/SketchWorld'
mel = unreal.MaterialEditingLibrary
MP = unreal.MaterialProperty


def const3(material, rgb, x=-400, y=0):
    node = mel.create_material_expression(material, unreal.MaterialExpressionConstant3Vector, x, y)
    node.set_editor_property('constant', unreal.LinearColor(*rgb, 1.0))
    return node


def const1(material, value, x=-400, y=200):
    node = mel.create_material_expression(material, unreal.MaterialExpressionConstant, x, y)
    node.set_editor_property('r', value)
    return node


def save(material):
    mel.recompile_material(material)
    if not unreal.EditorAssetLibrary.save_loaded_asset(material):
        raise RuntimeError(f'save failed: {material.get_path_name()}')
    unreal.log(f'SKETCH_VISUALS updated {material.get_path_name()}')


water = unreal.load_asset(f'{ROOT}/Materials/M_Water')
mel.delete_all_material_expressions(water)
mel.connect_material_property(const3(water, (0.008, 0.10, 0.26)), '', MP.MP_BASE_COLOR)
mel.connect_material_property(const1(water, 0.08), '', MP.MP_ROUGHNESS)
mel.connect_material_property(const1(water, 0.9, y=300), '', MP.MP_SPECULAR)
mel.connect_material_property(const3(water, (0.0, 0.012, 0.035), y=400), '', MP.MP_EMISSIVE_COLOR)
save(water)

grass = unreal.load_asset(f'{ROOT}/Materials/M_Grass')
mel.delete_all_material_expressions(grass)
noise = mel.create_material_expression(grass, unreal.MaterialExpressionNoise, -700, 200)  # Position defaults to world position
noise.set_editor_property('scale', 0.0015)
noise.set_editor_property('levels', 3)
noise.set_editor_property('output_min', 0.0)
noise.set_editor_property('output_max', 1.0)
lerp = mel.create_material_expression(grass, unreal.MaterialExpressionLinearInterpolate, -300, 0)
mel.connect_material_expressions(const3(grass, (0.12, 0.31, 0.08), -700, -200), '', lerp, 'A')
mel.connect_material_expressions(const3(grass, (0.21, 0.43, 0.13), -700, 0), '', lerp, 'B')
mel.connect_material_expressions(noise, '', lerp, 'Alpha')
mel.connect_material_property(lerp, '', MP.MP_BASE_COLOR)
mel.connect_material_property(const1(grass, 0.9, y=400), '', MP.MP_ROUGHNESS)
save(grass)

for kit_model in ('tower-square-base', 'tower-hexagon-roof'):
    mi = unreal.load_asset(f'{ROOT}/Kenney/{kit_model}/Materials/colormap')
    tex = unreal.load_asset(f'{ROOT}/Kenney/{kit_model}/Textures/colormap')
    if not mi or not tex:
        raise RuntimeError(f'missing colormap material or texture for {kit_model}')
    mel.set_material_instance_texture_parameter_value(mi, 'BaseColorTexture', tex)
    mel.update_material_instance(mi)
    bound = mel.get_material_instance_texture_parameter_value(mi, 'BaseColorTexture')
    if not unreal.EditorAssetLibrary.save_loaded_asset(mi):
        raise RuntimeError(f'save failed: {mi.get_path_name()}')
    unreal.log(f'SKETCH_VISUALS {kit_model} BaseColorTexture = {bound.get_path_name() if bound else None}')

unreal.log('SKETCH_VISUALS SUCCESS')
