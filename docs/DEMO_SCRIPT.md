# Sketch World demo film

**[Watch on YouTube](https://youtu.be/dBamxS_0D0U)** · **124 s**, 1920 × 1080, 60 fps, English voice-over, original gothic score. [Download from the v1.0-kiroween release](https://github.com/CodeRunner24/kiro_project/releases/tag/v1.0-kiroween). Rebuild with `python -u experiments/frankenstein_film/cut_film_v3.py`; the shot and narration manifest `film-v3.json` is written next to the film.

| Section starts | Voice-over |
|---|---|
| 0:00.0 | This bridge was drawn on paper. Unreal built it, and our tester fell in. |
| 0:07.0 | Lengthen the bridge, run the same test, and it crosses. |
| 0:14.8 | This is Sketch World. Draw a level on paper, and we stitch it to life. |
| 0:21.0 | Computer vision measures the ink. SAM and Gemma read what you meant. |
| 0:27.8 | Every house, stall, well and bridge you draw becomes a real Unreal actor, and a learned tester walks your route through them. |
| 0:39.0 | A night camp, with its tents, campfire and river crossing. |
| 0:47.8 | A winding river, and the bridge that has to reach both banks. |
| 1:03.2 | Even a quick marker sketch: three houses, two stalls and a well. |
| 1:12.0 | Move a house by hand, then redraw the map. Sketch World keeps your edit. |
| 1:27.2 | But a redraw can break a rule. The delivery route now misses the checkpoint by the well. |
| 1:33.0 | Kiro's Level Doctor runs the playtest in Unreal, previews the smallest fix, and asks you before it changes anything. |
| 1:41.2 | Tested again in Unreal. Same starts, same seed, and the delivery route passes. |
| 1:48.4 | Built with Kiro. Specs for every requirement, steering for the scene contract, hooks that test every save, and MCP tools that drive the engine. |
| 1:59.4 | Sketch World. Draw it. Break it. Fix it. It's alive. |

## How it is made

- **Unreal takes.** `record_world_tour.py` renders every world and the bridge hook in the main Unreal project at 1080p60. Camera plans are generated from each scene: a drone reveal on a Catmull-Rom path, a chase camera that turns with the tester, orbits around drawn landmarks with a slow zoom, and a low hero shot. The frozen PPO tester walks the drawn route during every take. `record_unreal.py` re-records the redraw story (house kept across drawings) the same way.
- **The world look.** `SketchWorldBuilder::BuildBackdrop` adds a tree line and far hills outside the playable map, and `ApplyCinematicLook` adds haze, bloom, vignette and a brighter moonlit night. Everything added is NoCollision, so playtest results do not change.
- **Voice-over.** `narration.py` synthesizes the English lines locally with Kokoro (Apache-2.0, voice `bm_george`). The score ducks about 9 dB under the voice.
- **Music.** `gothic_score.py`, synthesized with numpy: organ, cello, theremin, heartbeat, thunder.
- **Honesty notes.** The bridge hook is code-drawn Drawing 2-B, revisions 2 and 3, frozen PPO policy, seed 0 (PPO crossed 6/10 starts before the repair and 10/10 after). All sketches are synthetic or image-generated. The Level Doctor shot shows the real agent file until the Kiro IDE recording is added with `--kiro-recording PATH --kiro-marks prompt,preview,approval,result` ([guide](KIRO_KAYIT_REHBERI.md)).
