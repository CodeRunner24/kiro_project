"""Kit models that reference Textures/colormap.png: put each kit's GLB next to its own colormap."""
import json
import shutil
from pathlib import Path
from urllib.parse import quote

import requests

DST = Path(r"D:\sketchworld_models\assets\kenney_nature")
man = json.loads((DST / "manifest.json").read_text())
raw = "https://raw.githubusercontent.com/eturner58/game-assets/HEAD/"
tree = requests.get("https://api.github.com/repos/eturner58/game-assets/git/trees/HEAD?recursive=1", timeout=60).json()["tree"]
for key in ("tower", "tower_roof", "house"):
    info = man["picked"][key]; kit = info["kit"]
    cm = next(t["path"] for t in tree if t["path"].startswith(f"kenney/3D assets/{kit}/") and t["path"].endswith("Textures/colormap.png"))
    folder = DST / kit.replace(" ", "_"); (folder / "Textures").mkdir(parents=True, exist_ok=True)
    (folder / "Textures/colormap.png").write_bytes(requests.get(raw + quote(cm), timeout=60).content)
    src = Path(info["file"]); dst = folder / src.name
    if src.exists() and src != dst:
        shutil.move(str(src), dst)
    info["file"] = str(dst); info["colormap"] = cm
(DST / "manifest.json").write_text(json.dumps(man, indent=2), encoding="utf-8")
Path(__file__).with_name("kenney_manifest.json").write_text(json.dumps(man, indent=2), encoding="utf-8")
print({k: man["picked"][k]["file"] for k in ("tower", "tower_roof", "house")})
