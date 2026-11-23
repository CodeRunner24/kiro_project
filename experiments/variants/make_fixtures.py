"""R-19b fixtures (hand-written layouts, not extracted from a drawing):
- variants_v1.json: every variant value except three terrain values (the automation test switches the terrain through them) and
  every new type (meadow/field/sand regions, windmill/watermill/well/campfire/tent/lamp/stall props).
- drawing_3_variants.json: drawing_3 with look-only variants and three NoCollision additions (meadow, campfire, lamp)
  away from the route, for the 'outcome unchanged' playtest.
"""
import copy
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SCENES = ROOT / "unreal/SketchWorld/Content/Scenes"
sys.path.insert(0, str(ROOT / "scripts"))
from kiro_checks import validate_scene  # noqa: E402


def ent(i, t, c, s, mat, **kw):
    return dict(id=i, type=t, center_m=[c[0], c[1], 0.0], size_m=list(s), material_type=mat, **kw)


def road(i, y, variant):
    return ent(i, "road", (61.5, y), (33, 3, 0.04), "mud", path_m=[[45, y], [78, y]], width_m=3.0, variant=variant)


v1 = dict(schema_version=3, scene_revision=1, base_revision=0, units="meters", world_size_m=[80.0, 60.0], original_prompt="",
          description="R-19b variants and new types (hand-written fixture)", entities=[
              ent("terrain_1", "terrain", (40, 30), (80, 60, 1), "grass", variant="meadow_flowers"),
              ent("river_1", "river", (40, 30), (6, 60, 0.2), "water"),
              ent("bridge_wood", "bridge", (40, 26), (10, 3, 0.4), "wood", variant="wood"),
              ent("bridge_stone", "bridge", (40, 56), (10, 3, 0.4), "wood", variant="stone"),
              ent("forest_oak", "forest", (8, 8), (10, 8, 6), "grass", variant="oak"),
              ent("forest_pine", "forest", (20, 8), (10, 8, 6), "grass", variant="pine"),
              ent("forest_autumn", "forest", (31, 8), (8, 8, 6), "grass", variant="autumn"),
              ent("forest_mixed", "forest", (8, 20), (10, 8, 6), "grass", variant="mixed"),
              ent("meadow_lawn", "meadow", (20, 20), (8, 8, 0.02), "grass", variant="lawn"),
              ent("meadow_flowers", "meadow", (31, 20), (8, 8, 0.02), "grass", variant="meadow_flowers",
                  outline_m=[[27, 16], [35, 17], [34, 24], [28, 23]]),
              ent("meadow_dry", "meadow", (8, 32), (8, 8, 0.02), "grass", variant="dry_grass"),
              ent("meadow_autumn", "meadow", (20, 32), (8, 8, 0.02), "grass", variant="autumn"),
              ent("field_1", "field", (31, 32), (8, 8, 0.02), "mud"),
              ent("sand_1", "sand", (8, 44), (8, 8, 0.02), "mud"),
              ent("windmill_1", "windmill", (20, 46), (5, 5, 8), "wood"),
              ent("well_1", "well", (31, 46), (2, 2, 2.5), "stone"),
              ent("campfire_1", "campfire", (8, 54), (1.5, 1.5, 1), "stone"),
              ent("lamp_1", "lamp", (14, 54), (1, 1, 3), "wood"),
              ent("house_wood", "house", (50, 8), (6, 5, 3), "brick", variant="wood"),
              ent("house_stone", "house", (60, 8), (6, 5, 3), "brick", variant="stone"),
              ent("house_brick", "house", (70, 8), (6, 5, 3), "wood", variant="brick"),
              ent("tower_square", "tower", (52, 20), (4, 4, 7), "stone", variant="stone_square"),
              ent("tower_hex", "tower", (64, 20), (4, 4, 7), "stone", variant="hexagon"),
              road("road_dirt", 32, "dirt"), road("road_cobble", 38, "cobble"),
              ent("tent_1", "tent", (50, 48), (4, 4, 3), "wood"),
              ent("stall_1", "stall", (60, 48), (3, 3, 2.5), "wood"),
              ent("watermill_1", "watermill", (72, 48), (5, 5, 5), "wood"),
          ], route_m=[[4, 26], [34, 26], [46, 26], [76, 26]])

d3 = json.loads((SCENES / "drawing_3.json").read_text(encoding="utf-8"))
d3v = copy.deepcopy(d3)
d3v["description"] = "drawing_3 with look-only variants and NoCollision additions (R-19b, hand-edited copy)"
look = dict(terrain_1="dry_grass", forest_1="autumn", house_1="stone", bridge_1="stone", road_1="cobble", tower_1="hexagon")
for e in d3v["entities"]:
    if e["id"] in look:
        e["variant"] = look[e["id"]]
d3v["entities"] += [ent("meadow_1", "meadow", (72, 32), (8, 6, 0.02), "grass", variant="meadow_flowers"),
                    ent("campfire_1", "campfire", (30, 54), (1.5, 1.5, 1), "stone"),
                    ent("lamp_1", "lamp", (10, 52), (1, 1, 3), "wood")]

for name, scene in (("variants_v1", v1), ("drawing_3_variants", d3v)):
    err = validate_scene(scene)
    if err:
        sys.exit(f"{name}: {err}")
    (SCENES / f"{name}.json").write_text(json.dumps(scene, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(name, len(scene["entities"]), "entities, valid")
