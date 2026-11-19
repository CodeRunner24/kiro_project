# Playable level and world look (R-16)

The drawn world becomes a small game level, and it should look like a place rather than a diagram floating in a void.
All results here come from the real Unreal Engine 5.8.4 (`-game` renders and NullRHI playtests).
Turkish report with embedded images: `RESULTS.html` (built by `make_report.py`).

## What changed (all visual-only parts are NoCollision)

- **Game layer** (step 11): the scene's optional `route_m` becomes a stone start pad (2 m), wooden checkpoint posts every 8 m of
  route length and a goal beacon (pole + sphere) at the last point. The pawn spawns at the first route point. The builder logs
  `SketchGoal reached <t> s` once when the player pawn comes within 1.5 m (XY) of the goal; `t` is measured from the builder's first
  tick after the scene was applied, so it includes startup time and is not the controller's episode time.
- **Water body**: under the river surface a NoCollision water box fills the channel from z -0.5 m down to -6 m (straight and curved
  rivers), so a fall reads as falling into water. Line traces still find the gap (automation tests unchanged and passing).
- **Outer ground**: a builder-owned 200 m NoCollision grass ring just below the terrain top (z -0.02 m). The map no longer floats in a
  blue void. Fog was not changed: in these renders the ring reaches the horizon, so the void is gone without it.
- **Materials** (`unreal/SketchWorld/Scripts/setup_visuals.py`, `mvp.ps1 -Action Visuals`, run once with the editor closed):
  M_Water deeper blue, roughness 0.08, slight emissive; M_Grass two greens blended by world-position noise.
- **Tower fix**: the tower was white because the glTF import left the Castle Kit material instances
  (`tower-square-base/Materials/colormap`, `tower-hexagon-roof/Materials/colormap`) on Interchange's `T_White_srgb` with
  `BaseColorFactor` 1,1,1, although the kit's `colormap` texture had been imported next to them
  (`artifacts/tower_inspect.json`, read-only inspection by `inspect_tower.py`). In addition the C++ tower branch replaced the base
  material with the catalog `M_Stone` (linear 0.35/0.38/0.40), which renders near-white under this lighting. Fix: `setup_visuals.py`
  binds the imported colormap to `BaseColorTexture`, and a `stone` tower now keeps the kit colormap (other material keys still
  replace it).
- **CC0 dressing**: Kenney `plant_bush`, `flower_redA`, `rock_smallA` scattered on free land, seeded from the world size,
  target count clamp(area / 40, 10, 150) (drawing_3: 120). Points within 1.5 m of any entity footprint (yawed bbox), of the river
  channel, or within 2 m of the route are rejected (at most 20 tries per item, so fewer may be placed; the placed count is not
  measured here).
- **House details**: a door, two windows and a chimney as NoCollision extra parts; the house body and roof are unchanged
  (R-04 roof override behaviour and its tests are unchanged).
- Model sources and licenses: `docs/ASSETS.md`.

## Evidence

| What | Files |
|---|---|
| Before, drawing_3 (read-only, earlier commit 188f9cb, same command line) | `experiments/drawing_3/artifacts/unreal/baseline_unreal.png` |
| Before, drawing_v3_a (read-only; same entity geometry as fixture `drawing_v3_a.json`, checked by code) | `experiments/drawing_v3/artifacts/render_r1/baseline_unreal.png` |
| Intermediate drawing_3 render (start pad still grass, checkpoint posts 0.12 m) | `artifacts/drawing_3_try1/` |
| After, drawing_3 | `artifacts/after_drawing_3/baseline_unreal.png` (25.8 s wall, `render.json`) |
| After, drawing_v3_a | `artifacts/after_drawing_v3_a/baseline_unreal.png` (25.8 s wall) |
| drawing_3 playtest after the look changes | `artifacts/playtest_after/` (`summary.json`, `result.json`, `engine.log`) |
| After the review follow-up (sand banks, darker water, grey tower body, larger grass noise), drawing_3 / drawing_v3_a | `artifacts/after2_drawing_3/` (27.3 s wall), `artifacts/after2_drawing_v3_a/` (26.2 s) |
| drawing_3 playtest after the follow-up | `artifacts/playtest_after2/` (job `0ca02cb75b7e41aa96ab8275773bd85a`, 15.0 s wall) |

### Review follow-up (visual only)

After an orchestrator review of the first after-renders: sand bank strips (0.8 m, NoCollision, new material `M_Sand`) along both
river banks and along lake outlines, which also hide the stair-stepped slice edges of the curved river and the outline lake;
darker water base colour; M_Grass noise scale 0.0015 → 0.0005 (larger patches); M_Stone changed to a mid grey (linear 0.11-0.12)
and the tower body takes the catalog material again, because the Castle Kit colormap's light beige still read as white. The roof keeps
the kit colormap. In these renders the animated mini-character stands on the start pad: the `-game` render has no RL port, so it is
play mode (see `experiments/rl_video_character/README.md`). Visible limits that remain: the grass noise pattern is still visible at
this distance, and the slice steps are covered by the strips, not removed.

The follow-up playtest gave the same outcome again: ppo success 14.933 s, reactive success 14.933 s, both terrain_1 → bridge_1 →
terrain_1, and its `engine.log` again contains `SketchGoal reached 15.17 s` (`[2026.11.19-11.07.29:701][471]`).

Renders: `python experiments/playable_level/render.py <fixture> <label>` (the `apps/studio/pipeline.render` command line,
1280 x 960, perspective view, one run each).

### drawing_3 playtest: outcome unchanged

One run, both controllers, PPO deterministic (frozen policy `experiments/rl_sensor/artifacts/policy.zip`), route = the drawn route
from `experiments/drawing_3/artifacts/scene.json`, world `playable_level_d3` from fixture `drawing_3`, job
`4eda60ec1c684173956d1a898b33260b`, 15.0 s wall.

| Controller | Earlier (188f9cb) | After R-16 look |
|---|---|---|
| ppo (frozen RL policy) | success, 14.933 s simulated, terrain_1 → bridge_1 → terrain_1, bridge crossed | success, 14.933 s, terrain_1 → bridge_1 → terrain_1, bridge crossed |
| reactive (hand-written reference, not RL) | success, 14.933 s, same floors, crossed | success, 14.933 s, same floors, crossed |

The identical simulated times and floor sequences are consistent with "no new collision": every added component is NoCollision.
This is one deterministic run on one world, not a general proof.

### Goal logic in the real engine

The same playtest's `engine.log` contains:

```
[2026.11.19-10.43.11:209][471]LogTemp: Display: SketchGoal reached 15.17 s
```

Only one line appears: the goal is reported once per applied scene, and the second controller ran in the same scene without a
re-apply.

## "Play it yourself" launcher (step 14)

`apps/studio/pipeline.play_world(sess)` writes the effective world to `Content/Scenes/studio_<id>_play.json` and starts a
non-blocking `-game -windowed -ResX=1600 -ResY=900` Unreal window. One smoke run on 19 Nov 2026 with the existing world
`studio_smoketest` (`artifacts/play_world_smoke.log`): the log shows the command line, `SketchWorld Scene r1 | 60x40 m | created 7`,
and `SketchTester: mini-character attached (6 animations, scale 2.234)`. The window was closed after ~30 s with `CloseMainWindow`
(`UGameEngine::Tick.ViewportClosed`). Nobody played it; walking to the goal by keyboard was not tested here.

## Limits

- One render per world and one playtest run; no human play session was recorded here.
- The outer ring uses the same grass material as the terrain, so the play-area edge is visible only through the dressing and objects.
- After the follow-up the tower body uses the flat catalog material (no stone texture); only the roof shows the kit colormap.
- No fog tuning; a lower camera may still see the sky line at the end of the 200 m ring.
