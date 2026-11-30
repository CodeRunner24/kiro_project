# Sketch World demo film

**120 s**, 1920 × 1080, 60 fps, original synthesized gothic score. File: `runtime/award-evidence/frankenstein-film/v2/Sketch-World-Its-Alive-v2.mp4` (download from the [v1.0-kiroween release](https://github.com/CodeRunner24/kiro_project/releases/tag/v1.0-kiroween)). Rebuild with `python -u experiments/frankenstein_film/cut_film_v2.py`; the shot manifest `film-v2.json` is written next to the film.

| Time | What appears |
|---|---|
| 0:00.0–0:08.6 | Hook: the tester falls off the drawn bridge, then crosses the repaired one |
| 0:08.6–0:20.6 | "IT'S ALIVE!" title, the paper sketch, Studio reads it, the tester walks the red route |
| 0:20.6–1:06.6 | Five worlds (market, night camp, river, rocky trail, marked course): crane and dolly shots with drawn-vs-built boards |
| 1:06.6–1:23.9 | Redraw: the hand-moved house stays when the second sketch moves a stall |
| 1:23.8–1:45.4 | Break and fix: delivery route 5/5, then 0/5 after the redraw, Level Doctor, 5/5 again, Unreal retest |
| 1:45.4–1:55.6 | Built with Kiro: the real spec, steering, hook and MCP files from .kiro/ |
| 1:55.6–2:00.2 | Close: night camp, SKETCH WORLD, site address |

## Sources and honesty notes

- The bridge fall and crossing are two recorded Unreal takes of code-drawn Drawing 2-B, revisions 2 and 3, with the same frozen PPO policy and seed 0. PPO crossed 6/10 starts before the repair and 10/10 after it.
- The five world tours come from `experiments/frankenstein_film/record_world_tour.py`. The frozen PPO tester walks the drawn route in every tour; camera paths are generated from each scene's landmarks. Night camp shots are brightened for video.
- The drawn-vs-built boards pair a crop of the sketch with an Unreal render of the same landmark (`experiments/world_showcase/showcase.py`).
- All sketches are synthetic or image-generated and are labelled on the site. The redraw and Studio shots come from the first film (`cut_film.py`).
- The Level Doctor shot shows the real agent file. Replace it with the Kiro IDE recording when available: `cut_film_v2.py --kiro-recording PATH --kiro-marks prompt,preview,approval,result` ([guide](KIRO_KAYIT_REHBERI.md)).
- Music: `experiments/frankenstein_film/gothic_score.py`, synthesized with numpy. Fonts: Creepster, Fredoka, Patrick Hand (SIL OFL) and DejaVu Sans Mono.
