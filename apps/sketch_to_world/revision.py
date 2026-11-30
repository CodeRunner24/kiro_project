"""Second drawing -> patch for the existing world (R-03, R-11). Spec: .kiro/specs/drawing-to-world/ task 10.

Entities are matched per type by an optimal assignment (R-14; labels/ids from the new drawing are NOT identity):
cost = center distance + 0.5 x (|dx size| + |dy size|), solved with scipy's linear_sum_assignment.
Matched entities keep the OLD id; only geometry that moved more than a tolerance becomes an update.
A match is `ambiguous` when another old entity of the same type costs less than AMBIGUOUS_MARGIN_M more.
A v3 shape field on one side only (straight <-> curved river, outline added/removed) becomes update.set / update.unset,
and the match gets shape_change + needs_confirmation; WorldStore.patch raises schema_version to 3 when needed.
"""
import math
from collections import Counter

import numpy as np
from scipy.optimize import linear_sum_assignment
from scipy.spatial import cKDTree

GEOM = ("center_m", "size_m", "yaw_deg", "path_m", "width_m", "tree_points_m", "outline_m")
TOL_M = 0.35          # extraction jitter below this is not a change
MAX_MATCH_M = 8.0     # farther than this -> delete + add, never a silent move
AMBIGUOUS_MARGIN_M = 1.5
_GATED = 1e6          # cost of a pair whose centers are farther apart than MAX_MATCH_M
SHAPE = ("path_m", "width_m", "outline_m")  # v3 shape fields: added via update.set, removed via update.unset


def _shape_change(o, n):
    """'straight → curved' / 'curved → straight' for a river, 'outline added' / 'outline removed', else None."""
    if o["type"] == "river" and ("path_m" in o) != ("path_m" in n):
        return "straight → curved" if "path_m" in n else "curved → straight"
    if ("outline_m" in o) != ("outline_m" in n):
        return "outline added" if "outline_m" in n else "outline removed"
    return None


def _changed(a, b):
    if isinstance(a, list) and isinstance(b, list):
        if len(a) != len(b):
            return True
        return any(_changed(x, y) for x, y in zip(a, b))
    if isinstance(a, (int, float)) and isinstance(b, (int, float)):
        return abs(a - b) > TOL_M
    return a != b


def _sample_path(path, closed):
    p = np.asarray(path)
    if closed:
        p = np.vstack((p, p[0]))
    segments = [np.linspace(a, b, min(1001, math.ceil(math.dist(a, b) / .15) + 1))[1:]
                for a, b in zip(p, p[1:])]
    return np.vstack([p[0], *segments])


def _path_changed(a, b, closed=False, preserve_ends=False):
    if len(a) < 2 or len(b) < 2:
        return _changed(a, b)
    if preserve_ends and (_changed(a[0], b[0]) or _changed(a[-1], b[-1])):
        return True
    a, b = _sample_path(a, closed), _sample_path(b, closed)
    return any(np.quantile(cKDTree(x).query(y)[0], .95) > TOL_M for x, y in ((a, b), (b, a)))


def _road_endpoints(entities):
    return Counter(tuple(e["path_m"][side]) for e in entities if e["type"] == "road" for side in (0, -1))


def _snap_road_junctions(old, new):
    prior = [p for p, n in _road_endpoints(old).items() if n > 1]
    if not prior:
        return new
    anchors = {}
    for p, count in _road_endpoints(new).items():
        closest = min(prior, key=lambda q: math.dist(p, q))
        if count > 1 and math.dist(p, closest) <= 1.0:
            anchors[p] = list(closest)
    return [{**e, "path_m": [anchors.get(tuple(p), p) if i in (0, len(e["path_m"]) - 1) else p
                             for i, p in enumerate(e["path_m"])]} if e["type"] == "road" else e for e in new]


def _cost(o, n):
    d = math.dist(o["center_m"][:2], n["center_m"][:2])
    original_color = o.get("provenance", {}).get("awning_color")
    changed_color = n.get("provenance", {}).get("awning_color")
    if o["type"] == "stall" and original_color and changed_color:
        if original_color != changed_color or d > 24:
            return _GATED
    elif d > MAX_MATCH_M:
        return _GATED
    return d + 0.5 * (abs(o["size_m"][0] - n["size_m"][0]) + abs(o["size_m"][1] - n["size_m"][1]))


def _assign(old, new):
    """{new index: (old entity, cost, margin, candidates)} from a per-type optimal assignment within the gate."""
    out = {}
    for typ in dict.fromkeys(n["type"] for n in new):
        ni = [i for i, n in enumerate(new) if n["type"] == typ]
        os_ = [o for o in old if o["type"] == typ]
        if not os_:
            continue
        C = np.array([[_cost(o, new[i]) for o in os_] for i in ni])
        for r, c in zip(*linear_sum_assignment(C)):
            if C[r, c] >= _GATED:
                continue
            others = [C[r, j] for j in range(len(os_)) if j != c and C[r, j] < _GATED]
            margin = min(others) - C[r, c] if others else math.inf
            out[ni[r]] = (os_[c], float(C[r, c]), margin, len(others) + 1)
    return out


def diff(old_scene, new_scene, *, reserved_ids=()):
    old = [e for e in old_scene["entities"]]
    new = _snap_road_junctions(old, new_scene["entities"])
    ops, matches = [], []
    assigned = _assign(old, new)
    used = {best["id"] for best, *_ in assigned.values()}
    for i, n in enumerate(new):
        if i not in assigned:
            ent = {k: v for k, v in n.items() if k != "provenance"}
            ent["id"] = _free_id(n["type"], old, ops, reserved_ids)
            ops.append(dict(op="add", entity=ent)); continue
        best, cost, margin, n_cand = assigned[i]
        fields = {k: n[k] for k in GEOM if k in n and k in best and _changed(best[k], n[k])}
        if "outline_m" in fields and not _path_changed(best["outline_m"], n["outline_m"], closed=True):
            fields.pop("outline_m")
        if n["type"] == "road" and not _path_changed(best["path_m"], n["path_m"]):
            for key in ("path_m", "size_m", "center_m"):
                fields.pop(key, None)
        if "yaw_deg" in n and "yaw_deg" not in best and abs(n["yaw_deg"]) > 0.5:
            fields["yaw_deg"] = n["yaw_deg"]
        # Contract v3 shape fields present on one side only (R-12/R-13): straight <-> curved river, outline added/removed.
        fields.update({k: n[k] for k in SHAPE if k in n and k not in best})
        unset = sorted(k for k in SHAPE if k in best and k not in n)
        shape = _shape_change(best, n)
        match = dict(old_id=best["id"], new_extraction_id=n["id"], type=n["type"],
                     center_shift_m=round(math.dist(best["center_m"][:2], n["center_m"][:2]), 3), changed=sorted(fields) + unset,
                     cost=round(cost, 3), margin=margin if math.isinf(margin) else round(margin, 3), candidates=n_cand,
                     ambiguous=n_cand >= 2 and margin < AMBIGUOUS_MARGIN_M)
        if shape:
            match.update(shape_change=shape, needs_confirmation=True)
        matches.append(match)
        if fields or unset:
            ops.append(dict(op="update", id=best["id"], set=fields, **(dict(unset=unset) if unset else {})))
    for o in old:
        if o["id"] not in used and o["type"] != "terrain":
            ops.append(dict(op="delete", id=o["id"]))
    world_changes = {}
    for field, default in (("time_of_day", "day"), ("route_m", [])):
        new_value = new_scene.get(field, default)
        previous = old_scene.get(field, default)
        changed = _path_changed(previous, new_value, preserve_ends=True) if field == "route_m" else previous != new_value
        if changed:
            world_changes[field] = new_value
    if world_changes:
        ops.append(dict(op="world", set=world_changes))
    return ops, matches


def _free_id(typ, old, ops, reserved_ids=()):
    taken = {o["id"] for o in old} | {op["entity"]["id"] for op in ops if op["op"] == "add"} | set(reserved_ids)
    i = 1
    while f"{typ}_{i}" in taken:
        i += 1
    return f"{typ}_{i}"
