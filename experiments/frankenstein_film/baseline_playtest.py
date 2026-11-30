"""Playtest the original film revision on the exact seeds used by Studio's re-test."""
import json
from pathlib import Path
import sys
from time import sleep

from tqdm import tqdm

HERE = Path(__file__).resolve().parents[2] / 'runtime/award-evidence/frankenstein-film'  # recorded takes and edits
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT/'apps/world_mcp'))
from playtest import Playtests

name = 'studio_769a8db3de'
source = ROOT/'apps/world_mcp/worlds'/name/'rev_0001.json'
scene = json.loads(source.read_text(encoding='utf-8'))
jobs = Playtests(HERE/'baseline-runs')
job = jobs.start(name, 1, scene, scene['route_m'], 'both_jump', runs=10, seed=0)
print('Baseline job', job, flush=True)
with tqdm(total=20, desc='Original market', unit='trial', file=sys.stdout) as progress:
    while True:
        data = jobs.status(job)
        if data['phase'] in ('failed','cancelled'):
            raise RuntimeError(data)
        progress.update(max(0, (20 if data['phase']=='completed' else data.get('trial',0))-progress.n))
        if data['phase']=='completed':
            break
        sleep(.75)
result = data['result']
(HERE/'baseline.json').write_text(json.dumps(result, indent=2), encoding='utf-8')
print(job, [s['successes'] for s in result['summary']], flush=True)
