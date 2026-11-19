"""World look (R-16). Run with UnrealEditor-Cmd -run=pythonscript -script=<this file>  (mvp.ps1 -Action Visuals).

Updates existing assets only; it never creates or saves a new map:
- M_Water: deeper blue, low roughness, slight emissive.
- M_Grass: two greens blended by world-position noise (~20 m patches).
- M_Stone: mid grey (tower body, windows, start pad). M_Sand (created if missing): bank strips.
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
mel.connect_material_property(const3(water, (0.004, 0.06, 0.16)), '', MP.MP_BASE_COLOR)
mel.connect_material_property(const1(water, 0.08), '', MP.MP_ROUGHNESS)
mel.connect_material_property(const1(water, 0.9, y=300), '', MP.MP_SPECULAR)
mel.connect_material_property(const3(water, (0.0, 0.012, 0.035), y=400), '', MP.MP_EMISSIVE_COLOR)
save(water)

grass = unreal.load_asset(f'{ROOT}/Materials/M_Grass')
mel.delete_all_material_expressions(grass)
noise = mel.create_material_expression(grass, unreal.MaterialExpressionNoise, -700, 200)  # Position defaults to world position
noise.set_editor_property('scale', 0.0005)  # ~20 m patches: smaller patches tiled visibly in the 80 m renders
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

stone = unreal.load_asset(f'{ROOT}/Materials/M_Stone')  # mid grey: the old 0.35-0.40 linear grey rendered near-white
mel.delete_all_material_expressions(stone)
mel.connect_material_property(const3(stone, (0.11, 0.115, 0.12)), '', MP.MP_BASE_COLOR)
mel.connect_material_property(const1(stone, 0.85), '', MP.MP_ROUGHNESS)
save(stone)

sand_path = f'{ROOT}/Materials/M_Sand'  # river/lake bank strips (visual only); a material asset, not a map
sand = unreal.load_asset(sand_path) if unreal.EditorAssetLibrary.does_asset_exist(sand_path) else \
    unreal.AssetToolsHelpers.get_asset_tools().create_asset('M_Sand', f'{ROOT}/Materials', unreal.Material, unreal.MaterialFactoryNew())
mel.delete_all_material_expressions(sand)
mel.connect_material_property(const3(sand, (0.42, 0.34, 0.20)), '', MP.MP_BASE_COLOR)
mel.connect_material_property(const1(sand, 0.95), '', MP.MP_ROUGHNESS)
save(sand)

# R-19b variant materials (created if missing, flat colours; app-owned, never named by scene JSON).
VARIANT_COLORS = {'M_Lawn': (0.07, 0.30, 0.04), 'M_Meadow': (0.20, 0.36, 0.07), 'M_DryGrass': (0.40, 0.33, 0.12),
                  'M_Autumn': (0.38, 0.17, 0.04), 'M_Field': (0.50, 0.38, 0.10), 'M_Cobble': (0.07, 0.065, 0.06)}
for name, rgb in VARIANT_COLORS.items():
    path = f'{ROOT}/Materials/{name}'
    m = unreal.load_asset(path) if unreal.EditorAssetLibrary.does_asset_exist(path) else \
        unreal.AssetToolsHelpers.get_asset_tools().create_asset(name, f'{ROOT}/Materials', unreal.Material, unreal.MaterialFactoryNew())
    mel.delete_all_material_expressions(m)
    mel.connect_material_property(const3(m, rgb), '', MP.MP_BASE_COLOR)
    mel.connect_material_property(const1(m, 0.9), '', MP.MP_ROUGHNESS)
    save(m)
flame_path = f'{ROOT}/Materials/M_Flame'
flame = unreal.load_asset(flame_path) if unreal.EditorAssetLibrary.does_asset_exist(flame_path) else \
    unreal.AssetToolsHelpers.get_asset_tools().create_asset('M_Flame', f'{ROOT}/Materials', unreal.Material, unreal.MaterialFactoryNew())
mel.delete_all_material_expressions(flame)
mel.connect_material_property(const3(flame, (1.0, 0.35, 0.05)), '', MP.MP_BASE_COLOR)
mel.connect_material_property(const3(flame, (4.0, 1.2, 0.15), y=300), '', MP.MP_EMISSIVE_COLOR)
save(flame)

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
