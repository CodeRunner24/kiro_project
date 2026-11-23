"""Tower and house models from CC0 Kenney kits (Castle Kit, Fantasy Town Kit) via the same mirror."""
import hashlib
import json
from pathlib import Path
from urllib.parse import quote

import requests

DST = Path(r"D:\sketchworld_models\assets\kenney_nature")
r = requests.get("https://api.github.com/repos/eturner58/game-assets/git/trees/HEAD?recursive=1", timeout=60).json()
glb = [t["path"] for t in r["tree"] if t["path"].endswith(".glb") and t["path"].startswith("kenney/3D assets/")]
kits = sorted({p.split("/")[2] for p in glb})
print("kits:", [k for k in kits if any(w in k.lower() for w in ("castle", "town", "house", "city", "medieval"))])
cands = {"tower": [p for p in glb if "tower" in Path(p).stem.lower() and ("Castle" in p)],
         "house": [p for p in glb if Path(p).stem.lower() in ("cottage", "house", "building", "house_type01", "small_buildinga") or ("Town" in p and "house" in Path(p).stem.lower())]}
man = json.loads((DST / "manifest.json").read_text())
for key, paths in cands.items():
    print(key, [Path(p).stem for p in paths][:15])
    if paths:
        p = sorted(paths, key=len)[0]; data = requests.get("https://raw.githubusercontent.com/eturner58/game-assets/HEAD/" + quote(p), timeout=60).content
        (DST / f"{Path(p).stem}.glb").write_bytes(data)
        man["picked"][key] = dict(model=Path(p).stem, kit=p.split("/")[2], file=str(DST / f"{Path(p).stem}.glb"), bytes=len(data), sha256=hashlib.sha256(data).hexdigest())
(DST / "manifest.json").write_text(json.dumps(man, indent=2), encoding="utf-8")
Path(__file__).with_name("kenney_manifest.json").write_text(json.dumps(man, indent=2), encoding="utf-8")
print({k: v["model"] for k, v in man["picked"].items()})
