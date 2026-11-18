"""Second drawing -> patch for the existing world (R-03, R-11). Spec: .kiro/specs/drawing-to-world/ task 10.

Entities are matched by type, then by nearest center (labels/ids from the new drawing are NOT identity).
Matched entities keep the OLD id; only geometry that moved more than a tolerance becomes an update.
"""
import math

GEOM = ("center_m", "size_m", "yaw_deg", "path_m", "width_m", "tree_points_m")
TOL_M = 0.35          # extraction jitter below this is not a change
MAX_MATCH_M = 8.0     # farther than this -> delete + add, never a silent move


def _changed(a, b):
    if isinstance(a, list) and isinstance(b, list):
        if len(a) != len(b):
            return True
        return any(_changed(x, y) for x, y in zip(a, b))
    if isinstance(a, (int, float)) and isinstance(b, (int, float)):
        return abs(a - b) > TOL_M
    return a != b


def diff(old_scene, new_scene):
    old = [e for e in old_scene["entities"]]
    new = [e for e in new_scene["entities"]]
    ops, matches, used = [], [], set()
    for n in new:
        cands = [o for o in old if o["type"] == n["type"] and o["id"] not in used]
        best = min(cands, key=lambda o: math.dist(o["center_m"][:2], n["center_m"][:2]), default=None)
        if best is None or math.dist(best["center_m"][:2], n["center_m"][:2]) > MAX_MATCH_M:
            ent = {k: v for k, v in n.items() if k != "provenance"}
            ent["id"] = _free_id(n["type"], old, ops)
            ops.append(dict(op="add", entity=ent)); continue
        used.add(best["id"])
        fields = {k: n[k] for k in GEOM if k in n and k in best and _changed(best[k], n[k])}
        if "yaw_deg" in n and "yaw_deg" not in best and abs(n["yaw_deg"]) > 0.5:
            fields["yaw_deg"] = n["yaw_deg"]
        matches.append(dict(old_id=best["id"], new_extraction_id=n["id"], type=n["type"],
                            center_shift_m=round(math.dist(best["center_m"][:2], n["center_m"][:2]), 3), changed=sorted(fields)))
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
