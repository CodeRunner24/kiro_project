# Drawing 3: symbol language + legend, 11 object types, CC0 models (19 Nov 2026)

Code-drawn test map (not a human drawing), 80 x 60 m note, legend box bottom-left. New types: rock, lake, tower, fence, hill.
Geometry: hybrid (SAM 3.1 drafts with text prompts; Gemma verifies on the marked map + a contact sheet of enlarged crops, and may use the legend; deterministic rules then drop anything inside the legend box, any road/fence hugging the red route, duplicate masks, and roof masks touching a house).

Result (one run): 1 house, 1 tower, 5 drawn trees (placed where drawn), river, bridge, 3 rocks, lake, hill, road, 3 fence segments, 8-point route. Legend symbols were not turned into objects after the rules were added (earlier runs: legend lake became an object, red route became a road, trees were typed as towers — fixed by contact sheet, legend rule and route rule).
Unreal: CC0 Kenney models (Nature Kit, Castle Kit; `experiments/assets/kenney_manifest.json`, binaries on D:) for trees, rocks, fences, tower; collisions stay simple primitives so RL sensing is unchanged. Playtest (real Unreal, one run each): PPO success 14.9 s, reference success 14.9 s, both crossed terrain → bridge → terrain.
Known gaps: a fence segment is split where the road crosses it; tower model renders white (Castle Kit colormap), hill is a smooth mound.
