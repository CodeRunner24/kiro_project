"""R-15 evidence: a store world synced into the open Unreal Editor, revised, synced again, captured, played.

Needs the SketchWorld editor open (MCP on 127.0.0.1:8001) with the SketchWorldTools toolset registered.

    python experiments/editor_live/run.py [--world editor_live]

Inputs (read-only): Content/Scenes/drawing_v3_a.json (code-drawn drawing v3 a, CV scene) and the revision ops
experiments/drawing_v3/artifacts/revision/ops.json (diff of drawing v3 a -> b). Outputs: artifacts/*.json, *.png,
mcp_session.jsonl. Refuses to reuse an existing store world (history is kept; pass a new --world).
"""
import argparse
import asyncio
import json
import pathlib
import sys
import time

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "apps" / "world_mcp"))
from editor_sync import EditorSync, SW  # noqa: E402
from world_store import WorldStore  # noqa: E402

ART = HERE / "artifacts"
FIXTURE = "drawing_v3_a"
OPS = ROOT / "experiments" / "drawing_v3" / "artifacts" / "revision" / "ops.json"


def save(name, data):
    (ART / name).write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")


def names(summary):
    return {e["id"]: e["actor_name"] for e in summary["entities"]}


def log_lines(sync, pattern):
    try:
        return sync.editor.call("EditorToolset.LogsToolset", "GetLogEntries", category="LogTemp", pattern=pattern, maxEntries=20)
    except Exception as e:  # recorded, not hidden
        return f"ERR {type(e).__name__}: {e}"[:500]


async def mcp_session(world, out):
    """Scripted stdio MCP client against apps/world_mcp/server.py (not the Kiro agent)."""
    from mcp import ClientSession, StdioServerParameters
    from mcp.client.stdio import stdio_client
    params = StdioServerParameters(command=sys.executable, args=[str(ROOT / "apps" / "world_mcp" / "server.py")])
    async with stdio_client(params) as (read, write):
        async with ClientSession(read, write) as s:
            await asyncio.wait_for(s.initialize(), 60)
            for tool, args in [("inspect_world", dict(world=world)), ("sync_to_editor", dict(world=world)),
                               ("capture_editor_view", dict(world=world, view="perspective"))]:
                t = time.perf_counter()
                r = await s.call_tool(tool, args)
                text = "".join(getattr(c, "text", "") for c in r.content)
                try:
                    result = json.loads(text)
                except ValueError:
                    result = text
                if tool == "inspect_world" and isinstance(result, dict):  # keep the log short: revision + ids
                    result = dict(revision=result.get("revision"), entity_ids=[e["id"] for e in result.get("entities", [])])
                out.append(dict(client="scripted MCP client, not the Kiro agent", server="apps/world_mcp/server.py (stdio)",
                                tool=tool, arguments=args, is_error=r.isError, wall_s=round(time.perf_counter() - t, 3),
                                result=result))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--world", default="editor_live")
    a = ap.parse_args()
    ART.mkdir(parents=True, exist_ok=True)
    store, sync = WorldStore(), EditorSync()
    if a.world in store.list():
        sys.exit(f"World {a.world!r} already exists in the store; pass a new --world")
    t_all = time.perf_counter()
    res = dict(world=a.world, fixture=f"Content/Scenes/{FIXTURE}.json", ops=str(OPS.relative_to(ROOT)),
               started_utc=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), runs=1)
    res["level"] = sync.editor.call("editor_toolset.toolsets.scene.SceneTools", "get_current_level")
    res["builder"] = sync.find_builder()
    res["clear_before"] = sync.editor.call(SW, "clear_generated", builder=res["builder"])
    store.create(a.world, FIXTURE)
    scene1 = store.effective(a.world)
    r1 = sync.sync(scene1)
    save("sync_r1.json", r1)
    res["r1"] = dict(store_revision=scene1["scene_revision"], applied=r1["applied"], verified=r1["verified"],
                     missing=r1["missing"], extra=r1["extra"], wall_s=r1["wall_s"])
    world_size = scene1["world_size_m"]
    for view in ("overview", "perspective"):
        res[f"capture_r1_{view}"] = sync.capture(world_size, view, str(ART / f"r1_{view}.png"))
    names1 = names(r1["summary"])
    ops = json.loads(OPS.read_text(encoding="utf-8"))
    t = time.perf_counter()
    patch = store.patch(a.world, scene1["scene_revision"], ops, "apply")
    save("patch_r2.json", patch)
    res["patch"] = dict(applied=patch.get("applied"), new_revision=patch.get("new_revision"),
                        updated=[u["id"] for u in patch.get("updated", [])], unchanged=patch.get("unchanged"),
                        wall_s=round(time.perf_counter() - t, 3))
    scene2 = store.effective(a.world)
    r2 = sync.sync(scene2)
    save("sync_r2.json", r2)
    names2 = names(r2["summary"])
    changed = set(res["patch"]["updated"])
    # The terrain's Signature includes the river (banks follow the river), so a river change also updates terrain_1.
    expected_updated = changed | ({"terrain_1"} if "river_1" in changed else set())
    unchanged_ids = sorted(set(names1) - expected_updated)
    res["r2"] = dict(store_revision=scene2["scene_revision"], applied=r2["applied"], verified=r2["verified"],
                     missing=r2["missing"], extra=r2["extra"], wall_s=r2["wall_s"],
                     expected_updated=sorted(expected_updated), expected_unchanged=unchanged_ids,
                     counts_match=r2["applied"].get("updated") == len(expected_updated)
                     and r2["applied"].get("unchanged") == len(unchanged_ids) and r2["applied"].get("created") == 0
                     and r2["applied"].get("removed") == 0,
                     unchanged_actor_names_identical=all(names1[i] == names2.get(i) for i in unchanged_ids),
                     all_actor_names_identical=names1 == names2, actor_names_r1=names1, actor_names_r2=names2)
    for view in ("overview", "perspective"):
        res[f"capture_r2_{view}"] = sync.capture(world_size, view, str(ART / f"r2_{view}.png"))
    # Play In Editor for 5 s. The builder copy in the PIE world applies the synced document (log line below).
    pie = dict(start=sync.play_in_editor())
    time.sleep(5)
    pie["capture_during_pie"] = sync.capture(world_size, "perspective", str(ART / "pie_perspective.png"))
    pie["log"] = log_lines(sync, "SketchWorld")
    lines = pie["log"] if isinstance(pie["log"], list) else []
    pie["played_synced_world"] = any("PIE: applying the editor-synced scene" in l for l in lines) and not any(
        "baseline input" in l for l in lines[-3:])
    pie["stop"] = sync.stop_play()
    res["pie"] = pie
    res["summary_after_pie"] = sync.summary()
    res["names_after_pie_identical"] = names(res["summary_after_pie"]) == names2
    session = []
    asyncio.run(mcp_session(a.world, session))
    with open(ART / "mcp_session.jsonl", "a", encoding="utf-8") as f:
        for rec in session:
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")
    res["mcp_session"] = [dict(tool=r["tool"], is_error=r["is_error"], wall_s=r["wall_s"]) for r in session]
    res["total_s"] = round(time.perf_counter() - t_all, 3)
    save("results.json", res)
    print(json.dumps({k: res[k] for k in ("r1", "patch", "total_s")}, indent=1)[:3000])
    print("r2 counts_match", res["r2"]["counts_match"], "unchanged names identical", res["r2"]["unchanged_actor_names_identical"])


if __name__ == "__main__":
    main()
