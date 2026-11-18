import json
from pathlib import Path
p = Path(__file__).resolve().parent / "artifacts" / "gemma.raw.json"
r = json.loads(p.read_text(encoding="utf-8"))
print({k: r[k] for k in r if k != "message"})
print(repr(r["message"])[:1500])
