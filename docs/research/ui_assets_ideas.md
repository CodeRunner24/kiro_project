# UI, world look and asset review (19 Nov 2026)

Inputs reviewed: Studio screenshots `apps/studio/validation/6_hybrid_interpreted.png`, `7_render_and_playtest.png`; Unreal render `experiments/drawing_3/artifacts/unreal/baseline_unreal.png`; web search for prior work and CC0 assets.

## Studio UI: what a judge sees today

1. The page is a long vertical form: five stacked cards, about 3,500 px tall at 1600 px width. The 3D world is a 500 px thumbnail inside card 3, and the playtest result is a matplotlib plot in card 4. It reads as a lab notebook, not a product.
2. The interpretation table has 15 rows × 7 columns; the "kaynak" (provenance) column is cut off mid-word ("median pe", "dashes jo").
3. The drawing overlay, the table and the 3D view are not linked: clicking an object in one does not highlight it in the others.
4. The "Built with Reflex" badge floats over the content on the right edge.

Suggested layout (one screen, no long scroll):

- **Top:** stepper `Draw → Interpret → World → Playtest → Revise` with the current step lit.
- **Left:** the drawing with object overlays and the red route; click an object to select it.
- **Center, large:** the world. Unreal capture or the chase-camera video; toggle "drawing overlay on terrain".
- **Right:** object inspector for the selected object (type, size in m, material, provenance in a tooltip) plus the lab notebook.
- **Bottom:** revision timeline r1 → r2 → r3 as thumbnails with a playtest badge each (crossed / fell at x = …).
- Failed playtest: a marker on the map where the character fell, the chase video cued to that moment, and one button: **"Fix with Kiro"** (Level Doctor through MCP), then re-test.

## World look: what makes it read as a blockout

- The map is a slab floating in a flat blue void: no sky, horizon or ground beyond the play area.
- The river is a flat blue strip with vertical walls; no banks.
- The tower renders as an untextured white shape in `drawing_3/.../baseline_unreal.png`; the colormap texture is probably not applied (check the import).
- The RL character is an orange capsule with a ball head (`revb_r2_wide_river_sheet.jpg`).
- The river is a hole: in the wide-river fall video, the character drops through the water surface and the last three frames show it falling in an empty blue void, with no riverbed, splash or water. A riverbed floor below a water surface (plus a splash and the "die" animation) would make the same physical result read as "fell into the river".

## CC0 assets found (staged on D:, nothing imported yet)

Staged at `D:\sketchworld_models\assets\kenney_mirror\3d\` from the GitHub mirror `shorepine/kenney` (commit `3694c6879e487c108f55677be7dd2ca75b07cc3b`). Every kit there carries Kenney's `License.txt`: Creative Commons Zero (CC0), personal, educational and commercial use, attribution not required. Contact sheet rendered by `runtime/asset_probe.py`: `D:\sketchworld_models\assets\kenney_mirror\contact_sheet.png`.

| Kit | Files | Most useful models |
|---|---|---|
| mini-characters | 27 | `character-male-a` … `female-f`: **rigged, 32 animations each including idle, walk, sprint, jump, fall, die** |
| fantasy-town | 168 | modular `wall-*` / `wall-wood-*` (1 m tiles) and `roof-*` pieces (house of any footprint), `watermill`, `windmill`, `fountain-*`, `stall-*`, `lantern`, `hedge-*`, `tree-high-round` |
| castle | 77 | `tower-square-*` stackable tower parts, `bridge-straight`, `bridge-draw`, `gate`, `flag` |
| graveyard | 92 | `pumpkin-carved`, `lightpost-*`, `crypt`, `gravestone-*`, `iron-fence-*`, `pine-crooked`, `character-ghost` (animated) |
| nature | 329 | trees in several seasons (`tree_default_fall`), `cliff_*`, `ground_river*` bank tiles, `campfire_stones` |
| survival, mini-forest | 104 | tents, camp props, small forest pieces |

Other CC0 sources worth using: [Quaternius Stylized Nature MegaKit](https://quaternius.com/packs/stylizednaturemegakit.html) (116 textured nature models, CC0; free part downloads through itch.io), Poly Haven and ambientCG (CC0 HDRI skies and ground textures).

## Ideas, ordered by value for the demo and the judges

1. **A real character as the RL tester.** Drive the Kenney mini-character's walk/sprint/jump/fall/die animations from the RL character's velocity and floor state. The fall into the river becomes a visible fall with a "die" pose. Physics and policy stay unchanged; only the visual mesh changes.
2. **Houses that match the drawn footprint.** Build each house from fantasy-town wall and roof tiles sized to the drawn width × depth (1 m grid), instead of scaling one model. Same for towers: stack castle tower parts to a height.
3. **Sky, horizon, banks.** Sky atmosphere + HDRI, ground continuing past the play area with fog, river banks (nature `ground_river*` tiles or a carved bed), water material.
4. **Gameplay symbols in the legend.** Star = collectible, flag = goal, S = start. The drawing then defines a game, not only a map: "draw a level, play it, and the RL tester checks it can be beaten".
5. **Play it yourself.** A "Play" button that starts the level with the player controlling the same character (Editor PIE through the editor MCP `StartPIE`, or a `-game` window).
6. **An RL task the hand-written reference cannot do.** Give the tester only the goal, not the drawn route, and let it explore. If it reaches the goal another way (wading a shallow river, jumping a fence), report it as a design exploit the drawn route does not show. A route follower cannot find this by construction, so this is where RL adds value. Held-out worlds must be written and hashed before training.
7. **Kiroween night theme (optional).** A world theme switch that swaps props for graveyard pieces (pumpkins, lightposts, crooked pines, fog, moonlight). Cheap with the staged kit, and memorable in a Kiroween video.

## Prior work to cite honestly

[Sketch2Scene (Tencent, arXiv 2408.04567)](https://arxiv.org/abs/2408.04567) generates playable 3D game scenes from casual sketches via diffusion and procedural generation in a game engine. Sketch World differs in what happens after the first scene: drawing revisions are applied without losing manual edits, a learned tester plays every revision in engine physics, and the Kiro agent repairs the world through MCP. Everything runs locally on one GPU. The write-up should name Sketch2Scene and state this difference.
