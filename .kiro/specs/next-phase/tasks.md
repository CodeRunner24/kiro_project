# Tasks: Next phase

R-20, R-27, R-28 and R-29 have tasks; R-21 … R-26 are planned in `requirements.md` and the todo (the R-23 decision is recorded under R-27).

## R-20 Bridges come out too short

Experiment `experiments/bridge_length_r20/` (README, `RESULTS.html` in Turkish, raw `artifacts/before|after/`). Inputs: 12 code-drawn synthetic drawings (not hand drawings), 2 recorded hybrid outputs (not re-run), 22 tracked fixtures; one measurement run each, 0.05 m sampling; 29 bridges whose truth reaches both banks.

- [x] 1. Measure before any fix, per step (extraction A, scene JSON / 2D precheck B, Unreal build C: collision and rendered top), with the Unreal probe `SketchBridgeProbe` + `SketchWorld.R20.BridgeMeasure` (`mvp.ps1 -Action BridgeMeasure`).
  - _Requirements: 20.1_
  - Done (`15bcc77`, `02c4ce8`, `7b47f15`): the shortening step is the Unreal build, visually: "C engine visible vs engine collision" 29/29 bridges, median −6.8 m (−12.8 … −3.8 m). Collision = scene length within one step (0/29). Extraction 1/29 > 0.25 m (drawing 3: 14.812 vs 15.2 m). Over land the deck top (z 0) was coplanar with the terrain on 29/29 and under the river's sand strips; visible over land 0.0 m at both ends on 29/29.
- [x] 2. One bridge rule: yaw-aware `bridge_checks`, `bank_margin_m` 1.0, `proposed_length_m` = `min_length_to_reach_both_banks_m` + 2 × 1.0 m, `end_short_of_bank` (margin along the deck axis); flag `bridge_end_short_of_bank` in CV and hybrid extraction with the proposal in `provenance.bridge_end_check`; never lengthened silently.
  - _Requirements: 20.2, 20.6_
  - Done (`8d83753`, axis fix `c888c93` after the after run showed the 10° drawing 2-B extension still flagged at 0.985 m in x): new tests `test_bridge_r20.py` (7), 3 in `test_extract.py`. After run: 2 drawings flagged (drawing 2-B, painted `river_half=130`), none of the drawings that reach both banks.
- [x] 3. User choice: `size_m` overridable only on a bridge with `source="user_choice"`, provenance in `override_provenance.json` / `inspect_world.user_override_provenance`; Studio "Extend to reach both banks (P m)" before the build; base revision keeps the drawn length; `plan_revision` diffs against the base, so the same drawing keeps the choice and a redrawn length conflicts. Suggest fix uses `proposed_length_m` (was + 5 m).
  - _Requirements: 20.2, 20.3_
  - Done (`8d83753`, `e7fdcad`): 2 tests in `test_pipeline.py`. Chromium `validate_r20.py` (session `46923545ef`): 12/12 checks, no page errors: drawing 2-B flagged, extended 13.541 → 23.484 m, base 13.541 m, effective 23.484 m, kept after a revision with the same drawing. `validate_ui5.py` 30/30, no page errors (`apps/studio/validation/r20_ui5_20261119/`).
- [x] 4. Unreal: NoCollision visual deck top over the full deck (top z 0.03 m, above the terrain and the 0.012 m sand strips), collision unchanged; automation test `SketchWorld.MVP.BridgeDeckEnds` (deck ends of baseline, drawing_3, curved_river, drawing_v3_a: terrain under the end, bridge collider hit, bridge topmost ≥ 0.01 m; gap_bridge east end over the water gap).
  - _Requirements: 20.4_
  - Done (`4c57409`): `mvp.ps1 -Action Build` exit 0, `-Action Test` exit 0, 11 tests, 0 failed. The test checks the bridge-only trace, because the collision tops of deck and terrain are coplanar (the scene-wide trace reported `terrain_1` at two of the eight deck ends before).
- [x] 5. Re-measure after the fix and playtest the affected scenes (real Unreal, both_jump, 10 runs, seed 0; reactive_jump is a hand-written reference, not RL).
  - _Requirements: 20.5_
  - Done (`e7566e3`): coplanar deck/terrain 29/29 → 0/29; visible over land at both ends 0/29 → 29/29 (drawing v3-B visible 8.0 → 13.55 m of 13.95 m collision); remaining "visible vs collision" deviation 8/29, median −0.2 m, max −0.5 m, all under route markers (NoCollision game layer). Playtests before → after: drawing_3 `79ce8dc0…` → `402fb79a…` ppo_jump 10/10 → 10/10, reactive_jump 10/10 → 10/10; drawing_v3_a `b936cff6…` → `ad7eeb64…` 10/10 → 10/10 both; gap_bridge `71109f98…` → `e0f9a219…` 10/10 → 10/10 both; drawing 2-B as drawn `cd0a7adf…` → `b9447d5c…` 0/10 → 0/10 both (never lengthened by itself); drawing 2-B with the extend proposal accepted by `measure.py` on the user's behalf (scripted acceptance) `bd2113d1…` ppo_jump 10/10, reactive_jump 10/10.
- [x] 6. Same rule in `world-tools.md`, `.kiro/agents/level-doctor.md`, `docs/KIRO.md`, the MCP and Studio READMEs and the scene-contract steering.
  - _Requirements: 20.6_
  - Done. The Level Doctor custom agent has still not been run in an IDE session.
- Limits: synthetic inputs only; one measurement run and one playtest seed per case; the drawing 2-B extension is one scene.

## R-27 Recorded demo mode in the browser (answers R-23)

Static site in `demo/`, built by `demo/build_demo.py` (stdlib only) from git-tracked recorded artifacts; nothing is copied into git, nothing is typed by hand. Validated on 19 Nov 2026 in a fresh headless Chromium session, one run.

- [x] R-23 decision: a recorded browser demo, plus the public repo and the demo video. Reason: most judges do not have Unreal 5.8.4, a 16 GB GPU, the gated SAM 3.1 weights or Ollama, and a packaged Windows build would still need the GPU; a static site built only from recorded runs opens in any browser and keeps every number traceable to a raw file.
  - _Requirements: 23.1_
  - Open: 23.2 (test the chosen path from a fresh clone with the documented steps) is not done yet; the Chromium check below ran from this checkout.
- [x] 1. `demo/manifest.json`: 9 steps (Draw, Interpret, Confirm & choose, World, Playtest, Revise, Fall, Kiro fix, Re-test) with 28 artifacts and 65 facts. Each fact is a JSON pointer into a recorded artifact; each artifact and fact has a run ID (job ID, Studio session, world revision or model id, read from the artifact where it holds one) and a recorded date (a timestamp inside the artifact, or the date of the commit that added the file as an upper bound). Labels say what each input is (code-drawn synthetic, not a hand drawing) and name ppo/ppo_jump as learned and reactive/reactive_jump as hand-written references, not RL. Notes say where a step uses another world: the Kiro IDE chat session on `kiro_demo_1` from the hand-authored baseline fixture; the Kiro workflow agent on drawing v3-A, not the Level Doctor; the drawing_rev_b r3 bridge lengthened by the scripted loop through the same WorldStore functions the MCP tools call.
  - _Requirements: 27.1, 27.2_
  - Done (`3d6335f`): `demo/test_build_demo.py` 10 tests (all paths tracked, every pointer resolves, run ID and date on every item, no result numbers in step text or notes, "not RL" next to every reactive controller, drawings labelled synthetic, temporary build with sha256 per file and relative URLs only). `demo` added to `scripts/kiro_checks.py` (`KIRO CHECKS: PASS`). Build: 9 steps, 28 artifacts, 65 facts, 51 files, 16.6 MB.
- [x] 2. `demo/build_demo.py --out <dir>` fails on an untracked file, a file that differs from HEAD or a missing pointer; writes `data.json` (source commit, banner, dates, sha256, size and GitHub link per file) and copies the site, the Grenze Gotisch font and its OFL licence. `demo/src/` uses the Studio's light lab look (paper `#f7f3e8` with the 28 px grid, stitched cards with rivets, bolt on the active step, Grenze Gotisch on titles only): banner `#recorded-banner`, stepper, Prev/Next, click-to-zoom, result chips with `.runid` and a link to the raw file, a "Run it yourself" link.
  - _Requirements: 27.2, 27.3_
  - Done (`3d6335f`). Banner from the build: "Recorded demo: results from real runs on 2026-11-18 and 2026-11-19, run IDs shown".
- [x] 3. `demo/validate_demo.py`: build, serve with `python -m http.server` on 127.0.0.1:8790 under `/kiro_project/` (the Pages sub-path), new Chromium browser and new context, click every step and Next/Prev, screenshots and `validate_result.json` in `demo/validation/`.
  - _Requirements: 27.4_
  - Done (`f91baf5`): 99/99 checks, 0 page errors, 0 console errors, 0 failed requests, 0 HTTP errors; 23 images loaded, 65 results each with a run ID, 2 videos served with HTTP 200 and the full byte size; `canPlayType('video/mp4; codecs="avc1.42E01E"')` = "probably" and both mp4 files played to 0.5 s at 1280 × 720 in this Chromium build. Chromium aborted each mp4 request after the full 200 response (`net::ERR_ABORTED`, 2), recorded separately in the result file. 7.9 s wall, Playwright Chromium 151.0.7922.34, viewport 1600 × 1000.
  - Re-run after the review fixes (19 Nov 2026 23:04, one run, built from `8623887`): 108/108 checks, 0 page errors, 0 console errors, 0 failed requests, 0 HTTP errors; 9 steps, 23 images, 68 results, 2 videos. Run IDs are now read from the artifact only (`{file, template}`, `{dir}` = job folder); typed descriptions of files without a run ID are shown as "Source"; commit-based dates read "recorded on or before <date> (commit <sha>)"; raw-file links are pinned to the build commit. The Fall step now says what the runs show: walking testers fall from the bank (last floor `terrain_1`), with jumping ppo_jump 6/10 and reactive_jump 5/10 runs cross (seed 0, job `db7f9b5d…`).
- [ ] 4. Public URL through GitHub Pages: `.github/workflows/pages.yml` ("Deploy recorded demo": build with `demo/build_demo.py`, run the demo tests, configure-pages v6, upload-pages-artifact v5, deploy-pages v5; checkout v7 with full history, setup-python v7).
  - _Requirements: 27.4_
  - Workflow done (`38903a1`; the same build command exits 0 locally, the YAML parses). Enabling Pages failed on 2026-11-19: `gh api -X POST repos/CodeRunner24/kiro_project/pages -f build_type=workflow` → "Your current plan does not support GitHub Pages for this repository. (HTTP 422)". The repository is private; its visibility was not changed. The workflow runs on `workflow_dispatch` only until then. Remaining manual step for the owner: make the repository public (the submission needs it anyway), Settings → Pages → Source "GitHub Actions", run "Deploy recorded demo" (or `gh workflow run pages.yml`), then open https://coderunner24.github.io/kiro_project/ in a fresh browser and put the URL in the Devpost form.
- [x] 5. README "Try it" with both modes (recorded demo with the pending URL step and the local build commands; full local install on Windows 11, UE 5.8.4, VS 2022, 16 GB GPU), repository map row `demo/`, `structure.md`, the todo and `product.md`.
  - _Requirements: 27.5_
- Limits: the demo shows recorded runs only, so it cannot interpret a new drawing; its inputs are code-drawn synthetic drawings and hand-written fixtures; the public URL is not live yet; the Chromium check is one run on this machine.

## R-28 Light "Frankenstein lab" Studio theme and layout fixes

Measured with `apps/studio/validate_ui5.py` (Chromium 1600 × 1000, Unreal Editor open, one run each, 19 Nov 2026). Before: unchanged UI of `dcf43f9`, `apps/studio/validation/r28_before_20261119/` (15/15 ui4 checks, 1/15 R-28 checks). After: `apps/studio/validation/r28_after_20261119/` (30/30 checks, no page errors in EN or TR, 90.3 s).

- [x] 1. Light lab palette and Frankenstein cues in `apps/studio/assets/studio.css`: parchment lab-paper background with a faint grid, lab-green accents, bolt grey, a little electric blue; stitched seam and four rivets on every card; lightning icon on the stepper's active step; Grenze Gotisch (SIL OFL 1.1, `apps/studio/assets/fonts/`, recorded in `docs/ASSETS.md`) for the app title and section titles only. Radix "grass" solid buttons darkened to `#2f6b3a` so white button text reaches AA.
  - _Requirements: 28.1_
  - Done: background `#f7f3e8`, title font Grenze Gotisch, body font unchanged; text elements below WCAG AA: 0 of 65 on the empty page and 0 of 192 after revision r2, EN and TR (before: 24 of 63 and 4 of 191, among them white text on the grass buttons at 3.03:1 and faded locked panels at 2.12:1).
- [x] 2. Header chimera: CV, SAM 3.1, Gemma 4, Unreal 5.8, PPO, Kiro MCP as stitched-on pieces (`#part-*`), lit by `S.parts` (blue pulse while the step runs, green once it produced a real result in this session: CV after an interpretation, SAM 3.1 after a hybrid one, Gemma after a Gemma answer, Unreal after a render/playtest/video/editor capture, PPO after a playtest or video, Kiro MCP after an editor sync through the Unreal Editor's MCP server). Tooltips say what each part does; the MCP tooltip says the Studio does not run the Kiro agent.
  - _Requirements: 28.2_
  - Done: all six idle on the empty page; CV lit after the CV interpretation; CV, Unreal 5.8, PPO and Kiro MCP lit at the end; SAM 3.1 and Gemma 4 stay unlit because the flow uses Fast CV and no Gemma call. The running (blue) state was not captured in a screenshot.
- [x] 3. Layout: Interpret moves to the left column; center = world view (image max 430 px), World panel full width, Playtest | Revise side by side; stepper items scroll to their panel. Playtest table transposed (one column per tester, one row per measure). Variant cards 72 px thumbnails, labels on one line. Empty world view replaced by a first-step state that names the next action.
  - _Requirements: 28.3_
  - Done: after the first playtest the page is 1,923 px (before 2,437), World starts at 738 px (before 1,458) and Revise at 1,311 px (before 2,063); "jumps" inside the panel, no horizontal overflow, at most 2 header lines (before: "jumps" cut, headers up to 4 lines in the screenshot); no variant label on two lines in EN or TR (before: "Flower meadow", "Cobblestone", "Arnavut kaldırımı"); empty world view 126 px with the next step (before: a 320 px box with "Nothing here yet.").
- [x] 4. No data or behaviour change: same `pipeline.py` calls and labels (learned PPO vs hand-written reference, synthetic inputs). Overnight review note 3 closed in the same Studio code: a shape change from `plan_revision` (now listed in `revision_plan.json` `reshaped`) gates "Apply patch" with the same checkbox as ambiguous matches.
  - _Requirements: 28.4, 18.4_
  - Done: playtest results identical in kind before and after (r1 and r2: PPO 10/10, reference 10/10, both_jump, 10 runs, seed 0); labels "PPO (learned)" / "Reference (hand-written, not RL)" and "none is a real hand drawing" unchanged. `test_pipeline.py` covers the `reshaped` list (straight → curved on a painted map); the Studio gate itself was not exercised in Chromium (the v3 a → b revision has no shape change).
- [x] 5. `apps/studio/validate_ui5.py`: the validate_ui4 flow plus R-28 measurements in EN and TR (background luminance, title font, zap icon, parts, page height and panel tops, table clipping and header lines, label lines, first-step state, WCAG AA contrast of every visible enabled text element). Before run on the old UI and after run on the new one, screenshots and `ui5_result.json` under `apps/studio/validation/`.
  - _Requirements: 28.5_
  - Done: before 16/30 checks (session a6e511f9dd, 89.3 s), after 30/30 (session cd836e2fba, 90.3 s), no page errors in either. The line count was switched from element height to rendered line boxes between the two runs (the before header count of 5 includes cell padding).

## R-29 Monster lab interface (Studio and recorded demo)

Measured with `apps/studio/validate_ui6.py`, `apps/studio/validate_r20.py` and `demo/validate_demo.py` (Playwright Chromium 151.0.7922.34 headless, 1600 × 1000, Unreal Editor open for the Studio runs, one run each, 20 Nov 2026). Before: the R-28 Studio, `apps/studio/validation/r28_after_20261119/`, and the demo screenshots in `demo/validation/` at commit `ec3fa9a`. After: `apps/studio/validation/r29_after_20261120/` (`ui6_*.png`, `ui6_result.json`), `apps/studio/validation/r20_r29_20261120/` (`r20_result.json`) and `demo/validation/` (`*.png`, `validate_result.json`). Design: concept M, `docs/design/ui_concepts_r29/m_*.png`.

- [x] 1. Shared design files: Creepster, Fredoka and Patrick Hand (SIL OFL 1.1) in `apps/studio/assets/fonts/`, and `apps/studio/assets/lab/` with `lab.css` (palette, wall, header, bulbs, monster part states, bubble, primary button, media frame, card, gauge, k/N rows, bridge sketch, Lab notes) and the SVG drawings `monster.svg`, `head.svg`, `bolt.svg`, `gauge_dial.svg`, ported from the Phase 1 mockup generator.
  - _Requirements: 29.1, 29.7_
  - Done (`b2e5bf8`): the six font and licence files are byte-identical (sha256) to `docs/design/ui_concepts_r29/fonts/`; all four SVGs parse, `monster.svg` has the six part groups, four faces, `zz` and `bolts`, no script and no external reference; `lab.css` uses relative font URLs only. Grenze Gotisch (R-28) was removed in `7653c39`.
- [x] 2. Pure helpers in `apps/studio/pipeline.py`: `playtest_verdict(result, entities, lang)` (bubble lead and sentence, learned k/N, seed, jitter, one labelled line per tester) and `bridge_sketch(check)` (to-scale percentages of one `bridge_checks` entry), with unit tests.
  - _Requirements: 29.2, 29.3, 29.5_
  - Done (`b2e5bf8`): `pipeline.py` diff has added lines only; `cd apps/studio; python -m unittest discover` 15 tests OK, 5 of them new in `VerdictTest` (EN/TR leads, k/N, labels "learned tester (PPO)" and "hand-written reference, not RL", the `_level` label, bridge sketch geometry for the r2 and r3 bridges).
- [x] 3. Studio four-step UI (`apps/studio/studio/studio.py`, `apps/studio/assets/studio.css`): header with the four bulbs and EN/TR; the monster on the left with six part tags; one screen at a time (draw, life, test, result, fix, revise) with the bubble, one primary button and a closed Lab notes expander that holds every advanced control (world size, Gemma note, CV/hybrid, objects + inspector, look cards, results table, tester choice, timeline, editor and video tools, MCP call text, notebook). Same pipeline calls and handlers.
  - _Requirements: 29.1, 29.2, 29.3, 29.5, 29.6_
  - Done (`e4f91b2`): in all 24 measured states (EN and TR) the page is 1000 px high at 1600 × 1000 with the Lab notes closed, the wall is `rgb(238, 242, 230)`, the title is Creepster, the UI text Fredoka and the bubble Patrick Hand, each screen has exactly one visible primary button and no disabled button outside the R-14/R-12 gate; 0 text elements below WCAG AA in all 25 contrast states (24 + one with the Lab notes open). The r2 fall result reads "The tester fell into the river. 0 of 10 runs crossed." with the needle at 0 of 10, the worried face and red legs.
- [x] 4. `apps/studio/validate_ui6.py` (new; `validate_ui.py` … `validate_ui5.py` kept as history of the pre-R-29 UI) and `apps/studio/validate_r20.py` moved to the new UI.
  - _Requirements: 29.8_
  - Done (`ecdde58`): `validate_ui6.py` 34/34 checks, 0 page errors, EN and TR, 177.0 s (2026-11-20 07:43:25 Turkey time). Part A session `31f4cbd890` (drawing v3-A → v3-B): r1 job `10e39988` and r2 job `584dfa2a`, ppo_jump 10/10 and reactive_jump 10/10 each; editor sync verified (0 missing, 0 extra, 6.5 s). Part B session `0f37a1a165` (drawing 2 → 2-B): r1 job `456d0736` 10/10 and 10/10; r2 job `597e04fc` ppo_jump 0/10 and reactive_jump 0/10 (10 falls each); the Studio fix set `bridge_1` 13.5 → 23.5 m (min 21.5 m + 2 × 1.0 m); r3 job `a871dd15` 10/10 and 10/10. All playtests both_jump, 10 runs per controller, seed 0, 0.5 m start jitter. `validate_r20.py` on the new UI: 12/12 checks, 0 page errors, 22.1 s, session `ec40807338`.
- [x] 5. Recorded demo in the same design (`demo/manifest.json` stages, bubbles and gauges; `demo/build_demo.py` `check_stages`, `bubble`, `gauge`, monster inlining, lab files and the three fonts; `demo/src/`): nine recorded steps under the four bulbs, one step at a time, the monster lit by the step's parts, the bubble filled from JSON pointers, the crossing meter on Fall and Re-test, one Next button, run IDs, dates, pointers and every result chip in the Lab notes. The confirm step now opens with the R-29 Studio screenshot `ui6_2_life.png` (session `31f4cbd890`).
  - _Requirements: 29.4, 29.5, 29.6_
  - Done (`7653c39`, `39fc959`): `cd demo; python -m unittest discover` 17 tests OK; `demo/validate_demo.py` 202/202 checks, 0 page errors, 0 console errors, 0 failed requests, 0 HTTP errors (2 media requests aborted by Chromium after a full HTTP 200, as in R-27), 7.8 s, built from `7653c39`; 9 steps, 42 images, 68 results, 2 videos; every step 1000 px high with the Lab notes closed, one visible primary, 0 text elements below AA. Gauges read from the recorded jobs (10 runs per controller, seed 0): Fall walking ppo 0/10 and reactive 0/10 (job `5a1a7d38`), with jumps ppo_jump 6/10 and reactive_jump 5/10 (job `db7f9b5d`); Re-test 10/10 and 10/10 (job `bc13ea0a`).
- [x] 6. Docs and licences: this requirement and tasks, `docs/ASSETS.md` (the three OFL fonts with bytes and sha256, own SVG drawings), the todo, the product steering and the root README.
  - _Requirements: 29.7_
  - Done: font rows match the files in `apps/studio/assets/fonts/` (sha256 first 12 computed with Python); `python scripts/kiro_checks.py` KIRO CHECKS: PASS; `git diff --stat ec3fa9a -- experiments/` empty.
- Limits: one validation run each on this machine; all inputs are code-drawn synthetic drawings (no hand drawing or phone photo); the running (yellow) state is not in a screenshot; the brain (Gemma 4 + SAM 3.1) stays grey in every Studio run because the flow uses Fast CV and no Gemma call; the arms light only after an Unreal Editor MCP sync, so they stay grey in part B, and the "all parts lit" monster of the mockup is not reached in any run (the brain stays grey); the Studio computes and applies the bridge fix itself and does not run the Kiro agent (the MCP call for Kiro is shown in the Lab notes); in the recorded demo the drawing_rev_b r3 fix was applied by the scripted loop; the demo is English only; `ui6_result.json` records no exercised R-14/R-12 ambiguity or shape-change gate (part A showed "No ambiguous matches.").
## R-30 Paper to world
- [x] 1. `WorldStore.place_entity` + `placed.json`, `effective()`/`inspect()` carry placed entities, patches on placed ids rejected.
  - _Requirements: 30.1, 30.2_
- [x] 2. MCP tool `place_entity`; Level Doctor `ask` list; `world-tools.md`.
  - _Requirements: 30.3_
- [x] 3. `apps/world_mcp/test_place_entity.py`.
  - _Requirements: 30.6_
- [x] 4. `experiments/paper_to_world/run.py` (`--inbox`, `--code-drawn`), `make_report.py`, README, RESULTS.html, `inbox/README.md`; code-drawn runs recorded.
  - _Requirements: 30.4, 30.5_
## R-31 Ghost runners and training time-lapse
- [x] 1. `ASketchGhostReplay` + `-SketchGhosts`, ghost material, automation test `SketchWorld.MVP.GhostReplay`.
  - _Requirements: 31.1_
- [x] 2. `experiments/ghost_runners/` r2/r3 replays with sha256 check and captions.
  - _Requirements: 31.2, 31.4_
- [x] 3. `experiments/training_timelapse/` checkpoints, 10 runs each, rendered time-lapse.
  - _Requirements: 31.3, 31.4_
## R-32 Kiroween theme
- [x] 1. Contract `time_of_day` + variant `haunted` in both parsers, revision op `world`, store.
  - _Requirements: 32.1_
- [x] 2. Moon detection and legend synonyms.
  - _Requirements: 32.2_
- [x] 3. Graveyard Kit import, haunted dressing, night lighting, automation test.
  - _Requirements: 32.3_
- [x] 4. Lightning + "It's alive!" in Studio and demo; experiment `experiments/kiroween_theme/`.
  - _Requirements: 32.4, 32.5_
## R-33 Race the tester
- [x] 1. `-SketchRace`, `RaceWinner` test, `pipeline.race_world`, Studio button, scripted smoke run (`6dd4daf`). Human recording remains open.
  - _Requirements: 33.1, 33.2_
## R-34 Kiro fixes it
- [ ] 1. Kiro IDE session through sketch-world MCP with user approval; `session.jsonl`, README/RESULTS.html, `docs/LEVEL_DOCTOR_SESSION.md`.
  - _Requirements: 34.1, 34.2_
  - Codex completed the user-approved patch and retest through MCP. The separate Kiro IDE custom-agent recording remains open. See `experiments/kiro_level_doctor/README.md`.
## R-35 Submission packaging
- [x] 1. LICENSE, `docs/DEVPOST.md`, `docs/KIRO.md`, README, todo, product steering, `docs/USER_TODO.md`. Local submission package prepared. Owner recordings and publication remain in the user TODO.
  - _Requirements: 35.1, 35.2, 35.3_
