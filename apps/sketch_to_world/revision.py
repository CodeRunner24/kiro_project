"""Second drawing -> patch for the existing world (R-03, R-11). Spec: .kiro/specs/drawing-to-world/ task 10.

Entities are matched per type by an optimal assignment (R-14; labels/ids from the new drawing are NOT identity):
cost = center distance + 0.5 x (|dx size| + |dy size|), solved with scipy's linear_sum_assignment.
Matched entities keep the OLD id; only geometry that moved more than a tolerance becomes an update.
A match is `ambiguous` when another old entity of the same type costs less than AMBIGUOUS_MARGIN_M more.
"""
import math

import numpy as np
from scipy.optimize import linear_sum_assignment

GEOM = ("center_m", "size_m", "yaw_deg", "path_m", "width_m", "tree_points_m", "outline_m")
TOL_M = 0.35          # extraction jitter below this is not a change
MAX_MATCH_M = 8.0     # farther than this -> delete + add, never a silent move
AMBIGUOUS_MARGIN_M = 1.5
_GATED = 1e6          # cost of a pair whose centers are farther apart than MAX_MATCH_M


def _changed(a, b):
    if isinstance(a, list) and isinstance(b, list):
        if len(a) != len(b):
            return True
        return any(_changed(x, y) for x, y in zip(a, b))
    if isinstance(a, (int, float)) and isinstance(b, (int, float)):
        return abs(a - b) > TOL_M
    return a != b


def _cost(o, n):
    d = math.dist(o["center_m"][:2], n["center_m"][:2])
    if d > MAX_MATCH_M:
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


def diff(old_scene, new_scene):
    old = [e for e in old_scene["entities"]]
    new = [e for e in new_scene["entities"]]
    ops, matches = [], []
    assigned = _assign(old, new)
    used = {best["id"] for best, *_ in assigned.values()}
    for i, n in enumerate(new):
        if i not in assigned:
            ent = {k: v for k, v in n.items() if k != "provenance"}
            ent["id"] = _free_id(n["type"], old, ops)
            ops.append(dict(op="add", entity=ent)); continue
        best, cost, margin, n_cand = assigned[i]
        fields = {k: n[k] for k in GEOM if k in n and k in best and _changed(best[k], n[k])}
        if "yaw_deg" in n and "yaw_deg" not in best and abs(n["yaw_deg"]) > 0.5:
            fields["yaw_deg"] = n["yaw_deg"]
        matches.append(dict(old_id=best["id"], new_extraction_id=n["id"], type=n["type"],
                            center_shift_m=round(math.dist(best["center_m"][:2], n["center_m"][:2]), 3), changed=sorted(fields),
                            cost=round(cost, 3), margin=margin if math.isinf(margin) else round(margin, 3), candidates=n_cand,
                            ambiguous=n_cand >= 2 and margin < AMBIGUOUS_MARGIN_M))
        if fields:
            ops.append(dict(op="update", id=best["id"], set=fields))
    for o in old:
        if o["id"] not in used and o["type"] != "terrain":
            ops.append(dict(op="delete", id=o["id"]))
    return ops, matches


def _free_id(typ, old, ops):
    taken = {o["id"] for o in old} | {op["entity"]["id"] for op in ops if op["op"] == "add"}
    i = 1
    while f"{typ}_{i}" in taken:
        i += 1
    return f"{typ}_{i}"
