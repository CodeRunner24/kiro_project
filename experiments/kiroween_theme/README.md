# R-32 Kiroween theme (21 Nov 2026)

Question: does a drawn moon turn the world to night and a legend row 'haunted' give the haunted look, in a real Unreal
render, without changing what the tester can cross?

Input: `artifacts/drawing_kiroween.png` = drawing 2 (`experiments/report_drawing_2/artifacts/drawing.png`, read-only) plus a
yellow moon disc and a legend row 'haunted' (`make_drawing.py`). **Code-drawn, not a hand drawing or phone photo.**

Run: `python make_drawing.py`, `python run.py` (stages `cv gemma world render playtest`), `python make_report.py` → `RESULTS.html`.

## Results (one run per stage)

- CV (`artifacts/cv_summary.json`): moon found (bbox [54, 49, 137, 132] px, roundness 0.98) → `time_of_day: night`; 2 houses,
  the moon is not a house; the same 7 entities as drawing 2. 0.58 s.
- Gemma 4 12B, one legend call (`artifacts/gemma/legend.gemma.json` raw, `legend.checked.json` derived): one entry, label
  'haunted' → theme proposal variant haunted (forest, terrain, meadow). 22.0 s. `ollama stop gemma4:12b` afterwards.
- World store r1 (`artifacts/world_summary.json`): night; haunted on `forest_1` and `terrain_1` as `user_choice` overrides,
  applied by `run.py` on the user's behalf after the legend proposal.
- Unreal `-game` perspective renders (`artifacts/renders/`): day, night, night_haunted, each on attempt 1 (~26 s).
  The engine log shows `time_of_day night (1 directional, 1 sky, 1 fog)` for the two night renders.
- Playtests, `both_jump`, 10 runs, seed 0, start jitter 0.5 m:
  - day: job `1fd5b6f881e14ca7a899b9c8beb0f49e`: learned PPO 10/10, hand-written reference (not RL) 10/10.
  - night + haunted: job `9ce6d81a744a4031bca2335c967d9d5a`: learned PPO 10/10, hand-written reference (not RL) 10/10.
  Same k/N: lighting and the haunted look do not change collision (also the Unreal tests `SketchWorld.MVP.TimeOfDay` and
  `SketchWorld.MVP.HauntedVariant`). This world and route only.
- Assets: `artifacts/import_graveyard.json` (7 Graveyard Kit GLBs, sha256 each, CC0; M_Haunted material).

## Limits

- One code-drawn input; no real hand drawing or phone photo measured.
- The night render is dark overall; no exposure tuning.
- The Studio 'Haunted' card shows "no preview" (thumbnails need the open Unreal Editor).
- The moon rule is a roundness test on yellow blobs: a round yellow house would be read as a moon.
