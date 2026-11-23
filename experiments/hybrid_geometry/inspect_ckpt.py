"""Why does SAM 3.1 report missing backbone.vision_backbone.convs.3.* when loaded as an image model?"""
import json, re, torch
from pathlib import Path
ck = torch.load(json.loads(Path(r"D:\sketchworld_models\sam31_checkpoint.json").read_text())["path"], map_location="cpu", weights_only=True, mmap=True)
ck = ck.get("model", ck)
keys = list(ck.keys())
print("total keys", len(keys))
pref = sorted({k.split(".")[0] for k in keys}); print("top-level", pref)
for pat in [r"vision_backbone\.convs\.\d", r"vision_backbone\.sam2_convs\.\d", r"interactive_convs", r"propagation_convs"]:
    hits = sorted({re.search(r"^(.*?" + pat + ")", k).group(1) for k in keys if re.search(pat, k)})
    print(pat, hits[:12])
