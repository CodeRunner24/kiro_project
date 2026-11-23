"""Download a small set of CC0 Kenney Nature Kit models (GLB) + license from a public mirror; record hashes.

Source: Kenney Nature Kit (kenney.nl, CC0 1.0) via github.com/eturner58/game-assets mirror.
Files go to D:\\sketchworld_models\\assets\\kenney_nature (large binaries stay out of git).
"""
import hashlib
import json
from pathlib import Path
from urllib.parse import quote

import requests

DST = Path(r"D:\sketchworld_models\assets\kenney_nature")
BASE = "https://raw.githubusercontent.com/eturner58/game-assets/HEAD/kenney/3D%20assets/Nature%20Kit/"
r = requests.get("https://api.github.com/repos/eturner58/game-assets/git/trees/HEAD?recursive=1", timeout=60).json()
glbs = {Path(t["path"]).stem: t["path"] for t in r["tree"] if t["path"].startswith("kenney/3D assets/Nature Kit/Models/GLTF format/") and t["path"].endswith(".glb")}
WANT = {  # catalog key -> candidate model names (first existing wins)
    "tree": ["tree_oak", "tree_default", "tree_detailed", "tree_fat"], "tree_alt": ["tree_pineDefaultA", "tree_pineRoundA", "tree_cone"],
    "rock": ["rock_largeA", "rock_tallA", "stone_largeA"], "rock_small": ["rock_smallA", "stone_smallA"],
    "fence": ["fence_simple", "fence_planks", "fence_simpleLow"], "bridge": ["bridge_wood", "bridge_woodRound"],
    "tower": ["tent_detailedOpen", "statue_column", "statue_obelisk"], "bush": ["plant_bush", "plant_bushLarge"],
    "flower": ["flower_redA", "flower_yellowA"], "log": ["log_large", "log"],
}
DST.mkdir(parents=True, exist_ok=True)
picked, missing = {}, []
for key, names in WANT.items():
    name = next((n for n in names if n in glbs), None)
    if not name:
        missing.append(key); continue
    data = requests.get("https://raw.githubusercontent.com/eturner58/game-assets/HEAD/" + quote(glbs[name]), timeout=60).content
    (DST / f"{name}.glb").write_bytes(data)
    picked[key] = dict(model=name, file=str(DST / f"{name}.glb"), bytes=len(data), sha256=hashlib.sha256(data).hexdigest())
lic = requests.get(BASE + "License.txt", timeout=60).text
(DST / "License.txt").write_text(lic, encoding="utf-8")
manifest = dict(source="Kenney Nature Kit (kenney.nl) via github.com/eturner58/game-assets", license_text_head=lic[:300], picked=picked, missing=missing,
                available_examples=sorted(n for n in glbs if any(k in n for k in ("tree_", "rock_", "fence_", "statue", "tent")))[:60])
(DST / "manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
Path(__file__).with_name("kenney_manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
print(json.dumps(dict(picked={k: v["model"] for k, v in picked.items()}, missing=missing, license=lic[:160]), indent=1))
