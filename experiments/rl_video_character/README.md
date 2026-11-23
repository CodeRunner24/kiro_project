# Animated CC0 character as the visible RL tester (R-16)

The RL tester used to be drawn as an orange capsule in recordings. It is now the Kenney **Mini Characters**
`character-male-a` (CC0, staged mirror `D:\sketchworld_models\assets\kenney_mirror\3d\mini-characters`), imported with its
skeleton and animations by `unreal/SketchWorld/Scripts/import_character.py` (`mvp.ps1 -Action ImportCharacter`).

The import produced 2 skeletal meshes (`body-mesh`, `head-mesh`, one shared skeleton), 32 animation sequences, 1 material instance
and 1 texture (`artifacts/import_character.json`, moved from `unreal/SketchWorld/Validation/`). As with the Castle Kit, the glTF import left
the material on a white placeholder texture; the script binds the imported `colormap` to `BaseColorTexture`.

## What the character changes, and what it does not

- `USketchTesterVisual` (C++) attaches the two NoCollision skeletal meshes, scaled to 1.5 m, feet at the capsule bottom.
  It is attached only in record mode (`SketchRLComponent::UpdateChase`, `-SketchRecordDir`) and in play mode (no `-SketchRLPort`,
  rendering on, with a third-person spring-arm camera). Plain NullRHI RL runs and playtests have no visual.
- Each tick the animation follows velocity and floor state: grounded and < 0.3 m/s idle, < 4 m/s walk, otherwise sprint;
  airborne with vz > 0 jump, falling fall; z < -0.5 m die. The mesh turns toward the horizontal velocity.
- The capsule, CharacterMovement, the RL observation and the controller are unchanged.
- Record-mode camera: when the tester falls, the chase camera now stays at least 3.3 m up and looks at the water surface where the
  tester went in (before, it followed the tester below the terrain top: see `artifacts/revb_r2_wide_river_attempt1_camera_below/`).

## Runs (19 Nov 2026, seed 0, frozen PPO `experiments/rl_sensor/artifacts/policy.zip`, deterministic, 1280 x 720)

`RL_VIDEO_OUT=experiments/rl_video_character/artifacts/<name> python -u experiments/rl_video/record.py drawing_rev_b <name> ppo <rev>`
(world `drawing_rev_b` from `experiments/report_drawing_2/revision_loop.py`; the earlier videos in `experiments/rl_video/artifacts`
are untouched).

| Run | World / revision | Result (this recording) | Headless result (`experiments/report_drawing_2/artifacts/revision_b/loop.json`) | Earlier capsule video (`experiments/rl_video`) |
|---|---|---|---|---|
| `revb_r2_wide_river` | r2, river widened to 18.72 m, old bridge | fall, 3.73 s simulated, 94 frames, 28.3 s wall | ppo fall, 3.733 s | fall, 3.73 s, 94 frames |
| `revb_r3_bridge_fixed` | r3, bridge lengthened to 24.5 m | success, 10.0 s, 188 frames, 39.9 s wall | ppo success, 10.0 s | success, 10.0 s, 188 frames |
| `revb_r2_wide_river_attempt1_camera_below` | r2 (first take, before the camera fix; folder renamed after recording, so its `record.json` still names the old video path) | fall, 3.73 s, 94 frames, 28.9 s wall | | |

The recorded results equal the headless results for the same revisions, as expected: only visual components were added.
Each run is one episode with one seed; it shows behaviour, not a success rate.

Contact sheets (8 evenly spaced frames after the reset): `artifacts/<run>/contact_sheet.png` (`contact_sheet.py`).
Raw frames and engine logs stay local (git-ignored), like `experiments/rl_video`.

## Limits

- One character model; no blend between animations (each state switch restarts the clip) and no root motion.
- Play mode was built but not recorded here; the launcher evidence is in `experiments/playable_level/`.
