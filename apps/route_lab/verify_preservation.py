"""Verify that adding the UI did not change previous experiment/core files."""
import hashlib
import json
from pathlib import Path

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
manifest=json.loads((HERE/'validation/before_manifest.json').read_text(encoding='utf-8'))
changed=[name for name,digest in manifest.items() if not (ROOT/name).is_file() or hashlib.sha256((ROOT/name).read_bytes()).hexdigest()!=digest]
result=dict(status='passed' if not changed else 'failed',files_checked=len(manifest),changed_existing_files=changed)
(HERE/'validation/preservation.json').write_text(json.dumps(result,indent=2),encoding='utf-8')
print(json.dumps(result,indent=2))
if changed: raise SystemExit(1)
