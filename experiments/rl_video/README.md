# RL video: rendered chase-camera runs in real Unreal

The playtests run headless (`-NullRHI`). For the demo video, `record.py` runs **the same frozen PPO policy**
(`experiments/rl_sensor/artifacts/policy.zip`, deterministic) with the same env and the same fixed
1/30 s physics step (`-benchmark -fps=30`); only rendering is turned on. `SketchRLComponent` gets
`-SketchRecordDir=...`, places the character's own camera behind and above it each tick
(`UpdateChase`), and saves one screenshot per tick. ffmpeg turns those frames into an MP4 at 15 fps.

```
python -u experiments/rl_video/record.py <world> <label> [ppo|reactive] [revision]
```

The scene comes from the MCP world store (`apps/world_mcp/worlds/<world>`) with the given revision
(default: latest) and the manual overrides applied. Frames written before `reset` returned are
dropped, because they still show the default map.

## Runs (19 Nov 2026, seed 0, RTX 5070 Ti, 1280Ã—720)

| label | world / revision | result | sim time | frames | wall time |
|---|---|---|---|---|---|
| `drawing3_ppo` | `drawing_3` r1 (drawing 3 with legend) | success | 14.93 s | 262 | 46.3 s |
| `revb_r2_wide_river` | `drawing_rev_b` r2 (river widened to 18.72 m, old bridge) | fall | 3.73 s | 94 | 15.2 s |
| `revb_r3_bridge_fixed` | `drawing_rev_b` r3 (bridge lengthened to 24.5 m) | success | 10.0 s | 188 | 38.1 s |

The results match the headless MCP playtests of the same revisions (r2 fall, r3 success).
Each run is one episode with one seed; it shows the behaviour and is not a success rate.

The r2 â†’ r3 pair is the revision loop on video: a drawing revision makes the river wider than the
bridge, the RL tester falls in, the bridge is fixed through `apply_scene_patch`, and the same tester crosses.

## Known issue

Rendered UE 5.8.4 runs sometimes crash mid-episode with
`Assertion failed: IsValid() [RenderGraphDefinitions.h:360]`, preceded by `GPUMessaging.cpp` ensures.
It happened in 2 of 10 rendered runs on 19 Nov 2026 (one drawing 3 run, one r3 run; the other 8 include the studio run and a check run), never in headless runs. The cause is not
known. `record.py` now keeps the crashed log as `engine_crash_attemptN.log` and repeats the identical
run (up to 3 attempts); `record.json` lists the crashes before the successful attempt.

## Files

- `artifacts/<label>/<label>.mp4`: video
- `artifacts/<label>/<label>_sheet.jpg`: 8 evenly spaced frames
- `artifacts/<label>/record.json`: result, timings, frame count
- frames and engine logs are git-ignored runtime data
