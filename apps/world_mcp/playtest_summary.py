"""Playtest report v2 (R-17): seeded start jitter, fall points and per-controller aggregates.

Pure functions (no Unreal), shared by playtest.py (plans the runs) and playtest_worker.py (summarizes them).
Run 0 always starts exactly at the drawn route start, so runs=1 is the old single-run playtest.
Runs 1..N-1 start inside a JITTER_RADIUS_M disc around it, drawn from numpy default_rng(seed).
"""
import math
import statistics

import numpy as np

from world_store import river_x_at, river_half_width

JITTER_RADIUS_M = 0.5
MAX_RUNS = 20
YAW_NOTE = ("start yaw is not jittered: the engine reset command has no yaw field and every controller input "
            "(goal vectors, velocity, ground and wall rays) is in world axes, so facing does not enter the controllers")


def plan_runs(start, runs, seed, problem=None, tries=50):
    """[{run, seed, jitter_m, start_m, draws}] for runs 0..runs-1. problem(p) -> str|None rejects invalid starts
    (water, house, world edge); a rejected draw is redrawn from the same generator (counted in 'draws')."""
    rng = np.random.default_rng(seed)
    plan = [dict(run=0, seed=seed, jitter_m=[0.0, 0.0], start_m=[float(start[0]), float(start[1])], draws=0)]
    for i in range(1, runs):
        for draws in range(1, tries + 1):
            r = JITTER_RADIUS_M * math.sqrt(float(rng.uniform())); a = float(rng.uniform(0, 2 * math.pi))
            j = [round(r * math.cos(a), 4), round(r * math.sin(a), 4)]
            p = [round(start[0] + j[0], 4), round(start[1] + j[1], 4)]
            if not problem or not problem(p):
                break
        else:
            raise ValueError(f"no valid jittered start found for run {i} within {tries} draws")
        plan.append(dict(run=i, seed=seed, jitter_m=j, start_m=p, draws=draws))
    return plan


def _in_polygon(p, poly):
    inside = False
    for (x0, y0), (x1, y1) in zip(poly, poly[1:] + poly[:1]):
        if (y0 > p[1]) != (y1 > p[1]) and p[0] < x0 + (x1 - x0) * (p[1] - y0) / (y1 - y0):
            inside = not inside
    return inside


def water_at(p, scene):
    """Id of the river/lake whose water footprint contains p, else None."""
    for e in scene["entities"]:
        if e["type"] == "river" and abs(p[0] - river_x_at(e, p[1])) <= river_half_width(e) and 0 <= p[1] <= scene["world_size_m"][1]:
            return e["id"]
        if e["type"] == "lake":
            if e.get("outline_m"):
                if _in_polygon(p, e["outline_m"]):
                    return e["id"]
            elif all(abs(p[i] - e["center_m"][i]) <= e["size_m"][i] / 2 for i in (0, 1)):
                return e["id"]
    return None


def fall_point(trace, scene):
    """For a fall: the last grounded position [x, y] (last support) and the water entity under the final position."""
    last = next((s for s in reversed(trace) if s.get("grounded")), None)
    end = trace[-1]["position"][:2]
    return dict(last_support_m=[round(v, 3) for v in last["position"][:2]] if last else None,
                last_floor=last.get("floor_source_id") if last else None,
                final_m=[round(v, 3) for v in end], fell_into=water_at(end, scene))


def aggregate(rows, seed):
    """Per controller, in first-seen order: k/N, falls, timeouts, sim-time stats of successful runs, jumps, fall points."""
    out = []
    for c in dict.fromkeys(r["controller"] for r in rows):
        g = [r for r in rows if r["controller"] == c]
        ok = [r["simulation_s"] for r in g if r["result"] == "success"]
        n, k = len(g), len(ok)
        out.append(dict(controller=c, controller_kind=g[0]["controller_kind"], runs=n, successes=k,
                        falls=sum(r["result"] == "fall" for r in g), timeouts=sum(r["result"] == "timeout" for r in g),
                        missed_checkpoints=sum(r["result"] == "missed_checkpoint" for r in g),
                        success_rate=round(k / n, 4) if n else None, label=f"{k}/{n} runs, seed {seed}",
                        success_sim_s=dict(median=round(statistics.median(ok), 3), min=min(ok), max=max(ok)) if ok else None,
                        jumps=sum(r.get("jumps", 0) for r in g),
                        bridge_crossed_runs=sum(any(b["crossed"] for b in r.get("bridge_crossings", [])) for r in g),
                        fall_points=[dict(run=r["run"], **r["fall_point"]) for r in g if r.get("fall_point")]))
    return out
