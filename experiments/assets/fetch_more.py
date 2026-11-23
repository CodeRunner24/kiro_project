"""Pick a full tower (base+roof) and a suburban house from CC0 Kenney kits."""
import hashlib
import json
from pathlib import Path
from urllib.parse import quote

import requests

DST = Path(r"D:\sketchworld_models\assets\kenney_nature")
r = requests.get("https://api.github.com/repos/eturner58/game-assets/git/trees/HEAD?recursive=1", timeout=60).json()
glb = {Path(t["path"]).stem: t["path"] for t in r["tree"] if t["path"].endswith(".glb") and t["path"].startswith("kenney/3D assets/")}
sub = sorted(s for s, p in glb.items() if "Suburban" in p)
print("suburban:", sub[:30])
man = json.loads((DST / "manifest.json").read_text())
want = {"tower": "tower-square-base", "tower_roof": "tower-hexagon-roof",
        "house": next((s for s in sub if s.startswith("building-type-a")), sub[0] if sub else None)}
for key, stem in want.items():
    if not stem or stem not in glb:
        print("missing", key, stem); continue
    data = requests.get("https://raw.githubusercontent.com/eturner58/game-assets/HEAD/" + quote(glb[stem]), timeout=60).content
    (DST / f"{stem}.glb").write_bytes(data)
    man["picked"][key] = dict(model=stem, kit=glb[stem].split("/")[2], file=str(DST / f"{stem}.glb"), bytes=len(data), sha256=hashlib.sha256(data).hexdigest())
(DST / "manifest.json").write_text(json.dumps(man, indent=2), encoding="utf-8")
Path(__file__).with_name("kenney_manifest.json").write_text(json.dumps(man, indent=2), encoding="utf-8")
print({k: v["model"] for k, v in man["picked"].items()})
