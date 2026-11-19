# R-20: bridges come out too short (measurement)

User observation (19 Nov 2026): generated bridges look generally too short; cause unknown.
Goal of this experiment (R-20.1): measure the bridge length against known truth on every code-drawn drawing and
tracked fixture with a bridge, separately for each step, and name the step that shortens the bridge. Phase
`before` is the state before any fix (commit `02c4ce8`). Phase `after` is added by the fix step.

## Inputs and labels

- **Drawings (code-drawn synthetic, not hand drawings or phone photos):** `drawing_3`, `report_drawing_2` A and B,
  `drawing_v3` A and B, `drawing_vocab`, `sketch_revision` A and B (map frame crop), and four
  `test_extract.painted()` maps (default, `bridge_angle=12`, `river_half=130`, `river_curve=True`; written to
  `artifacts/<phase>/inputs/`). Truth comes from each experiment's truth file (`truth.json`, `drawing_b.truth.json`,
  `*.ground_truth.json`) or from the painted geometry. `drawing_3/artifacts/truth.json` declares an 80 x 60 m world
  (0.08 m/px), which is used here. `sketch_revision` truth has only the length and a spans flag, so per-end truth is unknown.
- **Hybrid (SAM 3.1 + Gemma):** recorded outputs only, not re-run: `drawing_v3/artifacts/scene_hybrid_a.checked.json`
  and the fixture `drawing_hybrid_2.json` (source image `report_drawing_2/artifacts/drawing.png`).
- **Fixtures:** all 22 git-tracked `unreal/SketchWorld/Content/Scenes/*.json` have a bridge; truth = the fixture.
  Each is labelled from its own description: `hand-written fixture`, or `tracked fixture from a recorded
  extraction/model run on a code-drawn synthetic drawing`. Copies in `scenes/fix_*.json` have the revision
  normalized to 1/0 so a fresh builder accepts them; the original sha256 is in `stage_ab.json`.

## Stages

- **A extraction:** `extract.extract` (CV) on the image.
- **B scene JSON:** the Studio path `pipeline.load_drawing` + `pipeline.interpret(mode="cv")` →
  `scenes/draw_*.json`, and `world_store.bridge_checks` (2D precheck) on it.
- **C Unreal build:** `SketchWorld.R20.BridgeMeasure` (`unreal/SketchWorld/Source/SketchWorld/SketchBridgeMeasureTest.cpp`,
  NullRHI automation, UE 5.8.4) builds each scene in a new map and samples the bridge axis every 0.05 m with 3 m
  padding: a down trace against the bridge actor's own colliders (deck collision), the scene-wide trace with and
  without the bridge, and the two highest rendered static-mesh top faces with their owners (local bounds box of every
  visible mesh component, collision or not: exact for the cube parts, bounds only for CC0 models). Raw output:
  `scenes/*.unreal.json` (never edited). `measure.json` is derived from it.
- **Engine captures:** the open SketchWorld editor, `EditorSync.sync` + `shows` + `capture("overview")`
  (visual evidence only; a sync is not a playtest).
- **Playtests:** real Unreal, `both_jump` (= `ppo_jump`, learned BC+PPO, frozen, plus `reactive_jump`, a
  hand-written reference, not RL), 10 runs, seed 0.

## Commands (phase `before`, run 19 Nov 2026)

```
python experiments/bridge_length_r20/measure.py scenes   --phase before   # 10.4 s, 36 cases
python experiments/bridge_length_r20/measure.py unreal   --phase before   # 22.6 s, 36 *.unreal.json (editor closed)
python experiments/bridge_length_r20/measure.py derive   --phase before
python experiments/bridge_length_r20/measure.py playtest --phase before   # 69.2 s, 4 jobs
python experiments/bridge_length_r20/measure.py capture  --phase before   # 27.0 s (editor answered after 15.8 s)
```

The first `unreal` run used the probe of commit `15bcc77`, which only had the scene-wide trace. Because the deck top
and the terrain top are both at z 0, that trace reported `terrain_1` over land on many bridges (painted default map:
6.0 of 12.05 m), which looked like a collision loss. The probe was extended with a bridge-only trace (`02c4ce8`) and
the run was repeated; only the repeated run's output is kept. The scene-wide result stays in `measure.json` as
`shared_trace_bridge_length_m`.

## Finding (before; 1 run each, 0.05 m sampling)

29 bridges whose truth reaches both banks were measured in Unreal (`measure.json` → `shortening_stages`):

| Stage (vs previous) | Bridges deviating > 0.25 m | Median delta | Range |
| --- | --- | --- | --- |
| C engine visible vs engine collision | 29 / 29 | −6.8 m | −12.8 … −3.8 m |
| A extraction vs truth | 1 / 29 (10 measured) | −0.02 m | −0.388 … +0.157 m |
| B scene JSON vs A | 0 | | |
| C engine collision vs B | 0 | | |

- **The Unreal build shortens the bridge visually, not physically.** Deck collision equals the scene length within
  the sampling step (e.g. drawing v3-B: 13.95 m collision for 13.98 m in the scene). Over land, the deck top (z 0) is
  coplanar with the terrain top on every measured bridge (`tie_length_m`, owner `terrain_1`), and the river's sand
  bank strips (`river_1`, top z 0.012 m) cover the deck at both banks (1.3 to 1.65 m per bridge). The bridge is the
  strictly highest surface only over the water: `visible_over_land_m` is 0.0 m west and east on all 29 bridges.
  Example drawing v3-B: collision 13.95 m, visible 8.0 m, coplanar with terrain 3.95 m, under the sand strips 1.6 m,
  under route markers 0.4 m. Engine capture `artifacts/before/captures/drawing_v3_b_overview.png` (sha256 `34862c6d…`)
  shows the deck only between the two sand strips.
- **Extraction:** only drawing 3 loses more than 0.25 m (14.812 m vs 15.2 m truth, deck at −6°). Drawing 2 A/B lose
  0.215 m (13.541 vs 13.756 m, 10°; same in its recorded hybrid). The 12° painted deck comes out 0.157 m longer
  (12.063 vs 11.906 m: the length is scaled with the x scale only). `sketch_revision` A and B: CV finds no bridge at all (no tan deck in that
  palette), so they have no length to compare.
- **2D precheck:** `bridge_checks` ignores `yaw_deg`. For the 10° and 12° decks the engine deck ends lie 0.107 to
  0.128 m inside the precheck end x (`engine_minus_precheck_end_x_m`); for 0° decks the difference is within one step.

## Playtests (before, `both_jump`, 10 runs, seed 0)

| Case | Job | ppo_jump | reactive_jump (reference, not RL) |
| --- | --- | --- | --- |
| fixture drawing_3 | `79ce8dc0881043ae86478debb8cf8179` | 10/10 runs, seed 0 | 10/10 runs, seed 0 |
| fixture drawing_v3_a | `b936cff6cafc4b93949173dade526b14` | 10/10 runs, seed 0 | 10/10 runs, seed 0 |
| fixture gap_bridge | `71109f985dec4a0489fad218bc4359fd` | 10/10 runs, seed 0 | 10/10 runs, seed 0 |
| drawing 2-B stage-B scene (as drawn) | `cd0a7adf9e81427a9de1f7d762e813d5` | 0/10 runs, seed 0 (10 falls) | 0/10 runs, seed 0 (10 falls) |

The three fixtures cross, which matches the finding that collision is not shortened. Drawing 2-B is drawn with a
bridge shorter than its river (truth: 2.5 m short at each end), so the falls into `river_1` are the expected result
for that drawing, not evidence about the Unreal step. A failed run is not proof that a route is impossible.

## Limits

- One measurement run per scene and one playtest job per case; all drawings are code-drawn synthetic images.
- Hybrid numbers come from recorded outputs; SAM 3.1 + Gemma was not re-run.
- "Visible" is a geometric measure (highest top face of mesh bounds), not a pixel count; the engine captures are the
  visual check. Coplanar surfaces have no defined winner on screen (z-fighting).
- Sampling step 0.05 m: lengths carry ±0.05 m.
