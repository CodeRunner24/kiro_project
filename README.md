# Sketch World

**We built a monster.** Seven technologies, OpenCV, SAM 3.1, Gemma 4, a versioned scene contract, Unreal Engine 5.8, a PPO playtester and Kiro's MCP agents, stitched into one creature. Feed it a paper sketch and it builds your level in Unreal, walks it, finds where it breaks and helps you fix it. Watch it come alive.

**Draw a map on paper. Get a playable Unreal Engine world. Let a trained RL character tell you where your level is broken.**

Kiroween 2026 · Frankenstein category · MIT license

**[Live site](https://sketch-world-frankenstein.pages.dev/)** · **[Film on YouTube](https://youtu.be/dBamxS_0D0U)** · [Windows build](https://github.com/CodeRunner24/kiro_project/releases/tag/v1.0-kiroween) · [Built with Kiro](docs/KIRO.md) · [Award build guide](docs/AWARD_BUILD.md)

> **Built with Kiro:** 55 Kiro sessions, 6 autonomous workflows, 4,806 agent actions and 935 hook runs ([counts](docs/kiro_usage.json)). 12 specs with requirement IDs (`.kiro/specs/`), 8 steering files (`.kiro/steering/`), 4 agent hooks (`.kiro/hooks/`), the Level Doctor custom agent (`.kiro/agents/level-doctor.md`) and two MCP servers (`.kiro/settings/mcp.json`): the project's `sketch-world` tools and Unreal Editor's own MCP server. Kiro's session logs record 55 sessions, 4,806 agent tool calls and 935 hook runs ([docs/kiro_usage.json](docs/kiro_usage.json)).

The [award build guide](docs/AWARD_BUILD.md) covers the standalone Win64 player and the measured Studio route-repair workflow.

![Drawing 3 rendered in Unreal Engine 5.8](experiments/drawing_3/artifacts/unreal/baseline_unreal.png)

## What it does

1. **Draw** a top-down outdoor map: a river (straight or curved), bridge, house, forest, road, rocks, fence, lake, tower, hill, meadow/field/sand areas, windmill, well, campfire, tent and other props, a red route and a size note such as `WORLD: 60 m x 40 m`. Upload a scan or a photo.
2. **Interpret.** SAM 3.1 proposes object masks, local Gemma 4 (via Ollama) checks each mask against the legend and reads the size note, then SAM refines every accepted object from a box prompt. Classic computer vision measures the final geometry in meters: curved rivers become a centerline polyline with a width, forests and lakes become outline polygons. Gemma never writes a final coordinate.
3. **Choose and confirm.** On the Studio's "Bring to life" step the monster asks about what it is unsure of (for example "green area without drawn trees: forest, meadow or lawn?"); you confirm, change the type or delete it. In the Lab notes you pick the look per type from cards (a green area: lawn, flower meadow, dry grass or autumn). Your choices are stored as user overrides.
4. **Build.** The validated scene JSON becomes real Unreal C++ actors with collision, stable IDs and CC0 Kenney models. Set the start on the sketch and place required checkpoints and collectibles. Show the world in the open Unreal Editor, play it yourself, or export the scene for the standalone Win64 player.
5. **Playtest.** A learned PPO tester and a hand-written reference drive Unreal `CharacterMovement` along the route from ten seeded starts per controller. The report records falls, focused rock stalls, bridge crossings, checkpoint triggers and pickups. Preview a route repair and rerun the same starts after approval.
6. **Revise.** Upload the next drawing or preview supported Unreal editor transforms. Studio matches redraw objects to the previous revision, shows ambiguous matches and asks which values to keep when edits conflict. Undo creates a new revision.
7. **Let Kiro fix it.** The `sketch-world` MCP server gives the Kiro agent the same world: it can inspect the scene, preview and apply patches, run real playtests and sync the world into the Unreal Editor through Unreal's own MCP server.

The award preview follows a village market through drawing, engine build, editing and retest. A second case shows both controllers stalling at a rock, moving the rock through a versioned patch, and completing the same seeded tests. The latest Kiro IDE approval recording is pending. [Measured results](docs/AWARD_BUILD.md)

## Why

Level designers and hobby game makers think in sketches, but turning a sketch into a level and checking that a character can actually traverse it takes hours of manual blocking and play. Sketch World keeps the sketch as the source of truth and uses a learned tester instead of a person running around the map after every change.

## The chimera

| Part | Technology | Role |
|---|---|---|
| Eyes | OpenCV | Exact geometry in meters: masks, skeletons, angles, red route |
| Brain | SAM 3.1 (local, GPU) + Gemma 4 12B (local, Ollama) | Object proposals, legend check, size note, descriptions |
| Spine | Versioned scene contract (JSON, Python mirror + C++ parser) | Stable IDs, user overrides, dependencies, conflicts, undo |
| Heart | Unreal Engine 5.8 C++ | Actors, collision, physics, rendering |
| Legs | Gymnasium + Stable Baselines3 PPO over a local TCP bridge | Learned tester that walks and jumps in real engine physics |
| Arms | Custom MCP server | Kiro agent inspects, patches and playtests the world |
| Face | Reflex web app (Sketch World Studio) | Monster lab in four steps (Draw, Bring to life, Test, Fix), one button at a time; details and the lab notebook of real steps in the Lab notes |
| Bolts | Kiro specs, steering, hooks | How the whole thing was built and kept honest |

![Architecture](docs/frankenstein_en.png)

## Measured results

Repository checks on 30 Nov 2026 passed with 122 scenes (25 tracked fixtures and 97 Studio runtime scenes), 0 scene problems and 192 Python tests across 9 folders (`python scripts/kiro_checks.py`).

Every number below is one recorded run unless a count is given. Inputs are code-drawn test maps and one synthetic phone-style photo; tests on real hand drawings and phone photos are in progress.

**Geometry from a drawing** (drawing 2, mean IoU against the known shapes, one run each):

| Method | Mean IoU |
|---|---|
| Gemma boxes, first prompt | 0.53 |
| Gemma, grid + structured output | 0.67 |
| CV only | 0.83 |
| Hybrid SAM 3.1 → Gemma check → SAM box query | **0.95** |

**RL tester** (held-out worlds written and hashed before training, one deterministic run per world and controller):

| Held-out set | PPO + jump, no demos | BC + PPO | Hand-written reference (not RL) |
|---|---|---|---|
| 10 normal bridges | 10/10 | 10/10 | 10/10 |
| 15 bridges with 1.0–2.4 m gaps | 5/15 | **15/15** | 15/15 |
| 5 wide gaps 3.6–5.0 m | 0/5 | 0/5 | 0/5 |

PPO alone never learned to jump. Behaviour cloning from 240 demonstrations of the reference controller followed by PPO fine-tuning reached 15/15 on the gaps, matching the reference. Details: [`experiments/rl_worlds/README.md`](experiments/rl_worlds/README.md).

**Revision loop through MCP** (Kiro agent session, one run per controller per scene): river 12 → 22 m, both controllers fell at x ≈ 40.7 m; bridge 18 → 28 m, both crossed terrain → bridge → terrain; the manual house material survived. Evidence: [`experiments/mcp_bridge_loop/artifacts/kiro_agent_session/`](experiments/mcp_bridge_loop/artifacts/kiro_agent_session/).

**Drawing intelligence v3** (code-drawn S-curve drawing with known truth, 60 m x 40 m, one run each; [`experiments/drawing_v3/`](experiments/drawing_v3/README.md)):

| Measure | CV (0.50 s) | Hybrid SAM 3.1 + Gemma (57.0 s) |
|---|---|---|
| Curved river centerline, mean / max error | 0.125 / 0.358 m | 0.13 / 0.33 m |
| River width (true 6 m) | 6.00 m | 5.94 m |
| Concave forest outline IoU | 0.912 | 0.044 (mask covered the paper around the forest) |
| Kidney lake outline IoU | 0.887 | 0.596 |
| Identity across revision a → b (river widened 6 → 9 m, one house moved 1.5 m) | 7/7 correct, 0 ambiguous, 0 adds/deletes | — |
| Unreal playtest r1 / r2 (ppo and hand-written reactive, NullRHI, seed 0; 18.0 s / 15.1 s wall) | both 15/15 and bridge crossed in r1 and r2 | — |

**Rendered RL videos** (same frozen policy, seed 0): [drawing 3 success](experiments/rl_video/artifacts/drawing3_ppo/drawing3_ppo.mp4), [wider river: fall](experiments/rl_video/artifacts/revb_r2_wide_river/revb_r2_wide_river.mp4), [longer bridge: success](experiments/rl_video/artifacts/revb_r3_bridge_fixed/revb_r3_bridge_fixed.mp4).

**Playable level and world look** ([`experiments/playable_level/`](experiments/playable_level/README.md)): the drawn red route becomes a start pad, checkpoints every 8 m and a goal; the engine logged `SketchGoal reached 15.17 s` in a real drawing_3 playtest. Water fills the river gap, a 200 m ground ring removes the void, CC0 dressing and house details were added, all without collision: the drawing_3 playtest (one deterministic run, ~15 s wall) gave the same result as before, ppo and the hand-written reference both success in 14.933 s simulated over terrain → bridge → terrain. The RL tester is now an animated Kenney mini-character in recordings ([wide river: fall](experiments/rl_video_character/artifacts/revb_r2_wide_river/revb_r2_wide_river.mp4), [fixed bridge: success](experiments/rl_video_character/artifacts/revb_r3_bridge_fixed/revb_r3_bridge_fixed.mp4); same results as headless).

**Look variants and new drawable types** ([`experiments/variants/`](experiments/variants/README.md), hand-written fixtures): meadow, field and sand regions; windmill, watermill, well, campfire, tent, lamp and stall props; per-type `variant` (e.g. a green area: lawn, flower meadow, dry grass or autumn). Unreal automation tests 7/7. drawing_3 with look-only variants: same playtest result (one deterministic run, 15.1 s wall).

**Live Unreal Editor sync** ([`experiments/editor_live/`](experiments/editor_live/README.md), one run, world from the code-drawn drawing v3 a, 60 m x 40 m): our MCP server drives Unreal Editor's own MCP server. Sync r1 created 8 actors in the open level, and the labels read back with `find_actors` matched the 8 entity ids (3.44 s). After the a → b revision (river 6 → 9 m, one house moved), sync r2 updated 3 (river, house, and the terrain whose banks follow the river) and left 5 unchanged; all 8 actors kept their names (3.49 s). Viewport captures come from the engine. Play In Editor started and played the synced world. A house material changed in the editor was pulled back as a manual edit (`pull_editor_edits`) and was still `M_Stone` in the editor after the next drawing revision (one run).

**Jump-capable tester and multi-run playtest report** ([`experiments/rl_product_jump/`](experiments/rl_product_jump/README.md), [`experiments/playtest_report_v2/`](experiments/playtest_report_v2/README.md)): playtests accept `ppo_jump` (learned BC+PPO policy that can jump), `reactive_jump` (hand-written reference with a jump rule, not RL) and `both_jump`; `both` still means ppo + reactive. One deterministic run each on 4 drawing worlds: ppo and ppo_jump both succeeded everywhere, so Studio now uses `both_jump`. `run_playtest(runs=10, seed=0)` runs each controller from 10 starts (the route start plus 9 seeded starts within 0.5 m) and reports "k/N runs, seed s", sim-time median/min/max and fall points. Measured (10 runs per controller, seed 0, 63.3 s wall for 4 jobs): drawing_3 10/10 for both jump controllers; drawing_rev_b r2 (too-short bridge) ppo_jump 6/10 and reactive_jump 5/10 by jumping the missing ends, while the walking ppo and reactive were 0/10 and fell at the west bank; after the bridge fix (r3) 10/10; gap_bridge (1.6 m gap, code-written fixture) jump controllers 10/10, walking ppo 5/10, reactive 7/10. Optional "train on this level" (MCP `train_on_level`, then `run_playtest(controller="both_level")`): fine-tuning a copy of the jump policy on drawing_rev_b r2 for 65,536 steps (~155 s) raised it from 6/10 to 9/10 on the same 10 starts (seed 0), in two separate trainings. Those starts were seen before training, so the shipped level copy was then run on a new start seed ([`experiments/level_fresh_seed/`](experiments/level_fresh_seed/README.md), 10 runs, seed 1, 15.1 s; 9 new starts plus the unjittered route start that seed 0 also used): frozen ppo_jump 9/10, level copy 9/10, so the gain did not reproduce there. That is trained and tested on the same world, not generalization; the frozen policy file is never changed.

**One-screen Studio with choices and confirmations** ([`apps/studio/README.md`](apps/studio/README.md), `apps/studio/validation/ui4_result.json`): real Chromium walk-through at 1600 × 1000 (one run, 15/15 checks, no page errors, 87.3 s): drawing v3 a → CV → the flagged forest confirmed → terrain look "autumn" picked before the build and forest look "pine" after it → the Unreal render scene carried both looks → playtest r1 (both_jump, 10 runs, seed 0): PPO 10/10, reference 10/10 → live editor sync verified (0 missing, 0 extra) → revision with drawing v3 b: no ambiguous matches, both choices listed as kept → playtest r2: 10/10 and 10/10. The older Studio walk-throughs still pass after switching to TR (one run each). The R-28 light "Frankenstein lab" look was measured with `apps/studio/validate_ui5.py` (the same walk-through plus layout and WCAG AA contrast checks in EN and TR, one run each, before/after in `apps/studio/validation/r28_*_20261119/`): page height after the first playtest 2,437 → 1,923 px, the World panel starts at 738 px instead of 1,458 px, the playtest table no longer cuts the "jumps" column, and 0 text elements fall below AA (before: 4 of 191 after revision r2); 30/30 checks, no page errors. The user then rejected that look as not Frankenstein-like and too complicated, so R-29 replaced it with a "monster lab" (mix of three mockup concepts chosen by the user, [`docs/design/ui_concepts_r29/`](docs/design/ui_concepts_r29/README.md)): a light tiled lab wall, four step bulbs on a copper pipe (Draw, Bring to life, Test, Fix), a big monster whose body parts are the technologies above and light up by status (grey not run, green done, yellow running, red when the last test failed), one screen and one primary button at a time, the plain result in the monster's speech bubble, a crossing meter with one k/N line for the learned tester (PPO) and one for the hand-written reference (not RL), and every advanced control and detail in a closed "Lab notes" expander. `apps/studio/validate_ui6.py` (EN and TR, one run, 20 Nov 2026, 177.0 s, `apps/studio/validation/r29_after_20261120/`): 34/34 checks, no page errors, every screen 1000 px high at 1600 × 1000, 0 text elements below AA; it includes the fall → fix → re-test loop on drawing 2 → 2-B (code-drawn): r2 ppo_jump 0/10 and reactive_jump 0/10, the Studio's fix lengthened `bridge_1` from 13.5 to 23.5 m, r3 10/10 and 10/10 (both_jump, 10 runs per controller, seed 0). The Studio computes and applies that fix itself; it does not run the Kiro agent.

**Bridges no longer look too short** (R-20, [`experiments/bridge_length_r20/`](experiments/bridge_length_r20/README.md), report [`RESULTS.html`](experiments/bridge_length_r20/RESULTS.html)): measured per step on 12 code-drawn drawings, 2 recorded hybrid outputs and 22 fixtures (one run each, 0.05 m sampling, 29 bridges whose truth reaches both banks). The Unreal build shortened bridges visually, not physically: collision matched the scene length, but over land the deck top was coplanar with the terrain and under the river's sand strips, so 29/29 bridges showed no deck over land (visible length median 6.8 m shorter than collision). Extraction lost more than 0.25 m on 1/29 (drawing 3, −0.388 m). Fix: a NoCollision visual deck top 3 cm above the terrain (collision unchanged, automation test `SketchWorld.MVP.BridgeDeckEnds`); after it 29/29 bridges are visible over land at both ends. Short drawn bridges are flagged `bridge_end_short_of_bank` and never lengthened silently; the Studio offers "Extend to reach both banks" (proposal = min length to reach both banks + 2 × 1.0 m), stored as a user choice that survives a revision with the same drawing (Chromium `validate_r20.py`, 12/12). Real playtests (both_jump, 10 runs, seed 0): drawing_3, drawing_v3_a and gap_bridge 10/10 for both controllers before and after; drawing 2-B as drawn 0/10 before and after; drawing 2-B with the extend proposal accepted by `measure.py` on the user's behalf (scripted acceptance, no person chose it) ppo_jump 10/10, reactive_jump (hand-written reference, not RL) 10/10.

Full reports with embedded images (Turkish, open offline): overnight work [`experiments/report_v3/RAPOR.html`](experiments/report_v3/RAPOR.html) (includes the hash check that every experiment folder from before this work is unchanged, [`hash_check.json`](experiments/report_v3/hash_check.json)); earlier work [`experiments/report_drawing_2/RAPOR.html`](experiments/report_drawing_2/RAPOR.html).

## Recent features

- **Paper to world.** `python -u experiments/paper_to_world/run.py --code-drawn` reproduces the paired example. The placed tree survives Drawing 2 → 2-B in the effective scene and Unreal render fixture. The code-drawn run and instructions for real photos are in the [paper-to-world report](experiments/paper_to_world/README.md).
- **Ghost runners and training replay.** Unreal renders recorded PPO trajectories. On Drawing 2-B with seed 0, the replay jobs show 6/10 successes before the fix (`db7f9b5d`) and 10/10 after (`bc13ea0a`). The separate time-lapse compares checkpoints on one gap-bridge fixture. [Ghost runners](experiments/ghost_runners/README.md) · [Training time-lapse](experiments/training_timelapse/README.md)
- **Kiroween theme.** A drawn moon sets night lighting. The haunted variant adds crooked pines and graveyard props. [Day, night and haunted results](experiments/kiroween_theme/README.md)
- **Race the tester.** Playtest the current revision in Studio and use **Race the tester**. In the Unreal smoke run, the scripted player finished in 9.83 s beside the 10.00 s recorded PPO ghost from job `bc13ea0addc646198101b477b041df22`, seed 0, run 0. [Race report](experiments/race_tester/README.md)
- **Bridge repair through MCP.** Codex previewed and applied the user's approved patch to Drawing 2-B. PPO went from 6/10 to 10/10 and the hand-written reference from 5/10 to 10/10, both on seed 0. The Kiro custom-agent recording is ready to run separately. [Codex MCP evidence](experiments/kiro_level_doctor/README.md) · [Kiro recording steps](docs/LEVEL_DOCTOR_SESSION.md)
- **Demo film.** Under three minutes: the bridge fall and repair, five sketches toured in Unreal with a moving camera, a redraw that keeps a hand-placed house, a broken delivery route fixed through Kiro's Level Doctor, and the real `.kiro` files. Original synthesized gothic score. [Shot list](docs/DEMO_SCRIPT.md) · [Edit script](experiments/frankenstein_film/cut_film_v2.py)
- **Repeatable playtests.** Studio exports the tested scene, seed, route and policy fingerprints. The local CLI reruns that exact snapshot in Unreal and can compare it against an earlier export. [Studio export and replay commands](apps/studio/README.md)

## Prior work

Sketch2Scene by Xu et al. uses sketch-guided diffusion to generate an isometric reference, estimates terrain and objects, and builds an interactive scene in a game engine. Sketch World focuses on the editing and testing loop: it preserves manual changes across drawing revisions, runs a learned tester in Unreal physics, and exposes versioned patch previews through MCP. [Sketch2Scene, arXiv 2408.04567](https://arxiv.org/html/2408.04567v2)

## How Kiro was used

See [`docs/KIRO.md`](docs/KIRO.md). The project has 12 specs with requirement IDs R-01…R-35, 8 steering files, 4 hooks, one Level Doctor custom agent and two MCP servers. The overnight Kiro workflow built R-12…R-19 from a written plan. A later Kiro workflow implemented R-30…R-33, and Codex finished R-33 verification and packaging after the workflow paused.

## Try it

There are two ways to see Sketch World.

**1. Recorded demo in the browser (no Unreal, GPU, SAM or Ollama needed).** The [static demo](demo/) has 16 steps under Draw, Bring to life, Test and Fix. It includes the drawing gallery, Kiroween renders, ghost replays, the recorded race and side-by-side results from the user-approved Codex MCP retest. Lab notes link the run IDs, dates and source files behind the displayed measurements.

- Public URL: **https://sketch-world-frankenstein.pages.dev/** (Cloudflare Pages). The same page also embeds this 16-step walkthrough under "Step through the lab". Build and check it locally with `python -u demo/build_site.py` and `python -u demo/validate_site.py`.
- Local: build and open it with Python only:

  ```powershell
  python demo/build_demo.py --out demo/_site    # copies git-tracked artifacts, resolves every value, writes data.json
  python -m http.server 8790 -d demo/_site       # then open http://127.0.0.1:8790/
  ```

  `python demo/validate_demo.py` checks it in a fresh headless Chromium session under the Pages sub-path (`/kiro_project/`) and writes screenshots and `validate_result.json` to [`demo/validation/`](demo/validation/).

**2. Live Studio.** The live workflow was tested on Windows 11 with Unreal Engine 5.8.4, Visual Studio 2022 C++ and an RTX 5070 Ti. Follow [Run it](#run-it) below. The Fast CV and Unreal replay path uses the shipped policies. Gemma (Ollama) and SAM 3.1 are optional for hybrid interpretation.

## Run it

Tested on Windows 11, RTX 5070 Ti 16 GB, Python 3.11, Unreal Engine 5.8.4, Visual Studio 2022 C++.

```powershell
# Set this to your Unreal installation directory (the one containing Engine).
$env:SKETCHWORLD_ENGINE_ROOT = 'D:\epic\UE_5.8'
python -m venv apps/studio/.venv
$studioPython = (Resolve-Path apps/studio/.venv/Scripts/python.exe).Path
& $studioPython -m pip install -r requirements.txt -r apps/world_mcp/requirements.txt -r apps/route_lab/requirements.txt -r apps/studio/requirements.txt
& $studioPython scripts/kiro_checks.py
./unreal/SketchWorld/Scripts/mvp.ps1 -Action Build
./unreal/SketchWorld/Scripts/mvp.ps1 -Action Test
./apps/studio/start.ps1 -PythonExe $studioPython     # http://localhost:3017
```

The engine setting applies to the Unreal build script, Studio and terminal replay. If port 3017 is in use, pass `-Port 3018`. To validate the browser demo with Playwright, install it in the same environment and run `& $studioPython -m playwright install chromium` before `& $studioPython demo/validate_demo.py`. [Studio export and replay commands](apps/studio/README.md)

Optional pieces:

- **Gemma:** install [Ollama](https://ollama.com) and `ollama pull gemma4:12b`. Needed for the size note and the hybrid check.
- **SAM 3.1:** gated weights from Hugging Face (`facebook/sam3.1`); setup notes in [`.kiro/specs/sam31-segmentation/`](.kiro/specs/sam31-segmentation/). Without it, use the Studio's CV-only interpretation mode.
- **MCP in Kiro:** [`.kiro/settings/mcp.json`](.kiro/settings/mcp.json) registers `apps/world_mcp/server.py`; see [`apps/world_mcp/README.md`](apps/world_mcp/README.md).

## Repository map

| Path | Contents |
|---|---|
| `apps/studio/` | Sketch World Studio (Reflex): drawing → world → Unreal → RL → revision |
| `apps/sketch_to_world/` | Drawing interpretation: CV, hybrid SAM + Gemma, schema v2 |
| `apps/world_mcp/` | MCP server: versioned world store and real playtests |
| `apps/route_lab/` | Draw or upload a red route, run it in Unreal, replay |
| `demo/` | Recorded browser demo (R-27): manifest, stdlib builder, static site sources, Chromium validation; deployed by `.github/workflows/pages.yml` |
| `unreal/SketchWorld/` | UE 5.8 C++ project: scene parser, actors, `SketchRLComponent` |
| `experiments/` | One folder per experiment with script, README, report and raw artifacts |
| `.kiro/` | Specs, steering, hooks, MCP config |
| `todos/sketch_world_todo.md` | Living plan (Turkish) with checked items and limits |

## Known limits

- The evaluation includes code-drawn fixtures, ImageGen maps, and a simulated phone photo. Physical hand drawings and camera photos remain unmeasured. In hybrid Studio, brown ink can constrain broad road masks, and orange triangular tents with dark entrances can be recovered as proposals. Other palettes, symbol shapes and the crescent moon in the new camp drawing remain limited. [Measured examples](docs/AWARD_BUILD.md#verified-examples)
- The learned tester matches the hand-written reference on the held-out gap fixtures. In an exploratory seed 97 pilot with only the goal, PPO finished 0/5 in both worlds. The reference finished 5/5 in the market and 0/5 in the camp. [Controller comparison](docs/AWARD_BUILD.md#verified-examples)
- The Level Doctor custom agent has not yet been run in a Kiro IDE chat session with the new tools. The overnight workflow agent first could not reach them (old `sketch-world` server process; a scripted MCP client exercised them, labelled as such); after the user reconnected the server it called `sync_to_editor`, `capture_editor_view` and `run_playtest` itself ([`experiments/kiro_mcp_session/`](experiments/kiro_mcp_session/README.md), one run each), but that IDE tool list still lacked `train_on_level` and `run_playtest(runs, seed)`.
- The richer legend vocabulary has low precision on its code-drawn test (41 of 53 predictions unmatched), and the hybrid path is weak on flat-colour forests and lakes (forest IoU 0.044 in drawing v3).
- "Train on this level" has no measured gain outside the starts that motivated it: on drawing_rev_b r2, seed 0 gave 6/10 → 9/10, seed 1 (9 new starts plus the route start that seed 0 also used) gave 9/10 for both the frozen and the fine-tuned policy (10 runs each). Both seeds draw starts from the same 0.5 m disc the fine-tune trained on.
- Playtest k/N holds for one world, one route and 10 seeded starts; runs differ only by a start within 0.5 m (start yaw is not varied: the engine reset has no yaw, and controller inputs are in world axes). It is not a general success rate.
- Rivers can curve (schema 3 `path_m`), but the centerline must be monotonic in y and the width is one constant (median); Unreal builds the banks as stepped slices. One river per map. A revision that turns a river straight ↔ curved (or adds/removes an outline) is applied with `update.set`/`update.unset`, raises the world to schema 3 and flags the match `shape_change`; the Studio lists it and keeps "Apply patch" disabled until the user ticks the check box; this is unit-tested on hand-written scenes, not yet on a real redrawn river.
- Forest and lake outlines have at most 64 points; a region that its bbox ellipse already fits (IoU ≥ 0.9) keeps the ellipse.
- House height defaults to 3 m. A written note such as "H 6 m" can be read by Gemma and parsed by code, but in its one test run the model's box was 3.35 m off and no house got the suggestion.
- The new region/prop types and `variant` are in the contract, Unreal and the Studio choice cards, but CV/hybrid extraction does not emit the new types into scenes yet (legend matches stay proposals).
- Studio can scan an optional ink legend for a cyan start circle, a violet checkpoint square and a gold collectible diamond. The user confirms the suggested marks. Broader symbol recognition remains open.
- Bridge length (R-20) is measured on synthetic inputs only, one run each; route markers (NoCollision) still cover up to 0.5 m of some decks, and a road drawn onto the bank can cover an extended deck end (1.8 m on drawing 2-B). The "extend" choice was playtested on one scene and one seed.
- Curved river and outline lake edges are stepped slices; sand bank strips cover the steps on camera, they do not remove them.
- The Unreal Editor level is shared by the Studio, experiments and Kiro. `capture_editor_view` compares the builder's last synced document with the world and returns `editor_check.shows_world` plus a warning when they differ; it does not refuse the capture.
- Live editor sync needs the SketchWorld editor open. The project registers its own toolset (`unreal/SketchWorld/Content/Python`). Studio previews supported point-entity location, yaw and size edits and imports catalog body materials. Export writes a portable scene JSON for the player. Generated actors remain transient in the editor level.
- With rendering on, UE 5.8.4 hit a RenderGraph assertion in 2 of 10 recorded runs (cause unknown); the recorder retries the same run. Headless playtests are not affected by this.

## Third-party components

Third-party components keep their own licenses. SAM 3.1 and Gemma model weights and Unreal Engine are distributed separately from this repository.

Unreal Engine 5.8 (Epic EULA, not included) · SAM 3.1 (Meta, SAM License; weights not included) · Gemma 4 (Gemma Terms of Use; pulled through Ollama) · Kenney 3D models (CC0) · Stable Baselines3, Gymnasium (MIT) · OpenCV, Reflex (Apache-2.0) · Flask (BSD-3-Clause).

---

Türkçe plan ve ayrıntılı deney kayıtları: [`todos/sketch_world_todo.md`](todos/sketch_world_todo.md).
