"""Create a fresh, dry route-blocking rock case for a real Kiro recording."""
import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'apps/world_mcp'))
from world_store import WorldStore

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--world', default='award_kiro_recording')
args = parser.parse_args()
world = WorldStore()
created = world.create(args.world, 'baseline')
ops = [dict(op='delete', id=e['id']) for e in created['entities'] if e['type'] != 'terrain']
ops.extend([
    dict(op='add', entity=dict(id='rock_award', type='rock', center_m=[35,25,0], size_m=[5,7,3],
                               material_type='stone', drawing_color='gray', description='Blocks the gameplay route')),
    dict(op='world', set={'route_m': [[10,25],[62,25]]}),
])
result = world.patch(args.world, 1, ops, 'apply')
if not result['applied']:
    raise RuntimeError(result)
print(f'{args.world}: r{result["new_revision"]}, route [[10,25],[62,25]], rock_award at [35,25,0]')
