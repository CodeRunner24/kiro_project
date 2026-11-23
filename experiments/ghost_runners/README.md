# R-31 ghost runners

Replays the 10 recorded learned-PPO runs (`ppo_jump`, BC+PPO, frozen) of drawing 2-B at once in rendered Unreal, as
translucent Kenney testers (`ASketchGhostReplay`, `-SketchGhosts=<json>`, material `M_Ghost`).

**These are replays of recorded runs, not new runs.** No physics or controller runs during the replay; the ghosts follow the
recorded traces of the playtest jobs below. Drawing 2-B is code-drawn, not a hand drawing or phone photo.

| Video | Job (experiments/playtest_report_v2) | Recorded result | Engine ghost lines |
|---|---|---|---|
| `artifacts/r2_ghosts/r2_ghosts.mp4` | `db7f9b5deb644d6290c5066ee3e1e69c` (r2, 19 Nov 2026) | 6/10 runs, seed 0 (4 falls) | 6 success, 4 fall |
| `artifacts/r3_ghosts/r3_ghosts.mp4` | `bc13ea0addc646198101b477b041df22` (r3) | 10/10 runs, seed 0 | 10 success |

Each video is 12.2 s (183 frames at 15 per simulated second, real time); one replay takes about 27 s wall time, with no engine crash on 21 Nov 2026.
The caption and the "crossed k/10, fell m" counter come from the recorded JSON, and the engine's `SketchGhost <label> <result> <t>` lines match the
recorded summary (`record.json` → `log_matches_summary`).

Run: `python -u experiments/ghost_runners/ghosts.py [r2] [r3]`, then `python experiments/ghost_runners/make_report.py`.
The script rebuilds the scene (`WorldStore().base('drawing_rev_b', rev)` + overrides) and stops unless its sha256 equals the job's
`metadata.scene_sha256`; it writes the scene as fixture `Content/Scenes/ghost_runners_<label>.json` (r1/base 0, like `pipeline.render`).
It needs the M_Ghost asset (`mvp.ps1 GhostMaterial`) and the Kenney mini-character (`mvp.ps1 ImportCharacter`).

Limits: the runs differ only by a start jitter inside 0.5 m, so the ghosts move as one tight group until the deck end. The camera shows the
whole route, so the ghosts look small (1.5 m tall at 30-40 m). Raw frames and engine logs are git-ignored. The contact sheet uses the same
4 x 2 layout as `experiments/rl_video_character/contact_sheet.py`, but that file is a CLI script with no importable function, so the code is copied.
