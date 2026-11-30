"""Fast project checks used by Kiro hooks and by hand.

    python scripts/kiro_checks.py            # scene contract + all unit tests
    python scripts/kiro_checks.py --scenes   # scene contract only
    python scripts/kiro_checks.py --tests    # unit tests only

The scene check mirrors FSketchSceneParser::Parse in
unreal/SketchWorld/Source/SketchWorld/SceneDefinition.cpp. If the C++ rules
change, update validate_scene() in the same commit.
"""
import argparse
import copy
import glob
import json
import math
import os
import subprocess
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCENES = os.path.join(ROOT, "unreal", "SketchWorld", "Content", "Scenes", "*.json")
TEST_DIRS = [
    "apps/route_lab",
    "apps/world_mcp",
    "apps/sketch_to_world",
    "apps/studio",  # test_pipeline.py: pipeline.py imports cv2 and the apps modules, not Reflex
    "demo",  # R-27 recorded demo builder (stdlib only)
    "experiments/imagegen_probe",
    "experiments/rl_path",
    "experiments/rl_sensor",
    "experiments/sketch_revision",
]
TYPES = {"terrain", "river", "house", "bridge", "forest", "road", "rock", "fence", "lake", "tower", "hill",
         # R-19b: ground regions (visual layer on the terrain) and point props
         "meadow", "field", "sand", "windmill", "watermill", "well", "campfire", "tent", "lamp", "stall",
         "checkpoint", "collectible"}
_GROUND = ["lawn", "meadow_flowers", "dry_grass", "autumn", "haunted"]  # R-32: haunted
VARIANTS = {
    "terrain": _GROUND, "meadow": _GROUND, "forest": ["oak", "pine", "autumn", "mixed", "haunted"],
    "house": ["wood", "stone", "brick", "timber_gable", "stone_gable"], "bridge": ["wood", "stone"],
    "road": ["dirt", "cobble"], "tower": ["stone_square", "hexagon"],
    "stall": ["red_awning", "green_awning", "open_counter"], "tent": ["closed", "open", "compact"],
    "rock": ["round", "slab"],
}
YAW_TYPES = {"house", "bridge", "tower", "rock", "stall", "tent", "well", "campfire", "lamp", "windmill", "watermill"}
OUTLINE_TYPES = ("forest", "lake", "meadow", "field", "sand")
MATERIALS = {"grass", "water", "brick", "wood", "mud", "stone"}
EPS = 0.001


def _int_in(v, lo, hi):
    return isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v) and lo <= v <= hi and v == math.floor(v)


def _vec(obj, key, n):
    v = obj.get(key)
    if not isinstance(v, list) or len(v) != n:
        return None
    if not all(isinstance(x, (int, float)) and not isinstance(x, bool) and math.isfinite(x) for x in v):
        return None
    return [float(x) for x in v]


def _num(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v)


def _river_path_ok(s, e, w, z):
    """Schema 3 curved river (R-12): same rule as the river path_m block in SceneDefinition.cpp."""
    path, wd = e.get("path_m"), e.get("width_m")
    if s.get("schema_version") != 3 or not isinstance(path, list) or not 2 <= len(path) <= 200 or not _num(wd) or not 0.5 <= wd <= 200:
        return False
    prev = None
    for p in path:
        if not (isinstance(p, list) and len(p) == 2 and _num(p[0]) and _num(p[1]) and 0 <= p[0] <= w[0] and 0 <= p[1] <= w[1]
                and p[0] - wd / 2 > 0 and p[0] + wd / 2 < w[0] and (prev is None or p[1] > prev)):
            return False
        prev = p[1]
    xs = [p[0] for p in path]
    return path[0][1] <= EPS and path[-1][1] >= w[1] - EPS and z[0] >= (max(xs) - min(xs)) + wd - 0.01


def validate_scene(s):
    """Return None when valid, otherwise the first error (same order as C++)."""
    if not isinstance(s, dict):
        return "Invalid JSON object"
    if s.get("schema_version") not in (1, 2, 3) or s.get("units") != "meters" or not _int_in(s.get("scene_revision"), 1, 1_000_000) or not _int_in(s.get("base_revision"), 0, 1_000_000):
        return "Require schema_version 1, 2 or 3, units=meters, bounded integer revision/base_revision"
    w = _vec(s, "world_size_m", 2)
    if not w or not (10 <= w[0] <= 1000 and 10 <= w[1] <= 1000):
        return "MVP world_size_m must be 10..1000 meters per axis"
    ents = s.get("entities")
    if not isinstance(ents, list) or len(ents) > 100:
        return "Require entities array with at most 100 entities"
    ids, terrain, river = set(), [], []
    for e in ents:
        if not isinstance(e, dict):
            return "Entity must be object"
        eid, c, z = e.get("id"), _vec(e, "center_m", 3), _vec(e, "size_m", 3)
        if not isinstance(eid, str) or not eid or len(eid) > 64 or eid in ids or e.get("type") not in TYPES or e.get("material_type") not in MATERIALS or not c or not z:
            return f"Invalid/duplicate entity ID, type, material key, or numeric geometry ({eid!r})"
        yaw = e.get("yaw_deg", 0)
        if "yaw_deg" in e and (isinstance(yaw, bool) or not isinstance(yaw, (int, float)) or not math.isfinite(yaw)
                               or abs(yaw) > 180 or e["type"] not in YAW_TYPES):
            return f"yaw_deg must be -180..180 and belong to a rotatable entity ({eid})"
        co, si = abs(math.cos(math.radians(yaw))), abs(math.sin(math.radians(yaw)))
        hx, hy = (z[0] * co + z[1] * si) / 2, (z[0] * si + z[1] * co) / 2
        if min(z) <= 0 or max(z) > 1000 or abs(c[2]) > 100 or c[0] - hx < -EPS or c[1] - hy < -EPS or c[0] + hx > w[0] + EPS or c[1] + hy > w[1] + EPS:
            return f"Entity dimensions invalid or footprint outside declared world ({eid})"
        if e["type"] == "hill" and z[2] > 0.35 * min(z[0], z[1]):
            return f"Hill height must be at most 0.35 x its footprint so it stays walkable ({eid})"
        if e["type"] in ("road", "fence"):
            path, width = e.get("path_m"), e.get("width_m", 0.2 if e["type"] == "fence" else None)
            if (not isinstance(path, list) or not 2 <= len(path) <= 200 or isinstance(width, bool) or not isinstance(width, (int, float))
                    or not math.isfinite(width) or (e["type"] == "road" and not 0.5 <= width <= 20)):
                return f"Road/fence requires path_m (2..200 points); road also width_m 0.5..20 ({eid})"
            for p in path:
                if not (isinstance(p, list) and len(p) == 2 and all(isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v) for v in p)
                        and 0 <= p[0] <= w[0] and 0 <= p[1] <= w[1]):
                    return f"Road path_m points must be finite meters inside the world ({eid})"
        if "tree_points_m" in e:
            tp = e["tree_points_m"]
            if e["type"] != "forest" or not isinstance(tp, list) or len(tp) > 200 or not all(
                    isinstance(p, list) and len(p) == 2 and all(isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v) for v in p)
                    and 0 <= p[0] <= w[0] and 0 <= p[1] <= w[1] for p in tp):
                return f"tree_points_m only on forest: up to 200 [x, y] points inside the world ({eid})"
        if "path_m" in e and e["type"] not in ("road", "fence", "river"):
            return f"path_m only on road, fence or river ({eid})"
        if e["type"] == "river" and "path_m" in e and not _river_path_ok(s, e, w, z):
            return f"River path_m requires schema_version 3: 2..200 points from y=0 to y=world height with increasing y, width_m 0.5..200, land on both banks ({eid})"
        if "outline_m" in e:
            ol = e["outline_m"]
            if e["type"] not in OUTLINE_TYPES or s.get("schema_version") != 3 or not isinstance(ol, list) or not 3 <= len(ol) <= 64 or not all(
                    isinstance(p, list) and len(p) == 2 and _num(p[0]) and _num(p[1]) and 0 <= p[0] <= w[0] and 0 <= p[1] <= w[1] for p in ol):
                return f"outline_m only on forest/lake/meadow/field/sand (schema_version 3): 3..64 [x, y] points inside the world ({eid})"
        if "variant" in e:
            allowed = VARIANTS.get(e["type"])
            if not allowed or not isinstance(e["variant"], str) or e["variant"] not in allowed:
                return f"variant for {e['type']} must be one of: {', '.join(allowed) if allowed else 'none'} ({eid})"
        if "asset_path" in e or "material_path" in e:
            return f"Asset paths are forbidden; use catalog material_type keys ({eid})"
        ids.add(eid)
        (terrain if e["type"] == "terrain" else river if e["type"] == "river" else []).append((c, z))
    if "route_m" in s:
        rt = s["route_m"]
        if not isinstance(rt, list) or len(rt) == 1 or len(rt) > 500 or not all(
                isinstance(p, list) and len(p) == 2 and _num(p[0]) and _num(p[1]) and 0 <= p[0] <= w[0] and 0 <= p[1] <= w[1] for p in rt):
            return "route_m must be 2..500 [x, y] points inside the world (or empty)"
    if "time_of_day" in s and s["time_of_day"] not in ("day", "night"):
        return "time_of_day must be day or night"
    if len(terrain) != 1 or len(river) > 1:
        return "Require exactly one terrain and at most one river"
    tc, tz = terrain[0]
    near = lambda a, b: abs(a - b) <= 1e-8
    if not (near(tz[0], w[0]) and near(tz[1], w[1]) and near(tc[0], w[0] / 2) and near(tc[1], w[1] / 2) and near(tc[2], 0)):
        return "Terrain must match world bounds at z=0"
    if river:
        rc, rz = river[0]
        if not (near(rc[2], 0) and near(rz[1], w[1]) and near(rc[1], w[1] / 2)
                and rc[0] - rz[0] / 2 > 0 and rc[0] + rz[0] / 2 < w[0]):
            return "River must cross full Y extent at z=0 with two land banks"
    return None


def self_test(sample):
    """The validator must reject known-bad mutations of a valid scene."""
    def mutated(fn):
        s = copy.deepcopy(sample)
        fn(s)
        return s
    river = lambda s: next(e for e in s["entities"] if e["type"] == "river")

    def river_path(s, fractions):
        """Straight centerline through the river bbox at the given fractions of the world height (valid in schema 3)."""
        r = river(s)
        r.update(path_m=[[r["center_m"][0], f * s["world_size_m"][1]] for f in fractions], width_m=r["size_m"][0])
    forest_outline = lambda pts: dict(id="forest_o", type="forest", center_m=[10, 10, 0], size_m=[6, 6, 6], material_type="grass", outline_m=pts)
    cases = {
        "duplicate id": lambda s: s["entities"].append(copy.deepcopy(s["entities"][-1])),
        "unknown material": lambda s: s["entities"][-1].update(material_type="lava"),
        "asset path": lambda s: s["entities"][-1].update(asset_path="/Game/X"),
        "outside world": lambda s: s["entities"][-1].update(center_m=[s["world_size_m"][0], 1, 0]),
        "centimeters": lambda s: s.update(units="centimeters"),
        "yaw on river": lambda s: river(s).update(yaw_deg=10),
        "trees on river": lambda s: river(s).update(tree_points_m=[[1, 1]]),
        "steep hill": lambda s: s["entities"].append(dict(id="hill_x", type="hill", center_m=[10, 10, 0], size_m=[6, 6, 4], material_type="grass")),
        "fence without path": lambda s: s["entities"].append(dict(id="fence_x", type="fence", center_m=[10, 10, 0], size_m=[4, 1, 1], material_type="wood")),
        "road without path": lambda s: s["entities"].append(dict(id="road_x", type="road", center_m=[5, 5, 0], size_m=[2, 2, 0.1], material_type="mud", width_m=2)),
        "road outside world": lambda s: s["entities"].append(dict(id="road_y", type="road", center_m=[5, 5, 0], size_m=[2, 2, 0.1], material_type="mud", width_m=2, path_m=[[1, 1], [-3, 1]])),
        "river touches edge": lambda s: river(s).update(center_m=[river(s)["size_m"][0] / 2, river(s)["center_m"][1], 0]),
        "river path in schema 2": lambda s: (s.update(schema_version=2), river_path(s, [0, 0.5, 1])),
        "river path not increasing": lambda s: (s.update(schema_version=3), river_path(s, [0, 0.5, 0.5, 1])),
        "river path touches edge": lambda s: (s.update(schema_version=3), river_path(s, [0, 0.5, 1]),
                                              river(s)["path_m"][1].__setitem__(0, river(s)["width_m"] / 2)),
        "path_m on house": lambda s: next(e for e in s["entities"] if e["type"] == "house").update(path_m=[[1, 1], [2, 2]]),
        "outline on house": lambda s: (s.update(schema_version=3),
                                       next(e for e in s["entities"] if e["type"] == "house").update(outline_m=[[1, 1], [3, 1], [2, 3]])),
        "outline in schema 2": lambda s: (s.update(schema_version=2), s["entities"].append(forest_outline([[7, 7], [13, 7], [10, 13]]))),
        "outline too short": lambda s: (s.update(schema_version=3), s["entities"].append(forest_outline([[7, 7], [13, 7]]))),
        "outline outside world": lambda s: (s.update(schema_version=3), s["entities"].append(forest_outline([[7, 7], [13, 7], [10, -1]]))),
        "route outside world": lambda s: s.update(route_m=[[1, 1], [s["world_size_m"][0] + 1, 1]]),
        "route single point": lambda s: s.update(route_m=[[1, 1]]),
        "unknown variant": lambda s: next(e for e in s["entities"] if e["type"] == "house").update(variant="glass"),
        "variant on rock": lambda s: s["entities"].append(dict(id="rock_v", type="rock", center_m=[10, 10, 0], size_m=[2, 2, 1], material_type="stone", variant="stone")),
        "variant not a string": lambda s: next(e for e in s["entities"] if e["type"] == "terrain").update(variant=1),
        "bad time_of_day": lambda s: s.update(time_of_day="dusk"),
        "haunted on house": lambda s: next(e for e in s["entities"] if e["type"] == "house").update(variant="haunted"),
        "outline on windmill": lambda s: (s.update(schema_version=3), s["entities"].append(
            dict(id="windmill_o", type="windmill", center_m=[10, 10, 0], size_m=[4, 4, 6], material_type="wood", outline_m=[[8, 8], [12, 8], [10, 12]]))),
    }
    return [name for name, fn in cases.items() if validate_scene(mutated(fn)) is None]


def check_scenes():
    files = sorted(glob.glob(SCENES))
    bad = 0
    for f in files:
        try:
            with open(f, encoding="utf-8") as h:
                err = validate_scene(json.load(h))
        except (OSError, ValueError) as ex:
            err = f"unreadable: {ex}"
        if err:
            bad += 1
            print(f"FAIL scene {os.path.relpath(f, ROOT)}: {err}")
    if files:
        with open(files[0], encoding="utf-8") as h:
            missed = self_test(json.load(h))
        for name in missed:
            bad += 1
            print(f"FAIL validator self-test accepted bad scene: {name}")
    runtime = sum(os.path.basename(f).startswith("studio_") for f in files)  # git-ignored Studio sessions
    print(f"scenes: {len(files)} checked ({len(files) - runtime} tracked fixtures + {runtime} runtime studio_*.json), {bad} problem(s)")
    return bad == 0


def check_tests():
    ok = True
    for d in TEST_DIRS:
        t = time.perf_counter()
        p = subprocess.run([sys.executable, "-m", "unittest", "discover", "-p", "test_*.py"], cwd=os.path.join(ROOT, d), capture_output=True, text=True)
        tail = [l for l in p.stderr.strip().splitlines() if l.startswith(("Ran ", "OK", "FAILED"))]
        print(f"{'PASS' if p.returncode == 0 else 'FAIL'} tests {d} ({time.perf_counter() - t:.1f}s): {' | '.join(tail)}")
        if p.returncode:
            ok = False
            print(p.stderr[-3000:])
    return ok


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--scenes", action="store_true")
    ap.add_argument("--tests", action="store_true")
    a = ap.parse_args()
    both = not (a.scenes or a.tests)
    ok = True
    if a.scenes or both:
        ok &= check_scenes()
    if a.tests or both:
        ok &= check_tests()
    print("KIRO CHECKS:", "PASS" if ok else "FAIL")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
