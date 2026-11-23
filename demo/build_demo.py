"""Build the R-27 recorded browser demo (a static site) from git-tracked, recorded artifacts.

    python demo/build_demo.py --out demo/_site

Every shown number is read from an artifact's JSON by an RFC 6901 pointer listed in demo/manifest.json;
nothing is typed by hand. Every listed file must be tracked by git and unchanged against HEAD.
Files are copied to <out>/a/<repo-relative path>; nothing is duplicated into git.
Standard library only, so the GitHub Pages workflow needs no extra packages.
"""
import argparse
import datetime
import hashlib
import json
import pathlib
import re
import shutil
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
DEMO = ROOT / "demo"
MANIFEST = DEMO / "manifest.json"
SRC_FILES = ("index.html", "demo.css", "demo.js")
# R-29: the shared monster-lab design (apps/studio/assets/lab/) and its OFL fonts, the same files the Studio serves
LAB = ROOT / "apps" / "studio" / "assets" / "lab"
FONT_FILES = ("Creepster-Regular.ttf", "OFL-Creepster.txt", "Fredoka-wdth-wght.ttf", "OFL-Fredoka.txt",
              "PatrickHand-Regular.ttf", "OFL-PatrickHand.txt")
MONSTER_PLACEHOLDER = "<!--@monster-->"
PLACEHOLDER = re.compile(r"\{(\w+)\}")
TURKEY = datetime.timezone(datetime.timedelta(hours=3))  # project dates are Turkey time (UTC+3, no DST)


class BuildError(Exception):
    pass


def git(*args):
    p = subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True, encoding="utf-8")
    if p.returncode:
        raise BuildError(f"git {' '.join(args[:3])} ... failed: {p.stderr.strip()}")
    return p.stdout


def load_manifest(path=MANIFEST):
    with open(path, encoding="utf-8") as h:
        return json.load(h)


def manifest_files(m):
    """Every repo file the manifest refers to (artifacts, posters, fact files, run_id/recorded sources)."""
    files = []
    for step in m["steps"]:
        for a in step["artifacts"]:
            files.append(a["path"])
            if a.get("poster"):
                files.append(a["poster"])
        for f in step["facts"]:
            files.append(f["file"])
        for v in step.get("bubble", {}).get("values", {}).values():
            files.append(v["file"])
        lines = step.get("gauge", {}).get("lines", [])
        for line in lines:
            files.append(line["file"])
        for item in step["artifacts"] + step["facts"] + lines:
            for key in ("run_id", "recorded"):
                if isinstance(item.get(key), dict):
                    files.append(item[key]["file"])
    return sorted(set(files))


def check_stages(m):
    """R-29: the four header bulbs group the recorded steps; every step belongs to exactly one stage, in manifest order."""
    stages = m.get("stages")
    if not isinstance(stages, list) or not stages:
        raise BuildError("manifest has no stages")
    ids = [s["id"] for s in stages]
    if len(set(ids)) != len(ids):
        raise BuildError(f"stage ids are not unique: {ids}")
    grouped = [sid for s in stages for sid in s["steps"]]
    order = [s["id"] for s in m["steps"]]
    if grouped != order:
        raise BuildError(f"stages must list every step exactly once in manifest order: {grouped} != {order}")
    return stages


def bubble(step, cache, where, info=None):
    """The monster's speech bubble: typed lead + text whose {name} placeholders are read from artifacts by JSON pointer."""
    b = step.get("bubble")
    if not isinstance(b, dict) or not b.get("lead") or not b.get("text"):
        raise BuildError(f"{where}: bubble needs lead and text")
    values = b.get("values", {})
    names = PLACEHOLDER.findall(b["text"])
    if sorted(set(names)) != sorted(values):
        raise BuildError(f"{where}: bubble placeholders {sorted(set(names))} do not match values {sorted(values)}")
    out = {}
    for name, v in values.items():
        w = f"{where} bubble {name} ({v['file']}#{v['pointer']})"
        out[name] = {"name": name, "value": fmt(resolve(read_doc(v["file"], cache), v["pointer"], w), v["format"], w),
                     "file": v["file"], "pointer": v["pointer"]}
        if info is not None:
            out[name]["github"] = info[v["file"]]["github"]
    text = PLACEHOLDER.sub(lambda mt: out[mt.group(1)]["value"], b["text"])
    return {"lead": b["lead"], "text": text, "values": [out[n] for n in values]}


def gauge(step, cache, info, where):
    """Crossing meter lines: k and N read from a recorded playtest job; the label must say learned or 'not RL'."""
    g = step.get("gauge")
    if g is None:
        return None
    lines = []
    for i, line in enumerate(g.get("lines", [])):
        w = f"{where} gauge line {i} ({line['file']})"
        doc = read_doc(line["file"], cache)
        k, n = resolve(doc, line["k"], w), resolve(doc, line["n"], w)
        ctrl = resolve(doc, line["controller"], w)
        if not all(isinstance(v, int) and not isinstance(v, bool) for v in (k, n)) or n <= 0 or not 0 <= k <= n:
            raise BuildError(f"{w}: k/N must be integers with 0 <= k <= N, N > 0 (got {k!r}/{n!r})")
        if not isinstance(ctrl, str):
            raise BuildError(f"{w}: controller must be text, got {ctrl!r}")
        if ctrl.startswith("ppo") and "learned" not in line["label"]:
            raise BuildError(f"{w}: a ppo controller line must say 'learned': {line['label']!r}")
        if not ctrl.startswith("ppo") and "not RL" not in line["label"]:
            raise BuildError(f"{w}: a reference controller line must say 'not RL': {line['label']!r}")
        idn = ident(line, cache, w)
        lines.append({"label": line["label"], "k": k, "n": n, "controller": ctrl, "file": line["file"],
                      "github": info[line["file"]]["github"], "run_id": idn["text"], "id_kind": idn["kind"],
                      "recorded": recorded(line["recorded"], line["file"], cache, w)})
    if not lines:
        raise BuildError(f"{where}: gauge without lines")
    return {"lines": lines}


def ident(item, cache, where):
    """What identifies a shown item: a run ID read from an artifact ({file, template}), or a typed 'source' description
    for files that hold no run ID. A typed string is never shown as a run ID."""
    if "source" in item:
        if "run_id" in item:
            raise BuildError(f"{where}: give either run_id or source, not both")
        if not isinstance(item["source"], str) or not item["source"].strip():
            raise BuildError(f"{where}: empty source")
        return {"kind": "source", "text": item["source"]}
    if not isinstance(item.get("run_id"), dict):
        raise BuildError(f"{where}: run_id must be {{file, template}} read from the artifact; use 'source' for a typed description")
    return {"kind": "run", "text": run_id(item["run_id"], cache, where)}


def check_tracked(files):
    """Fail unless every file is tracked by git and its working copy equals HEAD."""
    p = subprocess.run(["git", "ls-files", "--error-unmatch", "--", *files], cwd=ROOT, capture_output=True, text=True, encoding="utf-8")
    if p.returncode:
        raise BuildError(f"untracked file(s) in the manifest: {p.stderr.strip()}")
    changed = git("diff", "--name-only", "HEAD", "--", *files).split()
    if changed:
        raise BuildError(f"file(s) differ from HEAD (commit them first, the demo shows committed artifacts only): {changed}")


def read_doc(path, cache):
    if path not in cache:
        text = (ROOT / path).read_text(encoding="utf-8")
        if path.endswith(".jsonl"):
            cache[path] = [json.loads(line) for line in text.splitlines() if line.strip()]
        else:
            cache[path] = json.loads(text)
    return cache[path]


def resolve(doc, pointer, where):
    """RFC 6901 JSON pointer; for .jsonl files the first segment is the line index."""
    if pointer == "":
        return doc
    if not pointer.startswith("/"):
        raise BuildError(f"{where}: pointer must start with '/': {pointer!r}")
    cur = doc
    for raw in pointer[1:].split("/"):
        key = raw.replace("~1", "/").replace("~0", "~")
        if isinstance(cur, list):
            if not key.isdigit() or int(key) >= len(cur):
                raise BuildError(f"{where}: pointer {pointer} not found (bad index {key!r})")
            cur = cur[int(key)]
        elif isinstance(cur, dict):
            if key not in cur:
                raise BuildError(f"{where}: pointer {pointer} not found (missing key {key!r})")
            cur = cur[key]
        else:
            raise BuildError(f"{where}: pointer {pointer} not found (reached a scalar)")
    return cur


def run_id(spec, cache, where):
    """{file, template}: each {/pointer} or {/pointer:N} is read from the file; {dir} is the name of the file's folder
    (a playtest job folder is named by its job ID)."""
    if not isinstance(spec, dict) or "file" not in spec or "template" not in spec:
        raise BuildError(f"{where}: run_id must be {{file, template}}")
    doc = read_doc(spec["file"], cache)

    def sub(mt):
        val = pathlib.PurePosixPath(spec["file"]).parent.name if mt.group(1) == "dir" else resolve(doc, mt.group(1), f"{where} run_id")
        val = str(val)
        return val[: int(mt.group(2))] if mt.group(2) else val
    out = re.sub(r"\{(/[^}:]*|dir)(?::(\d+))?\}", sub, spec["template"])
    if not out.strip():
        raise BuildError(f"{where}: empty run_id")
    return out


def to_date(val, where):
    if isinstance(val, (int, float)) and not isinstance(val, bool):
        return datetime.datetime.fromtimestamp(val, TURKEY).date().isoformat()
    if isinstance(val, str):
        s = val.strip()
        if s.endswith("Z") or re.search(r"[+-]\d\d:\d\d$", s):
            return datetime.datetime.fromisoformat(s.replace("Z", "+00:00")).astimezone(TURKEY).date().isoformat()
        if re.match(r"^\d{4}-\d{2}-\d{2}", s):
            return s[:10]
    raise BuildError(f"{where}: cannot read a date from {val!r}")


def committed(path, cache):
    """Date (author time zone) of the commit that added the file: an upper bound for when it was recorded."""
    key = ("added", path)
    if key not in cache:
        out = git("log", "--diff-filter=A", "--format=%as %h", "-1", "--", path).split()
        if not out:
            raise BuildError(f"{path}: no commit adds this file (shallow clone? use fetch-depth 0)")
        cache[key] = {"date": out[0], "commit": out[1]}
    return cache[key]


def recorded(spec, path, cache, where):
    """'commit' = date of the commit that added the file; or {file, pointer} to a timestamp inside an artifact."""
    added = committed(path, cache)
    if spec == "commit":
        return {"kind": "commit", "date": added["date"], "commit": added["commit"],
                "basis": f"date of commit {added['commit']} that added the file (upper bound)"}
    if isinstance(spec, dict) and "file" in spec and "pointer" in spec:
        d = to_date(resolve(read_doc(spec["file"], cache), spec["pointer"], where), where)
        if d > added["date"]:
            raise BuildError(f"{where}: recorded {d} is after the commit that added {path} ({added['date']})")
        return {"kind": "artifact", "date": d, "basis": f"{spec['file']}#{spec['pointer']}"}
    raise BuildError(f"{where}: recorded must be 'commit' or {{file, pointer}}")


def fmt(val, kind, where):
    num = lambda v: isinstance(v, (int, float)) and not isinstance(v, bool)
    if kind == "text":
        if not isinstance(val, str):
            raise BuildError(f"{where}: expected text, got {val!r}")
        return val
    if kind == "bool":
        if not isinstance(val, bool):
            raise BuildError(f"{where}: expected true/false, got {val!r}")
        return "yes" if val else "no"
    if kind == "count":
        if not isinstance(val, list):
            raise BuildError(f"{where}: expected a list to count, got {type(val).__name__}")
        return str(len(val))
    if kind == "join":
        if not isinstance(val, list):
            raise BuildError(f"{where}: expected a list to join")
        return " → ".join(str(v) for v in val)
    if kind in ("number", "m", "s"):
        if not num(val):
            raise BuildError(f"{where}: expected a number, got {val!r}")
        return f"{val:g}" + {"number": "", "m": " m", "s": " s"}[kind]
    if kind == "size_m":
        if not isinstance(val, list) or len(val) < 2 or not all(num(v) for v in val[:2]):
            raise BuildError(f"{where}: expected [x, y] meters")
        return f"{val[0]:g} m × {val[1]:g} m"
    raise BuildError(f"{where}: unknown format {kind!r}")


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def build(out, manifest_path=MANIFEST):
    m = load_manifest(manifest_path)
    stages = check_stages(m)
    index_html = (DEMO / "src" / "index.html").read_text(encoding="utf-8")
    if MONSTER_PLACEHOLDER not in index_html:
        raise BuildError(f"demo/src/index.html has no {MONSTER_PLACEHOLDER} placeholder")
    files = manifest_files(m)
    check_tracked(files)
    out = pathlib.Path(out).resolve()
    if out == ROOT or ROOT.is_relative_to(out):
        raise BuildError(f"refusing to build into {out}")
    if out.exists():
        shutil.rmtree(out)
    (out / "a").mkdir(parents=True)
    commit = git("rev-parse", "HEAD").strip()
    blob = m["repo_url"].rstrip("/") + f"/blob/{commit}/"  # pinned: the files equal HEAD (check_tracked), so links show what the demo shows
    cache, info = {}, {}
    for path in files:
        dst = out / "a" / path
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(ROOT / path, dst)
        info[path] = {"url": "a/" + path, "github": blob + path, "sha256": sha256(ROOT / path), "bytes": (ROOT / path).stat().st_size,
                      "added": committed(path, cache)}
    steps, dates = [], {"artifact": set(), "commit": set()}
    for step in m["steps"]:
        s = {k: step[k] for k in ("id", "title", "text", "notes", "parts")}
        s["artifacts"], s["facts"] = [], []
        for i, a in enumerate(step["artifacts"]):
            where = f"step {step['id']} artifact {i} ({a['path']})"
            rec = recorded(a["recorded"], a["path"], cache, where)
            idn = ident(a, cache, where)
            item = dict(info[a["path"]], path=a["path"], kind=a["kind"], label=a["label"], run_id=idn["text"], id_kind=idn["kind"], recorded=rec)
            if a.get("poster"):
                item["poster"] = info[a["poster"]]["url"]
            s["artifacts"].append(item)
            dates[rec["kind"]].add(rec["date"])
        for i, f in enumerate(step["facts"]):
            where = f"step {step['id']} fact {i} ({f['file']}#{f['pointer']})"
            raw = resolve(read_doc(f["file"], cache), f["pointer"], where)
            rec = recorded(f["recorded"], f["file"], cache, where)
            idn = ident(f, cache, where)
            s["facts"].append({"label": f["label"], "value": fmt(raw, f["format"], where), "raw": raw, "file": f["file"], "pointer": f["pointer"],
                               "github": info[f["file"]]["github"], "url": info[f["file"]]["url"], "run_id": idn["text"], "id_kind": idn["kind"],
                               "recorded": rec})
            dates[rec["kind"]].add(rec["date"])
        s["bubble"] = bubble(step, cache, f"step {step['id']}", info)
        g = gauge(step, cache, info, f"step {step['id']}")
        if g:
            s["gauge"] = g
            for line in g["lines"]:
                dates[line["recorded"]["kind"]].add(line["recorded"]["date"])
        steps.append(s)
    join = lambda ds: ds[0] if len(ds) == 1 else ", ".join(ds[:-1]) + " and " + ds[-1]
    run_dates, commit_dates = sorted(dates["artifact"]), sorted(dates["commit"])
    data = {
        "title": m["title"], "subtitle": m["subtitle"], "requirement": m["requirement"],
        "banner": m["banner_template"].format(run_dates=join(run_dates), commit_dates=join(commit_dates)),
        "dates": sorted(set(run_dates) | set(commit_dates)), "run_dates": run_dates, "commit_dates": commit_dates,
        "repo_url": m["repo_url"], "run_it_url": m["run_it_url"], "parts": m["parts"], "controller_note": m["controller_note"],
        "generated_from_commit": commit,
        "files": {p: {k: v for k, v in info[p].items() if k != "url"} for p in files},
        "stages": [{"id": st["id"], "title": st["title"], "steps": list(st["steps"])} for st in stages],
        "steps": steps,
    }
    (out / "data.json").write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
    for name in SRC_FILES:
        if name != "index.html":
            shutil.copyfile(DEMO / "src" / name, out / name)
    # the monster is inline SVG so lab.css can light single parts; it is a static file of this repo, not data
    # (inline SVG in HTML needs no xmlns; dropping it keeps the page free of absolute URLs)
    monster = (LAB / "monster.svg").read_text(encoding="utf-8").replace(' xmlns="http://www.w3.org/2000/svg"', "", 1)
    (out / "index.html").write_text(index_html.replace(MONSTER_PLACEHOLDER, monster), encoding="utf-8")
    (out / "lab").mkdir()
    for p in sorted(LAB.iterdir()):
        if p.is_file():
            shutil.copyfile(p, out / "lab" / p.name)
    (out / "fonts").mkdir()
    for name in FONT_FILES:
        shutil.copyfile(ROOT / "apps" / "studio" / "assets" / "fonts" / name, out / "fonts" / name)
    (out / ".nojekyll").write_text("", encoding="utf-8")
    return data


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--out", required=True, help="output folder (deleted and rebuilt)")
    a = ap.parse_args()
    try:
        data = build(a.out)
    except BuildError as e:
        print(f"BUILD FAILED: {e}", file=sys.stderr)
        return 1
    n_art = sum(len(s["artifacts"]) for s in data["steps"])
    n_fact = sum(len(s["facts"]) for s in data["steps"])
    print(f"built {a.out}: {len(data['steps'])} steps, {n_art} artifacts, {n_fact} facts, {len(data['files'])} files, "
          f"commit {data['generated_from_commit'][:7]}; banner: {data['banner']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
