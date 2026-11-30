"""Count how Kiro was used on this project, from Kiro's own session logs, and write docs/kiro_usage.json.

    python experiments/kiro_usage/kiro_usage.py [--sessions ~/.kiro/sessions/<workspace-hash>]

Only aggregate counts and workflow/hook/steering names are written: no prompts, file contents, paths or credentials.
Workflow verdicts come from docs/kiro_workflow/*/verdict.json (copied from the workflow runs).
"""
import argparse
import collections
import glob
import json
import os
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--sessions", default=None, help="Kiro session folder for this workspace")
    args = parser.parse_args()
    folders = [args.sessions] if args.sessions else glob.glob(os.path.expanduser("~/.kiro/sessions/*"))
    sessions, tools, hooks, workflows, modes, models, dates = 0, collections.Counter(), collections.Counter(), set(), \
        collections.Counter(), collections.Counter(), []
    steering_docs, steering_loads = collections.Counter(), 0
    for folder in folders:
        for meta_file in glob.glob(os.path.join(folder, "*/session.json")):
            meta = json.load(open(meta_file, encoding="utf-8"))
            if not any("kiro_project" in p for p in meta.get("workspacePaths", [])):
                continue
            sessions += 1
            modes[meta.get("agentMode", "unknown")] += 1
            models[meta.get("modelId", "unknown")] += 1
            dates.append(meta.get("createdAt", "")[:10])
            for line in open(Path(meta_file).with_name("messages.jsonl"), encoding="utf-8", errors="ignore"):
                try:
                    p = json.loads(line)["payload"]
                except (ValueError, KeyError):
                    continue
                kind = p.get("type")
                if kind == "tool_call":
                    tools[p.get("title") or p.get("toolName")] += 1
                    workflows.update(re.findall(r"'workflowName': '([^']+)'", str(p.get("_meta", ""))))
                elif kind == "ContextualHookInvoked":
                    hooks[p.get("name", "hook")] += 1
                elif kind == "steering_inclusion":
                    steering_loads += 1
                    steering_docs.update(re.findall(r"steering/([\w-]+\.md)", str(p.get("documents", ""))))
    verdicts = {}
    for v in sorted((ROOT / "docs/kiro_workflow").glob("*/verdict.json")):
        try:
            verdicts[v.parent.name] = json.loads(v.read_text(encoding="utf-8")).get("verdict", "recorded")
        except ValueError:
            verdicts[v.parent.name] = "recorded"
    kiro = ROOT / ".kiro"
    record = dict(
        source="Kiro session logs (~/.kiro/sessions) for this workspace; aggregate counts only",
        sessions=sessions, first_day=min(dates) if dates else None, last_day=max(dates) if dates else None,
        agent_modes=dict(modes.most_common()), models=dict(models.most_common()),
        agent_tool_calls=sum(tools.values()), tool_calls_by_kind=dict(tools.most_common(10)),
        workflows=sorted(workflows), workflow_verdicts=verdicts,
        hook_runs=sum(hooks.values()), hook_runs_by_hook=dict(hooks.most_common()),
        steering_inclusions=steering_loads, steering_documents=dict(steering_docs.most_common()),
        repository=dict(specs=len(list(kiro.glob("specs/*/requirements.md"))), steering_files=len(list(kiro.glob("steering/*.md"))),
                        hooks=len(list(kiro.glob("hooks/*.json"))), custom_agents=len(list(kiro.glob("agents/*.md"))),
                        mcp_servers=len(json.loads((kiro / "settings/mcp.json").read_text(encoding="utf-8"))["mcpServers"])),
    )
    out = ROOT / "docs/kiro_usage.json"
    out.write_text(json.dumps(record, indent=2), encoding="utf-8")
    print(json.dumps({k: record[k] for k in ("sessions", "agent_tool_calls", "hook_runs", "steering_inclusions", "workflows")}, indent=1))
    print(f"wrote {out}")


if __name__ == "__main__":
    main()
