# Sketch World award build

The award work lives in the isolated `award-next` checkout. Studio edits the drawing and the scene. The Windows player opens an exported scene without the editor or the Python runtime.

## Open the local test build

Extract `runtime/award-evidence/SketchWorld-Win64-Test.zip`, then run `Windows/Play-Sketch-World.cmd`. The menu opens the village market, the checkpoint and collectible challenge, the night camp, or the scene exported after editor changes. Use WASD to move and Space to jump. The packaged market reuses saved hybrid masks of an ImageGen drawing, the start corrected in Studio, and the village market kit. Its scene JSON passed the Unreal playtest with both controllers at 10/10, seed 0.

The final ZIP was extracted to a clean folder on the development machine. All four scenes loaded in a fresh standalone process, with no Editor or Python process used by the launch. A separately built market player also produced a rendered camera capture. Setup on another PC and reviewer access still require verification.

## Rebuild

1. Build the Editor target and run Studio as described in the [project README](../README.md). In this checkout, the Unreal Editor MCP endpoint is port 8021.
2. Build a Win64 Development player with Unreal Automation Tool `BuildCookRun`, supplying `-build -cook -stage -pak -archive -platform=Win64 -clientconfig=Development`. Run it on a clean staging copy of `unreal/SketchWorld` with explicitly selected JSON inputs in `Content/Scenes`. The packaging configuration includes the folder as loose scene data.
3. Use `SketchWorld.exe -SketchBaseline=award_market.json` to open that specific scene. In unattended checks, use the executable under `SketchWorld/Binaries/Win64` with `-NullRHI -unattended` and inspect the log for the scene filename and applied revision.

Local verification is in `runtime/award-evidence`, including the browser report, player launch log and packaging output. The first packaging attempt compiled the game but lacked the Editor receipt for cooking. Cooking and staging succeeded once the same isolated Editor receipt and executable were supplied.

## Verified examples

| Workflow | Result |
| --- | --- |
| Repair a blocked dry route through MCP | The measured rock relocation moved both frozen test controllers from 0/10 to 10/10 with the same twenty sampled starts and policy. A separate check verified undo. |
| Repair a blocked dry route in Studio | Chromium opened the map preview after a real engine stall, applied the relocation, and retested. Both controllers went from 0/10 to 10/10. Undo restored the original route and entities. |
| Move the start on an unfamiliar market drawing | Chromium saved the first point at 2.491 m from the left edge, with all later points unchanged. The world built in 7.82 seconds and both Unreal controllers scored 10/10 at seed 0. |
| Correct what a symbol means | Chromium changed `house_1` to `well_1` at the same coordinates and then applied the village market kit. The immediate browser interaction and unique-match redraw logic have separate verification. |
| Interpret a new creek camp | The local hybrid path completed in 94.55 seconds with validated structured output and five visible stages. It still missed some tent symbols and overproduced road fragments. |
| Author gameplay on the sketch | Place or move marks in Studio. The optional pen scan recognises a cyan start circle, a violet checkpoint square and a gold collectible diamond. Confirm each proposed mark. An automated browser and engine run measured one correct checkpoint and one pickup in every one of 20 trials. |
| Save Unreal editor changes | Preview a point entity's position, yaw and size before saving it to a new Studio revision. Reject stale previews and resolve conflicts explicitly. Export a rebased scene file for the packaged player. |
| Compare optional controller modes | With only the final destination, PPO finished 0/5 in both captured worlds. The reference finished 5/5 in the market and 0/5 in the camp. Full-route runs finished 5/5 for both controllers in each scene at the same starts. |

The models, engine assets, and project code retain the licenses listed in [ASSETS.md](ASSETS.md). The bundled player is for evaluation of the exported scenes.
