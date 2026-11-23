"""Engine-observed stalls and conservative relocation proposals for route rocks."""

import math
from statistics import median

from world_store import _clip_box, scene_sha256, validate_scene


def stalled_at_obstacle(trace):
    """A grounded character repeatedly sensing the same entity while barely moving."""
    samples = []
    for state in reversed(trace):
        entity = state.get("movement_obstacle_id")
        if not entity or not state.get("grounded") or math.hypot(*state["velocity"][:2]) > .25:
            break
        if samples and entity != samples[0]["movement_obstacle_id"]:
            break
        samples.append(state)
    if len(samples) < 2 or samples[0]["simulation_time_s"] - samples[-1]["simulation_time_s"] < 1.0:
        return None
    return dict(entity=entity, position_m=[round(median(s["position"][i] for s in samples), 3) for i in (0, 1)])


def _route_hits(route, center, half):
    bounds = [(center[i] - half[i], center[i] + half[i]) for i in (0, 1)]
    return any(_clip_box(a, b, bounds) for a, b in zip(route, route[1:]))


def rock_repairs(scene, result):
    """Move a measured rock to nearby dry, clear land, keeping the route and start fixed."""
    route = scene.get("route_m", [])
    if (len(route) < 2 or result.get("metadata", {}).get("scene_sha256") != scene_sha256(scene)
            or result.get("route", {}).get("input_m") != route):
        return []
    entities = scene["entities"]
    if any(e["type"] in {"river", "lake"} for e in entities):
        return []  # This relocation check assumes a continuous dry terrain.
    incidents = [r["stalled_at"] for r in result["results"] if r.get("stalled_at")]
    choices = []
    for rock in (e for e in entities if e["type"] == "rock"):
        hits = [event["position_m"] for event in incidents if event["entity"] == rock["id"]]
        if not hits:
            continue
        x, y, z = rock["center_m"]
        clearance = math.hypot(*rock["size_m"][:2]) / 2 + 1.5
        if not _route_hits(route, (x, y), (clearance, clearance)):
            continue
        centers = ((x + dx * k * clearance, y + dy * k * clearance, z)
                   for k in (1.5, 2, 2.5) for dx, dy in ((0, 1), (0, -1), (1, 0), (-1, 0)))
        for center in centers:
            if any(not clearance <= center[i] <= scene["world_size_m"][i] - clearance for i in (0, 1)):
                continue
            if _route_hits(route, center, (clearance, clearance)):
                continue
            if any(math.dist(center[:2], e["center_m"][:2]) <= clearance + math.hypot(*e["size_m"][:2]) / 2
                   for e in entities if e["id"] != rock["id"] and e["type"] in
                   {"house", "rock", "tower", "fence", "windmill", "watermill", "well", "tent", "stall", "forest"}):
                continue
            position = [round(v, 3) for v in center]
            candidate = {**scene, "entities": [{**e, "center_m": position} if e["id"] == rock["id"] else e for e in entities]}
            if not validate_scene(candidate):
                choices.append(dict(kind=f"move:{rock['id']}", entity=rock["id"], scene=candidate, runs=len(hits),
                                    marker=[median(p[i] for p in hits) for i in (0, 1)],
                                    operations=[dict(op="update", id=rock["id"], set=dict(center_m=position))]))
                break
    return choices
