# Drawing → scene → Unreal → RL playtest (18 Nov 2026)

Input: the combined AI-generated test drawing (`experiments/combined_scene_route/`), rectified with its recorded manual corners. Scale 50 × 30 m from the note Gemma read. Gemma's raw objects give descriptions and material suggestions; all geometry is CV.

```powershell
python -u experiments/drawing_to_world/run.py      # writes Content/Scenes/drawing_combined.json + artifacts/
python experiments/drawing_to_world/replot.py <job_id>
```

| Entity | Center (m) | Size (m) | Note |
|---|---|---|---|
| river_1 | 23.8, 15.0 | 6.7 × 30 | straight approximation of a wavy river; max error 1.43 m |
| bridge_1 | 23.78, 17.0 | 11.25 × 2.0 | reaches both banks (2D precheck) |
| house_1 | 44.0, 6.24 | 5.8 × 5.76 × 3 | height = app default |
| forest_1 | 8.0, 7.56 | 12.1 × 11.28 | trees seeded in Unreal |
| road_1 | path 10 pts | width 1.30 | skeleton centerline |
| route | 29 pts, 55.44 m | | red line, left end first |

CV time 0.63 s (single run, before the bridge fix). Playtest in `drawing_world_2` (real Unreal, one run per controller): frozen PPO success, 10.8 s sim, floor terrain → bridge → terrain, mean deviation 0.35 m; reference controller success, 10.93 s, 0.06 m. Real Unreal render: `artifacts/unreal/baseline_unreal.png`.
