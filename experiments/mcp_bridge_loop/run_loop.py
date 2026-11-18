"""End-to-end check of the MCP tools against real Unreal (R-03, R-04, R-05, R-06, R-07).

A scripted MCP stdio client (not the Kiro agent) calls the same tools Kiro will call:
create world -> manual edit -> playtest -> widen river -> playtest -> lengthen bridge -> playtest.
Every request/response is saved to artifacts/transcript.json.

    python -u experiments/mcp_bridge_loop/run_loop.py
"""
import asyncio
import json
import shutil
import sys
import time
from pathlib import Path

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
OUT = HERE / "artifacts"
WORLD = f"mcp_loop_{time.strftime('%Y%m%d_%H%M%S')}"
ROUTE = [[22.2, 31.1], [38.0, 37.5], [61.9, 37.5], [71.9, 43.85]]  # Route Lab example route, meters


async def main():
    OUT.mkdir(parents=True, exist_ok=True)
    log = []
    t0 = time.perf_counter()
    params = StdioServerParameters(command=sys.executable, args=[str(ROOT / "apps/world_mcp/server.py")])
    async with stdio_client(params) as (read, write):
        async with ClientSession(read, write) as s:
            await s.initialize()

            async def call(tool, **args):
                t = time.perf_counter()
                r = await s.call_tool(tool, args)
                text = r.content[0].text if r.content else ""
                try:
                    data = json.loads(text)
                except ValueError:
                    data = text
                log.append(dict(tool=tool, arguments=args, is_error=r.isError, seconds=round(time.perf_counter() - t, 3), result=data))
                print(f"[{time.perf_counter() - t0:7.1f}s] {tool} -> {'ERROR ' if r.isError else ''}{str(text)[:160]}", flush=True)
                if r.isError:
                    raise RuntimeError(text)
                return data

            async def playtest(label):
                job = (await call("run_playtest", world=WORLD, route_m=ROUTE, controller="both"))["job_id"]
                while True:
                    await asyncio.sleep(2)
                    st = await s.call_tool("get_playtest", dict(job_id=job))
                    data = json.loads(st.content[0].text)
                    if data["phase"] in ("completed", "failed", "cancelled"):
                        log.append(dict(tool="get_playtest", arguments=dict(job_id=job), is_error=st.isError, result=data, label=label))
                        print(f"[{time.perf_counter() - t0:7.1f}s] get_playtest {label} -> {data['phase']} "
                              f"{[(r['controller'], r['result'], [c['crossed'] for c in r['bridge_crossings']]) for r in data.get('result', {}).get('results', [])]}", flush=True)
                        if data["phase"] != "completed":
                            raise RuntimeError(data["message"])
                        shutil.copy(data["files"]["plot"], OUT / f"{label}.png")
                        return data

            await call("create_world", name=WORLD, from_scene="baseline")
            await call("record_manual_edit", world=WORLD, entity_id="house_1", property="material_type", value="stone")
            await playtest("1_baseline")
            w = await call("inspect_world", world=WORLD)
            river = [dict(op="update", id="river_1", set=dict(size_m=[22.0, 75.0, 0.2]))]
            await call("apply_scene_patch", world=WORLD, expected_revision=w["revision"], operations=river, mode="preview")
            await call("apply_scene_patch", world=WORLD, expected_revision=w["revision"], operations=river, mode="apply")
            await playtest("2_wide_river")
            w = await call("inspect_world", world=WORLD)
            need = w["bridge_checks"][0]["min_length_to_reach_both_banks_m"]
            bridge = [dict(op="update", id="bridge_1", set=dict(size_m=[need + 6.0, 4.0, 0.4]))]
            await call("apply_scene_patch", world=WORLD, expected_revision=w["revision"], operations=bridge, mode="apply")
            await playtest("3_longer_bridge")
            final = await call("inspect_world", world=WORLD)
    summary = dict(world=WORLD, route_m=ROUTE, wall_s=round(time.perf_counter() - t0, 2), client="scripted MCP stdio client (not the Kiro agent)",
                   house_material_after=next(e["material_type"] for e in final["entities"] if e["id"] == "house_1"),
                   revisions=final["revision"],
                   playtests={e["label"]: [{k: r[k] for k in ("controller", "result", "simulation_s", "floor_sequence", "bridge_crossings", "final_position_m")}
                                           for r in e["result"]["result"]["results"]] for e in log if e.get("label")})
    (OUT / "transcript.json").write_text(json.dumps(log, indent=2, ensure_ascii=False), encoding="utf-8")
    (OUT / "summary.json").write_text(json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps(summary, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    asyncio.run(main())
