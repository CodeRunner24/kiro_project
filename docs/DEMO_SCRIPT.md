# Sketch World demo video

[Watch the Full HD cut](../experiments/demo_clips/artifacts/submission_draft.mp4) · [Source manifest](../experiments/demo_clips/artifacts/clips.json)

| Time | What appears | Evidence |
|---|---|---|
| 0:00–0:11 | At the short bridge the tester falls. On the longer bridge it crosses. | Two new 1920 × 1080 Unreal captures of Drawing 2-B, revisions 2 and 3, with the same frozen PPO policy and seed 0. One episode per recording. |
| 0:11–0:20 | See the test drawing alongside the generated level, followed by the Studio build animation. | Code-drawn test map, Unreal revision 1 render and a Studio recording from the Fast CV flow. |
| 0:20–0:25 | Compare the drawing with hybrid geometry. | Drawing 3 with the recorded SAM 3.1 and Gemma 4 overlay. |
| 0:25–0:31 | Widen the river while keeping the tree placed in the first build. | Paired recorded Unreal renders and placement verification. |
| 0:31–0:36 | Switch from daylight to moonlight and add the haunted preset. | Recorded Unreal renders. The night render is brightened for the video. |
| 0:36–0:43 | See the short bridge and the proposal to reach both banks. | Crops of the live Studio fix screen. |
| 0:43–0:51 | Replay an exported playtest from the terminal. | Rebuilt text and figures drawn from the recorded CLI comparison. Both controllers went from 0 to 10 successes in 10 runs with matching sampled starts. |
| 0:51–0:58 | Compare before and after the user-approved Codex MCP patch. | Route plots from a separate run. PPO went from 6 to 10 successes in 10 runs, and the reference controller from 5 to 10. |
| 0:58–1:03 | Race the recorded ghost. | Scripted player probe against a recorded PPO run. |
| 1:03–1:08 | Follow the tester beyond the bridge. | Continuation of the opening Unreal replay after the repair. |

## Additional recording material

- A real paper run would use two photos from the same drawing and a verified revision. The footage in this cut uses code-drawn fixtures.
- A recording in Kiro IDE would show the Level Doctor preview, user approval and retest with the actual job IDs. [Kiro recording steps](LEVEL_DOCTOR_SESSION.md)
- The original instrumental score accompanies on-screen English text. A narrated version would read the timings from the source manifest.
