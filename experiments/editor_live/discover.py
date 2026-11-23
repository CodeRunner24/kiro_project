"""R-15 discovery: record what Unreal Editor's own MCP server offers (raw, unchanged).

Calls list_toolsets and describe_toolset for every toolset through apps/world_mcp/unreal_editor.py
and writes each raw response to artifacts/toolsets/<toolset>.json plus index.json with timings.
Needs the SketchWorld editor open (MCP on 127.0.0.1:8001).

    python experiments/editor_live/discover.py
"""
import json
import pathlib
import re
import sys
import time

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "apps" / "world_mcp"))
from unreal_editor import UnrealEditor  # noqa: E402

OUT = pathlib.Path(__file__).resolve().parent / "artifacts" / "toolsets"


def toolset_names(listing):
    """Names from the raw list_toolsets response.

    UE 5.8 answers with text lines '- Module.Toolset: description' (descriptions are localized);
    a dict/list answer is also accepted."""
    if isinstance(listing, str):
        return re.findall(r"^- ([A-Za-z0-9_]+\.[A-Za-z0-9_.]+):", listing, flags=re.M)
    items = listing
    if isinstance(listing, dict):
        items = next((v for v in listing.values() if isinstance(v, list)), [])
    names = []
    for it in items:
        if isinstance(it, str):
            names.append(it)
        elif isinstance(it, dict):
            names.append(it.get("name") or it.get("toolset_name"))
    return [n for n in names if n]


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    ed = UnrealEditor(timeout=120)
    t0 = time.perf_counter()
    listing = ed.tool("list_toolsets")
    index = dict(url=ed.url, started_utc=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
                 list_toolsets_s=round(time.perf_counter() - t0, 3), toolsets=[])
    (OUT / "_list_toolsets.json").write_text(json.dumps(listing, indent=2, ensure_ascii=False), encoding="utf-8")
    for name in toolset_names(listing):
        t = time.perf_counter()
        try:
            raw, err = ed.tool("describe_toolset", dict(toolset_name=name)), None
        except Exception as e:  # recorded, not hidden
            raw, err = None, f"{type(e).__name__}: {e}"
        dt = round(time.perf_counter() - t, 3)
        (OUT / f"{name}.json").write_text(json.dumps(raw, indent=2, ensure_ascii=False), encoding="utf-8")
        tools = [x.get("name") for x in raw.get("tools", [])] if isinstance(raw, dict) else []
        index["toolsets"].append(dict(name=name, describe_s=dt, tool_count=len(tools), error=err))
        print(f"{name}: {len(tools)} tools ({dt} s){' ERROR ' + err if err else ''}")
    index["total_s"] = round(time.perf_counter() - t0, 3)
    (OUT / "index.json").write_text(json.dumps(index, indent=2), encoding="utf-8")
    print("wrote", OUT, "total", index["total_s"], "s")


if __name__ == "__main__":
    main()
