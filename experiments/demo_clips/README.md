# Sketch World demo video

[Watch the video](artifacts/submission_draft.mp4) · [Video and shot list](RESULTS.html) · [Contact sheet](artifacts/contact_sheet.png) · [Source manifest](artifacts/clips.json)

The 68-second cut uses new 1920 × 1080 Unreal captures for the opening and closing. English titles and charts are composed at Full HD. The H.264 delivery is 30 fps with an original stereo instrumental score. Unreal saves 15 unique frames per simulated second for the chase camera. The existing Studio and scripted race clips have lower source resolutions.

The opening shows one recorded PPO run on each revision of Drawing 2-B. The Studio and terminal comparisons use 10 runs per controller and seed 0. The approved Codex MCP comparison is a separate run with its own scene and job IDs. The drawing fixtures and the race player probe are scripted.

## Rebuild the edit

Run from the repository root in an environment with Pillow, NumPy, tqdm and imageio-ffmpeg.

```powershell
python -u experiments/demo_clips/make_feature.py
```

To recapture the opening, build Unreal and set the engine root if required. Keep the existing recorded takes when rebuilding the edit for distribution.

```powershell
$env:RL_VIDEO_SIZE = '1920x1080'
foreach ($revision in 2, 3) {
    $label = "bridge-r$revision"
    $env:RL_VIDEO_OUT = Join-Path (Get-Location) "experiments/demo_clips/artifacts/featured/$label"
    python -u experiments/rl_video/record.py drawing_rev_b $label ppo $revision
    if ($LASTEXITCODE -ne 0) { break }
}
```

`make_clips.py` rebuilds the longer silent archive. [Shot details](../../docs/DEMO_SCRIPT.md)
