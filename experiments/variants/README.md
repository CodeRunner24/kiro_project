# Look variants and new drawable types in Unreal (R-19b)

User request (19 Nov 2026): let the drawing describe many more things, and let the user choose how a region looks afterwards
(for example a green area → lawn, flower meadow, dry grass or autumn). This experiment is the contract + Unreal half (R-19b).
The Studio choice cards are R-19c (FEAT-006); extraction of the new legend symbols is R-19a (`experiments/drawing_vocab`).

**Inputs are hand-written scene fixtures** (`make_fixtures.py`), not extracted from a drawing:
`variants_v1.json` (80 x 60 m, 28 entities) and `drawing_3_variants.json` (drawing_3 + look-only variants + 3 NoCollision additions).
All images and playtest results come from the real Unreal Engine 5.8.4.

## Contract (both mirrors, `SceneDefinition.cpp` and `scripts/kiro_checks.py`)

- New types: ground regions `meadow`, `field`, `sand` (box or schema-3 `outline_m`) and point props `windmill`, `watermill`, `well`,
  `campfire`, `tent`, `lamp`, `stall`.
- Optional `variant`, fixed enum per type: terrain/meadow lawn | meadow_flowers | dry_grass | autumn; forest oak | pine | autumn | mixed;
  house wood | stone | brick; bridge wood | stone; road dirt | cobble; tower stone_square | hexagon. Anything else is rejected with
  `variant for <type> must be one of: <list>` (`none` for types without variants). Self-test cases: unknown variant, variant on rock,
  variant not a string, outline on windmill.
- Collision rule (recorded in `.kiro/specs/drawing-intelligence-v3/requirements.md`): windmill, watermill, well, tent, stall have one
  box over `size_m`; campfire and lamp are NoCollision; regions are 2 cm NoCollision layers; variants never change collision.

## Unreal

Models (CC0, `docs/ASSETS.md`) imported by `unreal/SketchWorld/Scripts/import_variants.py` (`mvp.ps1 -Action ImportVariants`,
12/12 static meshes); flat variant materials by `setup_visuals.py`. Notes from the renders:
- The Fantasy Town `windmill` / `watermill` models are only the rotor and the water wheel (0.47 x 3.1 x 3.1 m and 0.85 x 1.8 x 1.8 m
  bounds), so a primitive building carries them. The kits have no well: it is built from primitives.
- The Survival Kit `tent` rendered as a bare wooden frame (`artifacts/try_perspective/`), so the Nature Kit `tent_detailedClosed` is used.

Automation test `SketchWorld.MVP.Variants` (Test run 2026.11.19-11.32.22: 7 tests, 0 failed): every variant value maps to its material or
model, every new type is built, downward traces hit the blocking props and only the terrain at campfire/lamp/regions, the three remaining
terrain variants applied as revisions update only the terrain, and the two error cases are rejected with the exact message.

## Evidence

| What | Files (wall time of the render) |
|---|---|
| All groups, perspective | `artifacts/variants_v1_perspective/baseline_unreal.png` (25.6 s) |
| All groups, top-down | `artifacts/variants_v1_ortho/baseline_unreal.png` (25.6 s), per-group crops `artifacts/variants_v1_ortho/crops/*.png` |
| drawing_3 with variants | `artifacts/drawing_3_variants_perspective/baseline_unreal.png` (25.7 s) |
| First take (survival tent frame) | `artifacts/try_perspective/`, `artifacts/try_ortho/` |
| drawing_3 variants playtest | `artifacts/playtest_drawing_3_variants/` |

Crops are cut from the one ortho render with the camera formula of `SketchWorldBuilder::ConfigureCamera`, so they show the same pixels.

### drawing_3 playtest: outcome unchanged with look-only variants

`drawing_3_variants`: terrain dry_grass, forest autumn, house stone, bridge stone, road cobble, tower hexagon, plus a meadow region, a
campfire and a lamp away from the route (all NoCollision). One run, both controllers, PPO deterministic, route from
`experiments/drawing_3/artifacts/scene.json`, job `22a032b6f5b34654b2302f2fc31ce97f`, 15.1 s wall.

| Controller | Earlier (drawing_3, 188f9cb) | drawing_3_variants |
|---|---|---|
| ppo (frozen RL policy) | success, 14.933 s, terrain_1 → bridge_1 → terrain_1 | success, 14.933 s, terrain_1 → bridge_1 → terrain_1 |
| reactive (hand-written reference, not RL) | success, 14.933 s, same floors | success, 14.933 s, same floors |

One deterministic run on one world; consistent with "variants do not change collision", not a general proof.

## Limits

- Extraction does not emit the new types yet: `experiments/drawing_vocab` keeps them as proposals; wiring them into scenes and the Studio
  choice cards (R-19c) is open.
- Variants are flat material swaps or model swaps; house variants change only the wall colour (no Fantasy Town wall pieces yet).
- Props have no `yaw_deg`; the windmill rotor does not turn; flowers are small at the overview distance.
