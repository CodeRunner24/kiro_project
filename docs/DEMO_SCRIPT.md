# Demo video script (target 2:45, English voice-over)

Rules from the hackathon: under 3 minutes, real footage of the app running on Windows, no copyrighted music. Every shot below must be a real recording; numbers on screen must come from the run being shown.

| Time | Shot | Voice-over (draft) | Source |
|---|---|---|---|
| 0:00–0:12 | Hand drawing a map on paper with a pen: river, bridge, house, trees, red route, "WORLD: 60 m x 40 m" | "Every level starts as a sketch. What if the sketch was the level?" | Phone camera, real paper |
| 0:12–0:25 | Phone photo uploaded in Studio; frame found and rectified | "Sketch World takes a photo of the paper." | Studio screen capture |
| 0:25–0:50 | Interpretation step: SAM masks, Gemma legend check, size note read, objects listed in meters | "SAM 3.1 finds the shapes, Gemma checks them against the legend and reads the scale, and plain computer vision measures everything in meters. All local, on one GPU." | Studio |
| 0:50–1:05 | Unreal render of the world | "The result is a real Unreal Engine world with collision." | Studio render / Unreal |
| 1:05–1:25 | RL chase-camera video: character walks the red route over the bridge | "A trained RL character walks the route I drew, in real engine physics." | `record.py` or Studio video button |
| 1:25–1:40 | Manual edit in the world (stone roof); then the paper: widen the river with a blue marker, new photo | "I change the roof by hand, then redraw the river wider." | Studio + paper |
| 1:40–1:55 | Revision diff: only river changed, roof kept. Playtest: character falls into the river | "Only the river changes; my roof stays. The tester falls in. That is a bug in my level, found in seconds." | Studio |
| 1:55–2:20 | Kiro IDE chat: Level Doctor / agent calls `inspect_world`, `apply_scene_patch` preview, apply, `run_playtest` | "I ask Kiro. Through our MCP server it reads the world, lengthens the bridge, and runs the real playtest again." | Kiro IDE screen capture |
| 2:20–2:35 | Chase-camera video: character crosses the longer bridge | "Same tester, same policy. It crosses." | `record.py` |
| 2:35–2:45 | Chimera diagram + repo URL | "OpenCV, SAM, Gemma, Unreal, PPO and MCP, stitched together with Kiro specs, steering and hooks. Sketch World." | README diagram |

## Shots added after the overnight work (each backed by a real artifact)

These can replace or shorten the shots above; the timing will be set after a dry run. The source column is the artifact the shot is cut from or must re-create. All inputs are code-drawn; on screen they must be labelled as test drawings, never as paper.

| Shot | Voice-over (draft) | Source |
|---|---|---|
| Curved river drawing → Studio overlay (polyline band, forest and lake outlines) → Unreal render | "Rivers can curve, forests and lakes keep their outline." | `experiments/drawing_v3/artifacts/cv_a/overlay.png`, `render_r1/baseline_unreal.png`; live: Studio with "Drawing v3-A" |
| Studio "Your choices" cards: pick Autumn for the terrain, Pine for the forest; "Needs your confirmation": confirm the forest | "It asks when it is unsure, and I choose how things look." | `apps/studio/validation/ui4_1a_flagged.png`, `ui4_1_choices.png`; live: Studio |
| "Show in Unreal Editor": the world appears in the open editor; second drawing → only the river and one house update, actor names stay | "The same world goes live into the Unreal Editor, through Unreal's own MCP server." | `experiments/editor_live/artifacts/r1_perspective.png`, `r2_perspective.png`, `sync_r2.json`; Studio `ui4_4_editor.png` |
| "Play it yourself": game window with the start pad, checkpoints and goal | "And I can play it myself." | Live recording needed (launcher tested, `experiments/playable_level/artifacts/play_world_smoke.log`; not yet played by a human on camera) |
| Animated tester falls into the wider river (fall pose), then crosses the fixed bridge | "The tester falls in the river. After the fix it crosses." | `experiments/rl_video_character/artifacts/revb_r2_wide_river/revb_r2_wide_river.mp4`, `revb_r3_bridge_fixed/revb_r3_bridge_fixed.mp4` |
| Timeline badges r1 crossed → r2 fell at x=… → r3 crossed; k/N table, red X fall points | "Every revision gets a badge from ten real runs." | `apps/studio/validation/ui_text.txt` (r2: PPO 0/10, fell at x=13.6), `4_playtest_fixed.png`; `experiments/playtest_report_v2/` |

## Before recording

- Real hand drawing and phone photo (needs the user). Synthetic images must not be shown as paper.
- English version of the chimera diagram.
- One full dry run of the loop on the real drawing; keep the run IDs so the numbers on screen can be traced.
- Unload Gemma after the session: `ollama stop gemma4:12b`.
