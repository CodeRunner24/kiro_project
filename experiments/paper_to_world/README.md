# R-30 paper to world

One command takes two drawings of the same map (v1, then the revised v2) to tested Unreal worlds and checks that a tree placed by hand survives the revision.

```
python -u experiments/paper_to_world/run.py --code-drawn   # committed code-drawn pairs
python -u experiments/paper_to_world/run.py --inbox        # your paper photos, see inbox/README.md
python experiments/paper_to_world/make_report.py           # RESULTS.html
```

Per pair (Studio backend `apps/studio/pipeline.py`, Fast CV): v1 → world r1 → `WorldStore.place_entity` tree (`source: manual_add`) → real Unreal playtest → Unreal render r1 → v2 → revision diff + apply → tree checked in the effective scene, absent from the base revision, present in the render fixture → playtest → render r2. `--inbox` with no photos or no `world_m` stops with instructions; the world size is never guessed.

## Results (21 Nov 2026, one run set per pair, `artifacts/run_terminal.log`, total 224 s)

Inputs are **code-drawn, not a hand drawing or photo**. Playtests: both_jump = ppo_jump (learned BC+PPO) and reactive_jump (hand-written reference, not RL), 10 runs per controller, seed 0, 0.5 m start jitter. k/N holds for that world and route only.

| pair | inputs | world | tree (placed by the script on the user's behalf, next to house_1) | r1 playtest | revision | r2 playtest | tree survived |
|---|---|---|---|---|---|---|---|
| drawing_2 | `report_drawing_2/artifacts/drawing.png` → `drawing_b.png` (wider river) | 60 × 40 m | `placed_forest_1` [58.24, 21.28] | job `d729879e` ppo_jump 10/10, reactive_jump 10/10 (63.1 s) | 1 op, applied → r2 | job `a912a8c7` ppo_jump 0/10, reactive_jump 0/10 (15.0 s) | true |
| drawing_v3 | `drawing_v3/artifacts/drawing_v3_a.png` → `drawing_v3_b.png` | 60 × 40 m | `placed_forest_1` [54.03, 13.06] | job `5c23a872` 10/10, 10/10 (18.1 s) | 2 ops, applied → r2 | job `b7140d71` 10/10, 10/10 (18.1 s) | true |

The drawing_2 r2 falls are expected from the drawing: 2-B widens the river and keeps the drawn bridge, which then is too short (the same 0/10 as the R-29 Studio run of 2-B r2). The fix (R-20 "extend the bridge") is not part of this experiment.

## Limits

- Code-drawn inputs only; no real paper photo has been measured (U1 in `inbox/README.md`).
- One run set per pair on one machine; renders are single captures.
- The tree is circled on the top-down overlays; in the Unreal perspective renders it is visible next to the first house but not marked.
- The tree point was chosen by a fixed rule in `run.py` (`TREE_RULE`), not by a person.
