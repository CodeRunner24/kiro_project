import requests

r = requests.get("https://api.github.com/repos/eturner58/game-assets/git/trees/HEAD?recursive=1", timeout=60).json()
paths = [t["path"] for t in r.get("tree", []) if t["type"] == "blob"]
print("files", len(paths), "truncated", r.get("truncated"))
nat = [p for p in paths if "nature" in p.lower() and p.lower().endswith((".glb", ".txt", ".md"))]
print(len(nat))
for p in nat[:400]:
    if any(k in p.lower() for k in ("license", "tree", "rock", "fence", "tower", "cliff", "bridge", "lake", "hill", "stone")):
        print(p)
