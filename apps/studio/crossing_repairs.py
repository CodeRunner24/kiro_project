"""Candidate repairs derived from the effective route and river, before user approval."""

import math

from world_store import (
    BANK_MARGIN_M, bridge_checks, river_half_width, river_x_at,
    route_crossing_checks, validate_scene, wet_route_segments,
)


def _deck_on_crossing(deck, river, pieces):
    first, last = pieces[0][2], pieces[-1][3]
    if first[0] > last[0]:
        first, last = last, first
    if math.dist(first, last) < .1:
        return None
    yaw = math.atan2(last[1] - first[1], last[0] - first[0])
    c, s = math.cos(yaw), math.sin(yaw)
    center = [round((a + b) / 2, 3) for a, b in zip(first, last)]
    points = [p for piece in pieces for p in piece[2:]]
    along = max(abs(c * (x - center[0]) + s * (y - center[1])) for x, y in points)
    across = max(abs(-s * (x - center[0]) + c * (y - center[1])) for x, y in points)
    result = {**deck, "center_m": center + [deck["center_m"][2]], "yaw_deg": round(math.degrees(yaw), 2),
              "size_m": [deck["size_m"][0], round(max(deck["size_m"][1], 2 * (across + .75)), 3), deck["size_m"][2]]}
    length = bridge_checks([river, result])[0]["proposed_length_m"]
    if length is None:
        return None
    result["size_m"][0] = round(max(deck["size_m"][0], length, 2 * (along + BANK_MARGIN_M + .25)), 3)
    return result


def _deck_ends(deck, clearance):
    x, y = deck["center_m"][:2]
    half = deck["size_m"][0] / 2 + clearance
    yaw = math.radians(deck.get("yaw_deg", 0))
    return [[x + sign * half * math.cos(yaw), y + sign * half * math.sin(yaw)] for sign in (-1, 1)]


def _at_distance(route, distances, target):
    for i, (a, b) in enumerate(zip(distances, distances[1:])):
        if a <= target <= b and b > a:
            f = (target - a) / (b - a)
            return [x + f * (y - x) for x, y in zip(route[i], route[i + 1])]
    return route[-1]


def _bank_waypoints(river, a, b, side, world_width):
    """Join two near-bank points by following the outside of the river bends."""
    low, high = sorted((a[1], b[1]))
    knot_ys = [p[1] for p in river.get("path_m", []) if low < p[1] < high]
    ys = [a[1], *sorted(knot_ys, reverse=a[1] > b[1]), b[1]]
    clearance = river_half_width(river) + 1.2
    return [[max(.1, min(world_width - .1, river_x_at(river, y) + side * clearance)), y] for y in ys]


def _bezier(a, tangent_a, b, tangent_b):
    reach = math.dist(a, b) * .42
    p = [x + reach * v for x, v in zip(a, tangent_a)]
    q = [x - reach * v for x, v in zip(b, tangent_b)]
    return [
        [(1 - t)**3 * x + 3 * t * (1 - t)**2 * y + 3 * t**2 * (1 - t) * z + t**3 * w
         for x, y, z, w in zip(a, p, q, b)]
        for t in (0.0, .2, .4, .6, .8, 1.0)
    ]


def _direction(a, b):
    length = max(.0001, math.dist(a, b))
    return [(y - x) / length for x, y in zip(a, b)]


def _send_to_bridge(scene, river, pieces, deck, smooth):
    route = scene["route_m"]
    distances = [0.0]
    for a, b in zip(route, route[1:]):
        distances.append(distances[-1] + math.dist(a, b))
    enter, leave = pieces[0][0], pieces[-1][1]
    lead_in = 11 if smooth else 3
    from_d, to_d = max(0, enter - lead_in), min(distances[-1], leave + lead_in)
    a, b = _at_distance(route, distances, from_d), _at_distance(route, distances, to_d)
    w, h = scene["world_size_m"]
    ends = sorted(_deck_ends(deck, 2.0 if smooth else .3))
    side = -1 if a[0] < river_x_at(river, a[1]) else 1
    approach, departure = ends if side == -1 else ends[::-1]
    if any(not (0 <= x <= w and 0 <= y <= h) for x, y in ends):
        return None
    prefix = [pt for d, pt in zip(distances, route) if d < from_d]
    suffix = [pt for d, pt in zip(distances, route) if d > to_d]
    if smooth:
        axis = _direction(approach, departure)
        arrive = _direction(_at_distance(route, distances, max(0, from_d - 2)), a)
        exit_to = _direction(b, _at_distance(route, distances, min(distances[-1], to_d + 2)))
        joins = [*_bezier(a, arrive, approach, axis), *_bezier(departure, axis, b, exit_to)]
    else:
        joins = [a, *_bank_waypoints(river, a, approach, side, w), approach, departure,
                 *_bank_waypoints(river, departure, b, -side, w), b]
    result = []
    for point in prefix + joins + suffix:
        point = [round(v, 3) for v in point]
        if not result or point != result[-1]:
            result.append(point)
    return result


def crossing_repairs(scene):
    """Preview repairs that reduce the number of unsupported river crossings."""
    route = scene.get("route_m", [])
    entities = scene["entities"]
    before = route_crossing_checks(entities, route)
    unsupported = sum(not row["supported"] for row in before)
    if not unsupported:
        return []

    def proposal(kind, ops, candidate, bridge_id):
        if validate_scene(candidate):
            return None
        after = route_crossing_checks(candidate["entities"], candidate["route_m"])
        if len(after) < len(before) or sum(not row["supported"] for row in after) >= unsupported:
            return None
        return dict(kind=kind, bridge=bridge_id, operations=ops, before=before, after=after, scene=candidate)

    decks = {e["id"]: e for e in entities if e["type"] == "bridge"}
    for river in (e for e in entities if e["type"] == "river"):
        rows = [row for row in before if row["river"] == river["id"]]
        for pieces, row in zip(wet_route_segments(river, route), rows):
            if row["supported"]:
                continue
            active = sorted(row["bridges"], key=lambda item: item["max_lateral_offset_m"])
            existing = next((entry for entry in active
                             if not entry["reaches_both_banks"] and entry["max_lateral_offset_m"] <= entry["deck_half_width_m"] + 3), None)
            choices = []
            if existing is not None:
                deck = decks[existing["bridge"]]
                aligned = _deck_on_crossing(deck, river, pieces)
                if aligned is not None:
                    candidate = {**scene, "entities": [aligned if e["id"] == deck["id"] else e for e in entities]}
                    fields = {field: aligned[field] for field in ("center_m", "size_m", "yaw_deg")}
                    ops = [dict(op="update", id=deck["id"], set=fields)]
                    choices.append(proposal("align", ops, candidate, deck["id"]))
            for entry in active:
                if not entry["reaches_both_banks"]:
                    continue
                bridge_id = entry["bridge"]
                for smooth in (True, False):
                    reroute = _send_to_bridge(scene, river, pieces, decks[bridge_id], smooth)
                    changed = reroute and proposal("reroute", [dict(op="world", set=dict(route_m=reroute))],
                                                   {**scene, "route_m": reroute}, bridge_id)
                    if changed:
                        choices.append(changed)
                        break
                if changed:
                    break
            ids = {e["id"] for e in entities}
            i = 1
            while f"bridge_{i}" in ids:
                i += 1
            new_id = f"bridge_{i}"
            blank = dict(id=new_id, type="bridge", center_m=[0, 0, 0], size_m=[.1, 3.6, .4], material_type="wood",
                         description="Bridge proposed at the gameplay crossing.", drawing_color="",
                         provenance={"geometry": "Studio crossing preview"})
            added = _deck_on_crossing(blank, river, pieces)
            if added is not None:
                choices.append(proposal("add", [dict(op="add", entity=added)],
                                        {**scene, "entities": entities + [added]}, new_id))
            viable = [choice for choice in choices if choice]
            if viable:
                return viable
    return []
