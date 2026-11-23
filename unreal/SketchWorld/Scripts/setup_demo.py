"""Run with UnrealEditor-Cmd -run=pythonscript -script=<this file>."""
import unreal

ROOT = '/Game/SketchWorld'
colors = {
    'Grass': (0.16, 0.38, 0.12), 'Water': (0.025, 0.28, 0.52),
    'Brick': (0.52, 0.23, 0.12), 'Wood': (0.40, 0.23, 0.08),
    'Mud': (0.16, 0.09, 0.04), 'Stone': (0.35, 0.38, 0.40),
    'Roof': (0.32, 0.055, 0.025), 'Leaves': (0.035, 0.17, 0.03),
}
tools = unreal.AssetToolsHelpers.get_asset_tools()
for name, color in colors.items():
    path = f'{ROOT}/Materials/M_{name}'
    if unreal.EditorAssetLibrary.does_asset_exist(path):
        unreal.log(f'SKETCH_SETUP existing {path}')
        continue
    material = tools.create_asset(f'M_{name}', f'{ROOT}/Materials', unreal.Material, unreal.MaterialFactoryNew())
    node = unreal.MaterialEditingLibrary.create_material_expression(material, unreal.MaterialExpressionConstant3Vector)
    node.set_editor_property('constant', unreal.LinearColor(*color, 1.0))
    unreal.MaterialEditingLibrary.connect_material_property(node, '', unreal.MaterialProperty.MP_BASE_COLOR)
    rough = unreal.MaterialEditingLibrary.create_material_expression(material, unreal.MaterialExpressionConstant)
    rough.set_editor_property('r', 0.8)
    unreal.MaterialEditingLibrary.connect_material_property(rough, '', unreal.MaterialProperty.MP_ROUGHNESS)
    unreal.MaterialEditingLibrary.recompile_material(material)
    unreal.EditorAssetLibrary.save_loaded_asset(material)
    unreal.log(f'SKETCH_SETUP created {path}')

world = unreal.EditorLoadingAndSavingUtils.new_blank_map(False)
subsystem = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
builder_class = unreal.load_class(None, '/Script/SketchWorld.SketchWorldBuilder')
builder = subsystem.spawn_actor_from_class(builder_class, unreal.Vector())
builder.set_actor_label('JSON World Builder — select Details buttons or press R in Play')
subsystem.spawn_actor_from_class(unreal.PlayerStart, unreal.Vector(1000, 3750, 100))
sun = subsystem.spawn_actor_from_class(unreal.DirectionalLight, unreal.Vector(5000, 3750, 5000), unreal.Rotator(-50, -30, 0))
sun.light_component.set_editor_property('intensity', 5.0)
sun.light_component.set_editor_property('atmosphere_sun_light', True)  # drives the SkyAtmosphere colour
sky = subsystem.spawn_actor_from_class(unreal.SkyLight, unreal.Vector(5000, 3750, 1000))
sky.light_component.set_editor_property('intensity', 1.0)
sky.light_component.set_editor_property('real_time_capture', True)
subsystem.spawn_actor_from_class(unreal.ExponentialHeightFog, unreal.Vector(5000, 3750, 0))
subsystem.spawn_actor_from_class(unreal.SkyAtmosphere, unreal.Vector())
camera = subsystem.spawn_actor_from_class(unreal.CameraActor, unreal.Vector(5000, 3750, 10000), unreal.Rotator(-90, -90, 0))
camera.set_actor_label('Overview Camera')
camera.camera_component.set_editor_property('projection_mode', unreal.CameraProjectionMode.ORTHOGRAPHIC)
camera.camera_component.set_editor_property('ortho_width', 11000.0)
camera.camera_component.set_editor_property('aspect_ratio', 4.0 / 3.0)
camera.camera_component.set_editor_property('constrain_aspect_ratio', True)
unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).set_level_viewport_camera_info(unreal.Vector(-1500, -2500, 9000), unreal.Rotator(-47, 45, 0))
if not unreal.EditorLoadingAndSavingUtils.save_map(world, f'{ROOT}/Maps/Demo'):
    raise RuntimeError('Map save failed')
unreal.log('SKETCH_SETUP SUCCESS: materials and map saved; geometry loads from JSON at BeginPlay')
