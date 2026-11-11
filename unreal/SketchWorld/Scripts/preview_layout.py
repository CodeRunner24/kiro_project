"""Dimensioned fixture preview, not an Unreal screenshot."""
import json
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle

root = Path(__file__).resolve().parents[1]
out = root / 'Validation'
out.mkdir(exist_ok=True)
fig, axes = plt.subplots(1, 2, figsize=(14, 6), sharex=True, sharey=True)
for ax, filename in zip(axes, ['baseline.json', 'bridge_revision.json']):
    scene = json.loads((root / 'Content/Scenes' / filename).read_text())
    width, height = scene['world_size_m']
    colors = {'terrain':'#91b56b', 'river':'#61b5df', 'house':'#ba7862', 'bridge':'#d6ae69'}
    for entity in scene['entities']:
        x,y,z=entity['center_m'];w,h,d=entity['size_m']
        ax.add_patch(Rectangle((x-w/2,y-h/2),w,h,facecolor=colors[entity['type']],edgecolor='#34474b',linewidth=1.5))
        if entity['type']!='terrain':
            label=f"{entity['id']}\n{w:g} x {h:g} m"
            if entity['type']=='river':ax.text(x,8,label,ha='center',va='center',fontsize=9)
            else:ax.text(x,y,label,ha='center',va='center',fontsize=9)
    ax.plot(22,37.5,'o',color='#b52d55');ax.annotate('spawn', (22,37.5),xytext=(15,32),fontsize=9)
    ax.set(xlim=(-2,width+2),ylim=(height+2,-2),xlabel='World X (meters)',ylabel='World Y (meters)',
           title=f"Revision {scene['scene_revision']} | {width:g} x {height:g} m | {width*height:g} m²")
    ax.set_aspect('equal');ax.grid(alpha=.15)
fig.suptitle('JSON layout preview: only bridge length changes (18 m -> 24 m)')
fig.tight_layout();fig.savefig(out/'world_dimensions.png',dpi=170)
print(out/'world_dimensions.png')
