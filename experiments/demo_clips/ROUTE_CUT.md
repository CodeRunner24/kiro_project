# Sketch World · The Route Cut

[Watch the QHD60 cut](artifacts/cinematic/sketch-world-route-cut-1440p60.mp4) · [Player and chapters](artifacts/cinematic/index.html) · [Contact sheet](artifacts/cinematic/contact-sheet.png) · [Source manifest](artifacts/cinematic/route-cut.json)

The edit starts with the drawing and follows the route through the first crossing, bridge revision and rerun. The two chase-camera takes use a frozen PPO policy and the drawn start at seed 0. The results screen comes from an earlier headless Unreal batch with ten matched starts per controller. The replay screen shows the command from a separate recorded Studio export.

The new takes are rendered pixel-for-pixel at 2560 × 1440 and 60 simulation ticks per second in the borderless ASUS window. Unreal saves one frame per tick. The recording window advances at the speed at which frames are captured and saved. FFmpeg delivers both the takes and this cut at 60 fps using NVIDIA NVENC.

## Rebuild the alternate edit

```powershell
python -u experiments/demo_clips/make_route_cut.py
```

To repeat these takes, build the Unreal project, then set the capture settings for the verified ASUS secondary monitor on this machine. The recorder checks the monitor's hardware vendor and the window's physical client rectangle before starting the run.

```powershell
$env:RL_VIDEO_ASUS = '\\.\DISPLAY2'
$env:RL_VIDEO_SIZE = '2560x1440'
$env:RL_VIDEO_FPS = '60'
foreach ($revision in 2, 3) {
    $label = "bridge-$revision"
    $env:RL_VIDEO_OUT = Join-Path (Get-Location) "experiments/demo_clips/artifacts/cinematic/captures/$label"
    python -u experiments/rl_video/record.py drawing_rev_b $label ppo $revision
    if ($LASTEXITCODE -ne 0) { break }
}
```
