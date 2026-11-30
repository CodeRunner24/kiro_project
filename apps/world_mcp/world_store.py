"""Versioned scene store behind the MCP tools (spec: .kiro/specs/kiro-world-tools/).

A world is a folder:  worlds/<name>/
  rev_0001.json ...   generated base scene per revision (schema_version 1, validated)
  overrides.json      user edits: {entity_id: {property: value}} that win over the base
  history.jsonl       one line per revision: source, operations, counts, time
  placed.json         entities the user placed by hand (R-30), never part of a base revision

effective scene = base revision + user overrides + placed entities. It is what Unreal receives.
"""
import copy
import hashlib
import json
import math
import os
import re
import time
import uuid

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
FIXTURES = os.path.join(ROOT, "unreal", "SketchWorld", "Content", "Scenes")
NAME = re.compile(r"^[A-Za-z0-9_\-]{1,64}$")
ENTITY_FIELDS = {"center_m", "size_m", "material_type", "description", "drawing_color",
                 "yaw_deg", "path_m", "width_m", "tree_points_m", "outline_m", "variant"}  # the rest is checked by validate_scene
UNSETTABLE = {"path_m", "width_m", "outline_m"}  # update.unset: curved -> straight river, outline removed (R-12/R-13)
OVERRIDABLE = {"material_type", "description", "variant", "size_m"}  # variant: R-19c user look choice; size_m: R-20 bridge user choice only
OVERRIDE_SOURCES = ("manual_edit", "user_choice")
BANK_MARGIN_M = 1.0  # R-20: each bridge end should rest at least this far over land (wider than the 0.8 m sand strip)
MIN_ACROSS_COS = 0.3  # R-20: below this |cos yaw| (|yaw| > ~72.5 deg) the deck runs along the river: no length proposal
# R-30: entities the user places by hand (one tree, a rock). Stored in placed.json, appended by effective(); drawing
# revisions (base + revision.diff) never see them, so a redrawn paper cannot delete them.
PLACEABLE = {"forest": dict(size_m=[3.0, 3.0, 6.0], material_type="grass"),
             "rock": dict(size_m=[2.0, 2.0, 1.5], material_type="stone")}
PLACE_SOURCES = ("manual_add",)

import sys
sys.path.insert(0, os.path.join(ROOT, "scripts"))
import importlib  # noqa: E402
import kiro_checks  # noqa: E402  (one contract mirror, shared with hooks)
MATERIALS = kiro_checks.MATERIALS
_contract_mtime = os.path.getmtime(kiro_checks.__file__)


def validate_scene(scene):
    """Contract check; reloads scripts/kiro_checks.py if it changed, so a running MCP server never uses a stale contract."""
    global _contract_mtime
    m = os.path.getmtime(kiro_checks.__file__)
    if m != _contract_mtime:
        importlib.reload(kiro_checks)
        _contract_mtime = m
    return kiro_checks.validate_scene(scene)


class ToolError(ValueError):
    """Structured, user-facing error returned to the agent."""


def write_json(path, data):
    temp = f"{path}.{uuid.uuid4().hex}.tmp"
    try:
        with open(temp, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2, allow_nan=False)
        for attempt in range(40):
            try:
                os.replace(temp, path)
                return
            except PermissionError:  # Windows scanners may hold the file briefly
                if attempt == 39:
                    raise
                time.sleep(0.025)
    finally:
        if os.path.exists(temp):
            os.remove(temp)


def scene_sha256(scene):
    return hashlib.sha256(json.dumps(scene, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def fixture_path(name):
    if not isinstance(name, str) or not NAME.match(name.removesuffix(".json")):
        raise ToolError(f"Invalid scene name {name!r}: use a bare name like 'baseline' from Content/Scenes")
    path = os.path.join(FIXTURES, name.removesuffix(".json") + ".json")
    if not os.path.isfile(path):
        raise ToolError(f"Scene {name!r} not found; available: {', '.join(list_fixtures())}")
    return path


def list_fixtures():
    return sorted(f[:-5] for f in os.listdir(FIXTURES) if f.endswith(".json"))


def _vec(value, n, field):
    if not isinstance(value, list) or len(value) != n or not all(
            isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v) for v in value):
        raise ToolError(f"{field} must be a list of {n} finite numbers")
    return [float(v) for v in value]


def river_x_at(river, y):
    """River center x at height y: linear along path_m (schema 3, increasing y) or the bbox center (R-12)."""
    path = river.get("path_m")
    if not path or len(path) < 2:
        return river["center_m"][0]
    if y <= path[0][1]:
        return path[0][0]
    for (x0, y0), (x1, y1) in zip(path, path[1:]):
        if y <= y1:
            return x0 + (x1 - x0) * (y - y0) / max(y1 - y0, 1e-9)
    return path[-1][0]


def river_half_width(river):
    """Half the local channel width: width_m/2 for a path river, else half the bbox width."""
    return river["width_m"] / 2 if river.get("path_m") and len(river["path_m"]) >= 2 else river["size_m"][0] / 2


def river_bank_polygon(river):
    """Channel outline [[x, y], ...] as horizontal bands, the same shape Unreal's terrain slices cut; None for a straight river."""
    path, hw = river.get("path_m"), river_half_width(river)
    if not path or len(path) < 2:
        return None
    return [[x - hw, y] for x, y in path] + [[x + hw, y] for x, y in reversed(path)]


def uses_v3(scene):
    """True when the scene has a schema-3-only field: a river path_m or any outline_m (R-12/R-13)."""
    return any((e["type"] == "river" and "path_m" in e) or "outline_m" in e for e in scene["entities"])


def bridge_checks(entities):
    """2D geometric precheck per bridge: does each end reach land past the river edge?

    Uses the local river center/width at the bridge's y for curved rivers (R-12).
    The deck ends follow yaw_deg: end x = center x -/+ (L/2)|cos yaw| (R-20).
    min_length_to_reach_both_banks_m and proposed_length_m = min + 2 x BANK_MARGIN_M are deck lengths (along the deck axis);
    end_short_of_bank is True when an end lies less than BANK_MARGIN_M over land along the deck axis, i.e. its x over land
    (west/east_end_over_land_m) is below BANK_MARGIN_M x |cos yaw| (R-20). A deck of proposed_length_m is never flagged.
    When |cos yaw| < MIN_ACROSS_COS the deck is not across the river: deck_across_river is False, min/proposed are None
    and end_short_of_bank is False (no length can fix it; the user has to confirm the bridge).
    Not physical proof (R-06); run_playtest gives the engine result.
    """
    rivers = [e for e in entities if e["type"] == "river"]
    out = []
    for b in (e for e in entities if e["type"] == "bridge"):
        bx, by = b["center_m"][:2]
        bw, bh = b["size_m"][:2]
        c = abs(math.cos(math.radians(b.get("yaw_deg") or 0.0)))
        west_x, east_x = bx - (bw / 2) * c, bx + (bw / 2) * c
        for r in rivers:
            ry, rh = r["center_m"][1], r["size_m"][1]
            rx, hw = river_x_at(r, by), river_half_width(r)
            if abs(by - ry) > (bh + rh) / 2:
                continue
            west = round((rx - hw) - west_x, 3)
            east = round(east_x - (rx + hw), 3)
            across = c >= MIN_ACROSS_COS
            min_len = round(2 * max(bx - (rx - hw), (rx + hw) - bx) / c, 3) if across else None
            out.append(dict(bridge=b["id"], river=r["id"], bridge_length_m=bw, river_width_m=2 * hw,
                            west_end_over_land_m=west, east_end_over_land_m=east,
                            reaches_both_banks=west > 0 and east > 0,
                            deck_across_river=across,
                            min_length_to_reach_both_banks_m=min_len,
                            bank_margin_m=BANK_MARGIN_M,
                            proposed_length_m=round(min_len + 2 * BANK_MARGIN_M, 3) if across else None,
                            # margin along the deck axis, like min/proposed (x over land = margin x |cos yaw|);
                            # 1 mm tolerance for the 3-decimal rounding, so a deck of proposed_length_m is not flagged
                            end_short_of_bank=across and min(west, east) < BANK_MARGIN_M * c - 1e-3,
                            note="2D precheck only; use run_playtest for the physical result"))
    return out


def _clip_box(start, end, bounds):
    """Clip the segment against two closed coordinate ranges."""
    lo, hi = 0.0, 1.0
    for a, b, (lower, upper) in zip(start, end, bounds):
        delta = b - a
        if delta == 0:
            if not lower <= a <= upper:
                return None
            continue
        first, last = sorted(((lower - a) / delta, (upper - a) / delta))
        lo, hi = max(lo, first), min(hi, last)
        if hi <= lo:
            return None
    return lo, hi


def wet_route_segments(river, route_m):
    """Group consecutive pieces of the route that lie between the same river's banks."""
    rx, ry = river["center_m"][:2]
    hw, hh = river_half_width(river), river["size_m"][1] / 2
    path = river.get("path_m") or [(rx, ry - hh), (rx, ry + hh)]
    pieces = []
    walked = 0.0
    for a, b in zip(route_m, route_m[1:]):
        length = math.dist(a, b)
        if not length:
            continue
        for (x0, y0), (x1, y1) in zip(path, path[1:]):
            if max(a[1], b[1]) < y0 or min(a[1], b[1]) > y1:
                continue
            # A horizontal route on a shared edge belongs to one slice.
            if a[1] == b[1] == y1 and y1 < path[-1][1]:
                continue
            slope = (x1 - x0) / (y1 - y0)
            start = (a[0] - x0 - slope * (a[1] - y0), a[1])
            end = (b[0] - x0 - slope * (b[1] - y0), b[1])
            wet = _clip_box(start, end, ((-hw, hw), (y0, y1)))
            if wet is not None:
                enter, leave = wet
                clipped_start = [x + (y - x) * enter for x, y in zip(a, b)]
                clipped_end = [x + (y - x) * leave for x, y in zip(a, b)]
                pieces.append((walked + enter * length, walked + leave * length, clipped_start, clipped_end))
        walked += length
    groups = []
    for enter, leave, start, end in sorted(pieces):
        if not groups or enter > groups[-1][-1][1] + 1e-6:
            groups.append([])
        groups[-1].append((enter, leave, start, end))
    return groups


def _deck_route_support(deck, pieces, reaches_banks, wet_m):
    bx, by = deck["center_m"][:2]
    half_l, half_w = (size / 2 for size in deck["size_m"][:2])
    yaw = math.radians(deck.get("yaw_deg") or 0.0)
    c, s = math.cos(yaw), math.sin(yaw)
    covered, max_side = 0.0, 0.0
    for enter, leave, a, b in pieces:
        local = [(c * (x - bx) + s * (y - by), -s * (x - bx) + c * (y - by)) for x, y in (a, b)]
        max_side = max(max_side, abs(local[0][1]), abs(local[1][1]))
        support = _clip_box(*local, ((-half_l, half_l), (-half_w, half_w)))
        if support is not None:
            covered += (support[1] - support[0]) * (leave - enter)
    return dict(bridge=deck["id"], reaches_both_banks=reaches_banks,
                deck_half_width_m=round(half_w, 3), max_lateral_offset_m=round(max_side, 3),
                leaves_deck_side=max_side > half_w + 1e-6,
                unsupported_route_m=round(max(0.0, wet_m - covered), 3),
                covers_water_route=wet_m - covered <= 1e-6)


def route_crossing_checks(entities, route_m):
    """Measure continuous path support in plan view. Playtests may still attempt jumps."""
    bridges = {e["id"]: e for e in entities if e["type"] == "bridge"}
    bank_checks = bridge_checks(entities)
    results = []
    for river in (e for e in entities if e["type"] == "river"):
        decks = [c for c in bank_checks if c["river"] == river["id"]]
        for pieces in wet_route_segments(river, route_m):
            wet_m = sum(leave - enter for enter, leave, _, _ in pieces)
            rows = [_deck_route_support(bridges[c["bridge"]], pieces, c["reaches_both_banks"], wet_m) for c in decks]
            results.append(dict(river=river["id"], water_route_m=round(wet_m, 3), bridges=rows,
                                supported=any(row["reaches_both_banks"] and row["covers_water_route"] for row in rows)))
    return results


class WorldStore:
    def __init__(self, folder=None):
        self.folder = folder or os.path.join(HERE, "worlds")
        os.makedirs(self.folder, exist_ok=True)

    # ---------- paths and loading ----------
    def _dir(self, world, must_exist=True):
        if not isinstance(world, str) or not NAME.match(world):
            raise ToolError(f"Invalid world name {world!r}: letters, digits, _ and - only (max 64)")
        path = os.path.join(self.folder, world)
        if must_exist and not os.path.isdir(path):
            raise ToolError(f"World {world!r} not found; create it with create_world. Existing: {', '.join(self.list()) or 'none'}")
        return path

    def list(self):
        return sorted(d for d in os.listdir(self.folder) if os.path.isdir(os.path.join(self.folder, d)))

    def revision(self, world):
        revs = [int(f[4:8]) for f in os.listdir(self._dir(world)) if re.fullmatch(r"rev_\d{4}\.json", f)]
        return max(revs) if revs else 0

    def base(self, world, revision=None):
        revision = revision or self.revision(world)
        path = os.path.join(self._dir(world), f"rev_{revision:04d}.json")
        if not os.path.isfile(path):
            raise ToolError(f"World {world!r} has no revision {revision}")
        with open(path, encoding="utf-8") as f:
            return json.load(f)

    def overrides(self, world):
        path = os.path.join(self._dir(world), "overrides.json")
        if not os.path.isfile(path):
            return {}
        with open(path, encoding="utf-8") as f:
            return json.load(f)

    def override_sources(self, world):
        """{entity: {property: source}} for the current overrides, e.g. 'manual_edit' or 'user_choice' (R-19c)."""
        path = os.path.join(self._dir(world), "override_sources.json")
        src = {}
        if os.path.isfile(path):
            with open(path, encoding="utf-8") as f:
                src = json.load(f)
        return {e: {p: src.get(e, {}).get(p, "manual_edit") for p in props} for e, props in self.overrides(world).items()}

    def history(self, world):
        path = os.path.join(self._dir(world), "history.jsonl")
        if not os.path.isfile(path):
            return []
        with open(path, encoding="utf-8") as f:
            return [json.loads(line) for line in f if line.strip()]

    def effective(self, world):
        scene = self.base(world)
        ov = self.overrides(world)
        for e in scene["entities"]:
            e.update(ov.get(e["id"], {}))
        scene["entities"].extend(copy.deepcopy(p["entity"]) for p in self.placed(world))  # R-30
        return scene

    def placed(self, world):
        """[{entity, source, provenance}] placed by the user (R-30); kept across drawing revisions and reverts."""
        path = os.path.join(self._dir(world), "placed.json")
        if not os.path.isfile(path):
            return []
        with open(path, encoding="utf-8") as f:
            return json.load(f)

    def place_entity(self, world, type, center_m, variant=None, size_m=None, source="manual_add", provenance=None):
        """R-30: place one tree (type forest, tree_points_m=[[x, y]]) or a rock by hand. Rejected on water, in a house,
        outside the playable area (playtest.start_problem) or when the effective scene would break the contract."""
        from playtest import start_problem  # playtest imports this module
        if type not in PLACEABLE:
            raise ToolError(f"type must be one of {sorted(PLACEABLE)}")
        if source not in PLACE_SOURCES:
            raise ToolError(f"source must be one of {PLACE_SOURCES}")
        if provenance is not None and not isinstance(provenance, dict):
            raise ToolError("provenance must be an object")
        if not isinstance(center_m, list) or len(center_m) not in (2, 3):
            raise ToolError("center_m must be [x, y] or [x, y, z] meters")
        x, y = _vec(center_m[:2], 2, "center_m")
        size = _vec(size_m, 3, "size_m") if size_m is not None else list(PLACEABLE[type]["size_m"])
        scene = self.effective(world)
        problem = start_problem([x, y], scene)
        if problem:
            raise ToolError(f"Cannot place a {type} at [{x}, {y}]: {problem.replace('start', 'point')}")
        ids = {e["id"] for e in scene["entities"]}
        n = 1
        while f"placed_{type}_{n}" in ids:
            n += 1
        ent = dict(id=f"placed_{type}_{n}", type=type, center_m=[x, y, 0.0], size_m=size,
                   material_type=PLACEABLE[type]["material_type"], description=f"Placed by the user ({source})")
        if type == "forest":
            ent["tree_points_m"] = [[x, y]]
        if variant is not None:
            ent["variant"] = variant
        if ent["id"] in ids:
            raise ToolError(f"Entity id {ent['id']!r} already exists")
        scene["entities"].append(ent)
        err = validate_scene(scene)
        if err:
            raise ToolError(f"Placed entity would violate the scene contract: {err}")
        items = self.placed(world)
        items.append(dict(entity=ent, source=source,
                          provenance=dict(time=round(time.time(), 3), **(provenance or {}))))
        write_json(os.path.join(self._dir(world), "placed.json"), items)
        return ent

    # ---------- writing ----------
    def _commit(self, world, scene, entry):
        err = validate_scene(scene)
        if err:
            raise ToolError(f"Scene contract violation: {err}")
        rev = scene["scene_revision"]
        write_json(os.path.join(self._dir(world), f"rev_{rev:04d}.json"), scene)
        with open(os.path.join(self._dir(world), "history.jsonl"), "a", encoding="utf-8") as f:
            f.write(json.dumps(dict(revision=rev, time=round(time.time(), 3), **entry), ensure_ascii=False) + "\n")

    def create(self, world, from_scene):
        path = self._dir(world, must_exist=False)
        if os.path.exists(path):
            raise ToolError(f"World {world!r} already exists")
        with open(fixture_path(from_scene), encoding="utf-8") as f:
            scene = json.load(f)
        err = validate_scene(scene)
        if err:
            raise ToolError(f"Fixture {from_scene!r} violates the scene contract: {err}")
        scene["scene_revision"], scene["base_revision"] = 1, 0
        os.makedirs(path)
        self._commit(world, scene, dict(source=f"fixture:{from_scene}", operations=[]))
        return self.inspect(world)

    def inspect(self, world, entity_ids=None):
        scene = self.effective(world)
        ov = self.overrides(world)
        ents = scene["entities"]
        if entity_ids:
            missing = sorted(set(entity_ids) - {e["id"] for e in ents})
            if missing:
                raise ToolError(f"Unknown entity ids: {missing}")
            ents = [e for e in ents if e["id"] in entity_ids]
        deps = [dict(entity=e["id"], depends_on=r["id"], reason="terrain banks are cut by the river")
                for e in scene["entities"] if e["type"] == "terrain" for r in scene["entities"] if r["type"] == "river"]
        return dict(world=world, revision=scene["scene_revision"], units="meters", world_size_m=scene["world_size_m"],
                    time_of_day=scene.get("time_of_day", "day"), entities=ents, user_overrides=ov, user_override_sources=self.override_sources(world),
                    user_override_provenance=self.override_provenance(world), placed_entities=self.placed(world), dependencies=deps, bridge_checks=bridge_checks(scene["entities"]),
                    effective_scene_sha256=scene_sha256(scene), history=self.history(world)[-10:],
                    allowed_material_types=sorted(MATERIALS))

    def override_provenance(self, world):
        """{entity: {property: provenance}} recorded with user choices, e.g. an R-20 bridge extension."""
        path = os.path.join(self._dir(world), "override_provenance.json")
        if not os.path.isfile(path):
            return {}
        with open(path, encoding="utf-8") as f:
            return json.load(f)

    def record_manual_edit(self, world, entity_id, prop, value, source="manual_edit", provenance=None):
        """Store a user edit that later drawing patches must not silently overwrite (R-04).
        source 'user_choice' marks a look variant picked in the Studio choice cards (R-19c); the conflict rule is the same.
        size_m is accepted only as a user_choice on a bridge ('extend to reach both banks', R-20); provenance is stored
        in override_provenance.json."""
        if prop not in OVERRIDABLE:
            raise ToolError(f"Only {sorted(OVERRIDABLE)} can be manual overrides; geometry changes go through apply_scene_patch")
        if source not in OVERRIDE_SOURCES:
            raise ToolError(f"source must be one of {OVERRIDE_SOURCES}")
        base = self.base(world)
        by_id = {e["id"]: e for e in base["entities"]}
        if entity_id not in by_id:
            raise ToolError(f"Unknown entity id {entity_id!r}")
        if prop == "size_m":
            if by_id[entity_id]["type"] != "bridge" or source != "user_choice":
                raise ToolError("size_m can only be a user_choice on a bridge (R-20)")
            value = _vec(value, 3, "size_m")
        if provenance is not None and not isinstance(provenance, dict):
            raise ToolError("provenance must be an object")
        if prop == "material_type" and value not in MATERIALS:
            raise ToolError(f"Unknown material_type {value!r}; allowed: {sorted(MATERIALS)}")
        if prop == "description" and (not isinstance(value, str) or len(value) > 2000):
            raise ToolError("description must be a string up to 2000 characters")
        ov = self.overrides(world)
        ov.setdefault(entity_id, {})[prop] = value
        candidate = self.base(world)
        for e in candidate["entities"]:
            e.update(ov.get(e["id"], {}))
        err = validate_scene(candidate)
        if err:
            raise ToolError(f"Override would violate the scene contract: {err}")
        write_json(os.path.join(self._dir(world), "overrides.json"), ov)
        src_path = os.path.join(self._dir(world), "override_sources.json")
        src = {}
        if os.path.isfile(src_path):
            with open(src_path, encoding="utf-8") as f:
                src = json.load(f)
        src.setdefault(entity_id, {})[prop] = source
        write_json(src_path, src)
        if provenance is not None:
            prov = self.override_provenance(world)
            prov.setdefault(entity_id, {})[prop] = provenance
            write_json(os.path.join(self._dir(world), "override_provenance.json"), prov)
        return dict(world=world, entity_id=entity_id, property=prop, value=value, source=source, user_overrides=ov)

    def patch(self, world, expected_revision, operations, mode="preview", on_conflict="fail", *, origin="apply_scene_patch"):
        if mode not in ("preview", "apply"):
            raise ToolError("mode must be 'preview' or 'apply'")
        if on_conflict not in ("fail", "keep_user", "take_patch"):
            raise ToolError("on_conflict must be 'fail', 'keep_user' or 'take_patch'")
        current = self.revision(world)
        if expected_revision != current:
            raise ToolError(f"Revision mismatch: expected {expected_revision}, current is {current}. Re-run inspect_world.")
        if not isinstance(operations, list) or not 1 <= len(operations) <= 100:
            raise ToolError("operations must be a list of 1..100 items")
        old = self.base(world)
        new = copy.deepcopy(old)
        by_id = {e["id"]: e for e in new["entities"]}
        ov = copy.deepcopy(self.overrides(world))
        conflicts = []
        placed_ids = {p["entity"]["id"] for p in self.placed(world)}
        for i, op in enumerate(operations):
            if not isinstance(op, dict) or op.get("op") not in ("add", "update", "delete", "world"):
                raise ToolError(f"operations[{i}]: op must be add, update, delete or world")
            if op["op"] == "world":
                ws = op.get("set")
                if not isinstance(ws, dict) or not ws or not set(ws) <= {"time_of_day", "route_m"}:
                    raise ToolError(f"operations[{i}]: world.set accepts time_of_day and route_m")
                new.update(copy.deepcopy(ws))
                continue
            pid = (op.get("entity") or {}).get("id") if op["op"] == "add" and isinstance(op.get("entity"), dict) else op.get("id")
            if pid in placed_ids:
                raise ToolError(f"{pid} was placed by the user; drawing patches cannot add, change or delete it (R-30)")
            if op["op"] == "add":
                ent = op.get("entity")
                if not isinstance(ent, dict) or ent.get("id") in by_id:
                    raise ToolError(f"operations[{i}]: add needs an entity with a new id")
                ent = copy.deepcopy(ent)
                new["entities"].append(ent)
                by_id[ent["id"]] = ent
                continue
            eid = op.get("id")
            if eid not in by_id:
                raise ToolError(f"operations[{i}]: unknown entity id {eid!r}")
            if op["op"] == "delete":
                if eid in ov:
                    conflicts.append(dict(entity=eid, property="*", user_value=ov[eid], patch_value="deleted"))
                    if on_conflict == "keep_user":
                        continue  # the user's edited entity stays
                new["entities"].remove(by_id.pop(eid))
                continue
            fields, unset = op.get("set", {}), op.get("unset", [])
            if not isinstance(unset, list) or not set(unset) <= UNSETTABLE or set(unset) & set(fields if isinstance(fields, dict) else {}):
                raise ToolError(f"operations[{i}]: update.unset must list only {sorted(UNSETTABLE)}, none of them also in set")
            if not isinstance(fields, dict) or not (fields or unset) or not set(fields) <= ENTITY_FIELDS:
                raise ToolError(f"operations[{i}]: update.set must use only {sorted(ENTITY_FIELDS)}")
            for k in unset:
                by_id[eid].pop(k, None)
            for k, v in fields.items():
                if k in ("center_m", "size_m"):
                    v = _vec(v, 3, k)
                if k in ov.get(eid, {}) and ov[eid][k] != v:
                    conflicts.append(dict(entity=eid, property=k, user_value=ov[eid][k], patch_value=v))
                by_id[eid][k] = v
        if conflicts and on_conflict == "take_patch":
            for c in conflicts:
                if c["property"] == "*":
                    ov.pop(c["entity"], None)
                else:
                    ov.get(c["entity"], {}).pop(c["property"], None)
                    if not ov.get(c["entity"]):
                        ov.pop(c["entity"], None)
        ov = {k: v for k, v in ov.items() if k in by_id}
        new["scene_revision"], new["base_revision"] = current + 1, current
        if new["schema_version"] < 3 and uses_v3(new):  # lowest version the scene needs (scene-contract steering)
            new["schema_version"] = 3
        err = validate_scene(new)
        old_ids = {e["id"]: e for e in old["entities"]}
        diff = dict(created=[e["id"] for e in new["entities"] if e["id"] not in old_ids],
                    deleted=[i for i in old_ids if i not in by_id],
                    updated=[dict(id=e["id"], changes={k: dict(before=old_ids[e["id"]].get(k), after=e.get(k))
                                                       for k in ENTITY_FIELDS if old_ids[e["id"]].get(k) != e.get(k)})
                             for e in new["entities"] if e["id"] in old_ids and old_ids[e["id"]] != e])
        diff["unchanged"] = [e["id"] for e in new["entities"] if e["id"] in old_ids and old_ids[e["id"]] == e]
        diff["world_changes"] = {}
        for key, default in (("time_of_day", "day"), ("route_m", [])):
            before, after = old.get(key, default), new.get(key, default)
            if before != after:
                diff["world_changes"][key] = dict(before=before, after=after)
        effective = copy.deepcopy(new)
        for e in effective["entities"]:
            e.update(ov.get(e["id"], {}))
        effective["entities"].extend(p["entity"] for p in self.placed(world))
        err = err or validate_scene(effective)
        no_change = not (diff["created"] or diff["deleted"] or diff["updated"] or diff["world_changes"])
        result = dict(world=world, mode=mode, base_revision=current, conflicts=conflicts, on_conflict=on_conflict,
                      contract_error=err, no_change=no_change, **diff,
                      schema_version=dict(before=old["schema_version"], after=new["schema_version"]),
                      bridge_checks_after=bridge_checks(effective["entities"]) if not err else [],
                      preserved_user_overrides={k: v for k, v in ov.items()})
        if err or (conflicts and on_conflict == "fail"):
            result["applied"] = False
            result["reason"] = f"Scene contract violation: {err}" if err else \
                "Patch changes properties the user edited manually. Ask the user, then retry with on_conflict='keep_user' or 'take_patch'."
            return result
        if mode == "preview" or no_change:
            result["applied"] = False
            result["new_revision"] = current
            if no_change:
                result["reason"] = "Patch produces the current scene; nothing to apply (idempotent)."
            return result
        self._commit(world, new, dict(source=origin, operations=operations, on_conflict=on_conflict,
                                      conflicts=conflicts, counts={k: len(diff[k]) for k in diff}))
        write_json(os.path.join(self._dir(world), "overrides.json"), ov)
        result.update(applied=True, new_revision=current + 1, effective_scene_sha256=scene_sha256(self.effective(world)))
        return result

    def revert(self, world, to_revision, expected_revision):
        """Undo: create a new revision whose base equals an older one. History is never rewritten."""
        current = self.revision(world)
        if expected_revision != current:
            raise ToolError(f"Revision mismatch: expected {expected_revision}, current is {current}")
        if not isinstance(to_revision, int) or not 1 <= to_revision < current:
            raise ToolError(f"to_revision must be an earlier revision 1..{current - 1}")
        scene = self.base(world, to_revision)
        scene["scene_revision"], scene["base_revision"] = current + 1, current
        self._commit(world, scene, dict(source=f"revert_world:{to_revision}", operations=[]))
        return self.inspect(world)
