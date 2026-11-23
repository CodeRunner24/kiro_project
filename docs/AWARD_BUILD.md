# Sketch World award build

The award work lives in the isolated `award-next` checkout. Studio edits the drawing and the scene. The Windows player opens an exported scene without the editor or the Python runtime.

## Open the local test build

The staged Windows folder is `runtime/player-win64/Windows`. Run `Play-Market-Showcase.cmd` in that folder. Use WASD to move and Space to jump. The showcase reuses saved hybrid masks of an ImageGen drawing, the start corrected in Studio, and the village market kit. The player loads the same JSON scene that passed the Unreal playtest with both controllers at 10/10, seed 0. `Play-Market.cmd` opens the earlier Fast CV version for comparison.

The Windows executable passed an unattended launch smoke test on the development machine and produced a rendered capture of the showcase. Its log records `award_market_hybrid.json`, scene revision 1 at 60 × 40 metres, and 25 created entities. Setup on another PC and reviewer access still require verification.

## Rebuild

1. Build the Editor target and run Studio as described in the [project README](../README.md). In this checkout, the Unreal Editor MCP endpoint is port 8021.
2. Build a Win64 Development player with Unreal Automation Tool `BuildCookRun`, supplying `-build -cook -stage -pak -archive -platform=Win64 -clientconfig=Development`. Run it on a clean staging copy of `unreal/SketchWorld` with explicitly selected JSON inputs in `Content/Scenes`. The packaging configuration includes the folder as loose scene data.
3. Use `SketchWorld.exe -SketchBaseline=award_market.json` to open that specific scene. In unattended checks, use the executable under `SketchWorld/Binaries/Win64` with `-NullRHI -unattended` and inspect the log for the scene filename and applied revision.

Local verification is in `runtime/award-evidence`, including the browser report, player launch log and packaging output. The first packaging attempt compiled the game but lacked the Editor receipt for cooking. Cooking and staging succeeded once the same isolated Editor receipt and executable were supplied.

## Verified examples

| Workflow | Result |
| --- | --- |
| Repair a blocked dry route through MCP | The measured rock relocation moved both frozen test controllers from 0/10 to 10/10 with the same twenty sampled starts and policy. A separate check verified undo. |
| Move the start on an unfamiliar market drawing | Chromium saved the first point at 2.491 m from the left edge, with all later points unchanged. The world built in 7.82 seconds and both Unreal controllers scored 10/10 at seed 0. |
| Correct what a symbol means | Chromium changed `house_1` to `well_1` at the same coordinates and then applied the village market kit. The immediate browser interaction and unique-match redraw logic have separate verification. |
| Interpret a new creek camp | The local hybrid path completed in 94.55 seconds with validated structured output and five visible stages. It still missed some tent symbols and overproduced road fragments. |

The models, engine assets, and project code retain the licenses listed in [ASSETS.md](ASSETS.md). The bundled player is for evaluation of the exported scenes.
