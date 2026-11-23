# R-33 · Race the tester

Playtest the current revision in Studio, then choose **Race the tester** in the Test step. Your first movement input starts both clocks. The ghost replays `ppo_jump` run 0 from that revision's latest playtest.

## Recorded smoke run

```powershell
python -u experiments/race_tester/run.py
```

Unreal ran the `ghost_runners_r3` fixture for `drawing_rev_b` revision 3. The player slot was driven by `-SketchWalkProbe`. The ghost replay came from job `bc13ea0addc646198101b477b041df22`, seed 0, run 0. The probe reached the goal in 9.83 s and the ghost's recorded finish was 10.00 s. The run captured 178 frames in 32.1 s of wall time. A human race still needs a separate recording.

[Race capture](artifacts/race_smoke.mp4) · [Offline report](RESULTS.html) · [Measurement](artifacts/race.json) · [Engine log excerpt](artifacts/race_lines.log)
