import json
from pathlib import Path
s = json.loads((Path(__file__).parent / "artifacts/scene.json").read_text())
for e in s["entities"]:
    if e["type"] == "fence":
        print(e["id"], e["path_m"])
