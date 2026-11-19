# Third-party assets

Every 3D model in the Unreal project is by Kenney (https://kenney.nl), released under **Creative Commons Zero (CC0 1.0)**:
free for personal, educational and commercial use, no attribution required (credit given here anyway).

Evidence: `experiments/assets/kenney_manifest.json` (file, bytes and SHA-256 of every picked GLB, plus the head of the kit
`License.txt`). Kit license texts on disk: `D:\sketchworld_models\assets\kenney_nature\License.txt` (Nature Kit 2.1) and the
mirror's `LICENSE.txt` (Castle Kit 2.0 header, CC0).

## Sources

| Source | Where it came from | Fetch script |
|---|---|---|
| Nature Kit 2.1, Castle Kit, City Kit - Suburban (picked GLBs) | github.com/eturner58/game-assets (Kenney all-in-1 copy), staged at `D:\sketchworld_models\assets\kenney_nature\` | `experiments/assets/fetch_kenney.py`, `fetch_castle.py`, `fetch_more.py`, `fix_colormaps.py` |
| Full Kenney 3D library mirror (staged, used only where listed below) | `shorepine/kenney` @ `3694c6879e487c108f55677be7dd2ca75b07cc3b`, staged at `D:\sketchworld_models\assets\kenney_mirror\3d\` (see `docs/research/ui_assets_ideas.md`) | staged by the orchestrator's research step |

Models are imported into `/Game/SketchWorld/Kenney/<model>` by `unreal/SketchWorld/Scripts/import_assets.py`
(`mvp.ps1 -Action ImportAssets`). Scene JSON can never name a model: the C++ `AssetCatalog()` in `SketchEntity.cpp` maps fixed keys
to these paths.

## Models used

| Catalog key | Model | Kit | Used for | SHA-256 (first 12) |
|---|---|---|---|---|
| `tree` | tree_oak | Nature Kit | forest trees (visual; collision is a trunk cylinder) | d7fd87736749 |
| `tree_alt` | tree_pineDefaultA | Nature Kit | forest trees | 60d8f352fa36 |
| `rock` | rock_largeA | Nature Kit | rock entities (visual; collision is a box) | 6dd15390fd96 |
| `rock_small` | rock_smallA | Nature Kit | scattered dressing, NoCollision (R-16) | df9fff9d711e |
| `fence` | fence_simple | Nature Kit | fence segments (visual; collision is a box) | ecaf6c29532a |
| `bush` | plant_bush | Nature Kit | scattered dressing, NoCollision (R-16) | ae7b1beb39e2 |
| `flower` | flower_redA | Nature Kit | scattered dressing, NoCollision (R-16) | 171930b7789d |
| `tower` | tower-square-base | Castle Kit | tower body (visual; collision is a box) | 996887e98957 |
| `tower_roof` | tower-hexagon-roof | Castle Kit | tower roof | 6bd3fb7fd806 |

| (tester visual) | character-male-a (skeletal: body-mesh + head-mesh, 32 animations; idle/walk/sprint/jump/fall/die used) | Mini Characters | visible RL tester in recordings and play mode, NoCollision (R-16); imported from the mirror by `Scripts/import_character.py` into `/Game/SketchWorld/Kenney/mini_character` | file `D:\sketchworld_models\assets\kenney_mirror\3d\mini-characters\character-male-a.glb`, 246,916 bytes, SHA-256 77572792bfe2 |

Imported but not referenced by the catalog: `bridge_wood`, `log_large` (Nature Kit), `building-type-a` (City Kit - Suburban).

The Castle Kit models use the kit's `Textures/colormap.png` (imported next to each model). `Scripts/setup_visuals.py` binds it to the
material instance's `BaseColorTexture`, because the glTF import had left it on a white placeholder.
