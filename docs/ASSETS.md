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

### R-19b variants and props (from the mirror, `Scripts/import_variants.py`; record `experiments/variants/artifacts/import_variants.json`)

| Catalog key | Model | Kit (mirror folder) | Used for | SHA-256 (first 12) |
|---|---|---|---|---|
| `tree_fall` | tree_oak_fall | Nature Kit (`nature`) | forest variant autumn | 43a258d17b54 |
| `tree_fall_alt` | tree_default_fall | Nature Kit | forest variant autumn | f8e90ed7f777 |
| `flower_yellow` | flower_yellowA | Nature Kit | meadow_flowers scatter, NoCollision | 8a3b08cd2ca4 |
| `flower_purple` | flower_purpleA | Nature Kit | meadow_flowers scatter, NoCollision | f6fc34c96a03 |
| `wheat` | crops_wheatStageB | Nature Kit | field region scatter, NoCollision | 589db4d6fe0b |
| `campfire` | campfire_stones | Nature Kit | campfire prop, NoCollision | 54869db23243 |
| `tent` | tent_detailedClosed | Nature Kit | tent prop (collision is a box) | fe8a2f9033cc |
| `tower_hex` | tower-hexagon-base | Castle Kit (`castle`) | tower variant hexagon | 1185110eb885 |
| `windmill` | windmill (rotor only) | Fantasy Town Kit (`fantasy-town`) | windmill prop on a primitive building (collision is a box) | 72562df164f5 |
| `watermill` | watermill (wheel only) | Fantasy Town Kit | watermill prop on a primitive building (collision is a box) | 177e76c12f43 |
| `lamp` | lantern | Fantasy Town Kit | lamp prop, NoCollision | f270637e3083 |
| `stall` | stall-red | Fantasy Town Kit | stall prop (collision is a box) | aa20a630f417 |

### R-32 haunted variant (Graveyard Kit from the mirror, `Scripts/import_variants.py` with `mvp.ps1 -Action ImportVariants -ImportSet graveyard`; record `experiments/kiroween_theme/artifacts/import_graveyard.json`)

All CC0 1.0 (Kenney Graveyard Kit, mirror folder `graveyard`). The kit colormap is bound to `BaseColorTexture` on import.

| Catalog key | Model | Used for | Bytes | SHA-256 |
|---|---|---|---|---|
| `tree_haunted` | pine-crooked | forest variant haunted (collision stays the trunk cylinder) | 35,944 | 3080ca745df311d59cbe445a31da6cadfd7aa5f14e4846015f310746a6c23fe1 |
| `tree_haunted_alt` | pine-fall-crooked | forest variant haunted | 35,960 | 299d2ceb57f8ca20048b955e4e2aa509ea16b1403dd2f178db9396dec5221760 |
| `pumpkin` | pumpkin | haunted terrain/meadow scatter, NoCollision | 35,344 | 547006d57b262c30dd471cf70a813965a48c12959b38fe75a9914dbd07124fd6 |
| `pumpkin_carved` | pumpkin-carved | haunted terrain/meadow scatter, NoCollision | 46,164 | 391f55e283d8b1e8e02425a865238c285636909ef6e8bb32794136d13f881e18 |
| `gravestone` | gravestone-round | haunted terrain/meadow scatter, NoCollision | 16,832 | 20574c84e41990d7143cdb1201d8318e875a326fe605512a7c82bac3086c8db0 |
| `gravestone_cross` | gravestone-cross | haunted terrain/meadow scatter, NoCollision | 20,584 | ef49164a4ca545cb2bb491f592d63b1611f6f8f640db77db62f9651ec33fb849 |
| `lantern_candle` | lantern-candle | haunted terrain/meadow scatter, NoCollision | 22,124 | c78da0717e38ea019617a39a2ad263c54ecc3b0efbdcd3da124db6550657e90e |

The haunted ground material `M_Haunted` (flat dark desaturated green, own work) is created by the same import run.

### Market, camp and exploration

New meshes are imported with `mvp.ps1 -Action ImportVariants -ImportSet world_dressing`. The importer records each GLB hash and
Unreal mesh path. The CC0 kits are [Fantasy Town](https://kenney.nl/assets/fantasy-town-kit) and [Nature](https://kenney.nl/assets/nature-kit).
Collision uses the scene geometry. The additional meshes and lights are visuals.

| Catalog key | Model | Kit directory | SHA-256 (first 12) |
|---|---|---|---|
| `stall_green` | stall-green | fantasy-town | 2da2f7b31cde |
| `stall_plain` | stall | fantasy-town | f0a636fccb7d |
| `market_bench` | stall-bench | fantasy-town | 5a4b37948824 |
| `market_cart` | cart | fantasy-town | 63503cd0a739 |
| `well_stone` | fountain-round | fantasy-town | 8d19741e2cca |
| `tent_open` | tent_detailedOpen | nature | d54d9665d07e |
| `tent_small` | tent_smallClosed | nature | 326bb7909d67 |
| `river_grass` | grass_leafsLarge | nature | a68b9b3d9639 |
| `pine_wide` | tree_pineDefaultB | nature | a752ea5775c6 |
| `oak_dark` | tree_oak_dark | nature | f2c455bb433f |
| `rock_round` | rock_largeB | nature | caa8b025833d |
| `rock_slab` | rock_largeD | nature | e4fefd8d8d7d |
| `camp_log` | log_large | Nature Kit 2.1, already imported | e7a92369062d |

Unreferenced imports include `bridge_wood` (Nature Kit) and `building-type-a` (City Kit - Suburban).

## Fonts (Studio and recorded demo, R-29)

| File | Font | License | Source | Used for | SHA-256 (first 12) |
|---|---|---|---|---|---|
| `apps/studio/assets/fonts/Creepster-Regular.ttf` (62,724 bytes) | Creepster, Copyright (c) 2011, Font Diner, Inc | SIL Open Font License 1.1, text in `apps/studio/assets/fonts/OFL-Creepster.txt` | `github.com/google/fonts`, `ofl/creepster` (downloaded by `docs/design/ui_concepts_r29/fetch_fonts.py`, commit `dcb2539`, 20 Nov 2026) | app title and "It's alive!" only | 402aeb734586 |
| `apps/studio/assets/fonts/Fredoka-wdth-wght.ttf` (159,184 bytes) | Fredoka (variable width and weight), Copyright 2016 The Fredoka Project Authors | SIL Open Font License 1.1, text in `apps/studio/assets/fonts/OFL-Fredoka.txt` | `github.com/google/fonts`, `ofl/fredoka` (same script and commit) | all UI text and numbers | 2ba02e68b152 |
| `apps/studio/assets/fonts/PatrickHand-Regular.ttf` (214,772 bytes) | Patrick Hand, Copyright (c) 2010-2012 Patrick Wagesreiter | SIL Open Font License 1.1, text in `apps/studio/assets/fonts/OFL-PatrickHand.txt` | `github.com/google/fonts`, `ofl/patrickhand` (same script and commit) | the monster's speech bubble only | 0f173b3e6cb6 |

The recorded demo copies these three fonts and their licence texts at build time (`demo/build_demo.py`). Grenze Gotisch, the R-28 title font, was removed in R-29 (`7653c39`).

## Own drawings (R-29)

`apps/studio/assets/lab/monster.svg`, `head.svg`, `bolt.svg` and `gauge_dial.svg` are drawn in SVG in this repository (ported from `docs/design/ui_concepts_r29/make_mockups.py`); they contain no third-party art. The recorded demo copies them at build time.

The Castle Kit models use the kit's `Textures/colormap.png` (imported next to each model). `Scripts/setup_visuals.py` binds it to the
material instance's `BaseColorTexture`, because the glTF import had left it on a white placeholder.
