# Implementation Plan: R-29 "Monster lab" UI (concept M) in the Studio and the recorded demo

Detailed per-feature steps (the coders' working files): `runtime/r29_ui_redesign/task-r29-frankenstein-ui/`
(`context.json`, `features/FEAT-001.json` … `FEAT-004.json`). Items 1, 2+3, 4 and 5 below map to FEAT-001, FEAT-002,
FEAT-003 and FEAT-004.

Base: `main` at `f902db1` (Phase 1 mockups; origin/main = `ec3fa9a`). Work directly on main in
`C:\Users\atak6\Downloads\kiro_project` (no worktree). Small local commits with `R-29` in the message; the existing
`push` step pushes at the end. Never stage `unreal/SketchWorld/Config/DefaultGame.ini`. Edit Turkish text only with the
editor tools or Python (utf-8); never round-trip files through PowerShell `Get-Content`/`Set-Content`.

Design source (approved by the user, concept M): `docs/design/ui_concepts_r29/m_1_start.png`, `m_2_result.png`,
`m_3_fix.png`, markup in `make_mockups.py` (`monster()` L345, `b_tags()` L385, `a_steps()`/`a_header()` L235-250,
`gauge()` L461, `bridge_svg()` L155, `bolt()` L129, `head()` L135, `m_*` L530-580), styles in `m.css` (palette, `.a-head`,
`.bulb`, `.b-left .part` states, `.ptag`, `.bubble`, `.primary`, `.kn`, `.why`, `.details`). Port from there; do not
re-design. `m.css` sets `html,body{width:1600px;height:1000px;overflow:hidden}` for the mockup only: do not copy that.

## Decisions taken in this plan (the coder does not re-decide them)

1. **Shared design files** live in `apps/studio/assets/lab/` (Reflex serves `assets/` at `/`): `lab.css` (tokens and
   shared components), `monster.svg`, `head.svg`, `bolt.svg`, `gauge_dial.svg`. Fonts go to `apps/studio/assets/fonts/`.
   `lab.css` references fonts with a relative `url("../fonts/…")`, which resolves in both the Studio (`/lab/lab.css`) and
   the demo site (`<out>/lab/lab.css`), and keeps the demo's "only relative URLs" test green. `build_demo.py` copies
   `lab/` and the fonts into the site.
2. **Monster is inline SVG** so CSS can light single parts: Studio `rx.html(MONSTER_SVG)` (static string read from the
   file at import); demo: `build_demo.py` replaces the placeholder `<!--@monster-->` in `index.html` with the file content
   at build time (no `innerHTML` from data; demo.js keeps inserting data with `textContent`). State lives in classes on
   the wrapper: `monster-wrap mood-<asleep|awake|worried|happy> <part>-<off|on|now|fail> …`. Faces are four groups in the
   SVG (`face-asleep` from the mockup, `face-awake` = open eyes + the stitched straight mouth of `head()`'s default,
   `face-worried`, `face-happy`), plus `zz` and three `bolts`; CSS shows the one matching the mood.
3. **Crossing meter** = `gauge_dial.svg` (arc, red half `#F2A49B`, green half `#B9E59A`, end labels drawn in HTML) as an
   `<img>`, plus a CSS needle `div.needle` rotated by `--frac` (k/N): `transform: rotate(calc(var(--frac) * 180deg - 90deg))`,
   colour `#D64541` when k < N, `#2E8B3E` when k = N. The "k of N" number is HTML text below the dial, and the k/N lines
   for both testers are always shown under it (C's "shown with the k/N text").
4. **Body parts ↔ technologies** (same in both apps): hand = your drawing; eyes = computer vision (`cv`); brain =
   Gemma 4 + SAM 3.1 (`gemma`, `sam`); heart = Unreal Engine 5.8 (`unreal`); legs = PPO tester (`ppo`); arms = Kiro MCP
   tools (`mcp`). Tag ids `part-hand|eyes|brain|heart|legs|arms`, class `ptag off|on|now|fail`.
5. **Studio, four bulbs, one screen at a time.** `S.screen` (computed): `draw` (no drawing, or drawing not yet
   interpreted), `life` (interpreted, world not built), `test` (built, current revision not tested), `result` (current
   revision tested), `revise` (user pressed "Draw the next version"), `fix` (fix proposal shown, not applied).
   `S.stage` (bulb): draw→0, life→1, test/result/revise→2, fix→3, and also 3 for test/result when
   `S.fixed_rev == S.world_rev` (the revision was made by "Apply the fix"). Bulbs before the stage show ✓, the stage bulb
   glows, later bulbs are grey. Only the Draw bulb is clickable after stage 0 (`S.view_draw=True`, "pick another
   drawing"); choosing a drawing or clicking the stage bulb clears it.
6. **Studio fix wording.** The Studio computes and applies the fix itself (`suggest_bridge_fix` + `apply_ops`, the same
   world-store functions the sketch-world MCP tools call); it does not run the Kiro agent. So the Studio's primary button
   is "⚡ Fix my bridge" (TR "⚡ Köprümü düzelt"), not the mockup's "Kiro, fix my bridge", and the fix screen says so in
   one visible line. The recorded demo's Kiro fix step keeps "Kiro" because it shows real Kiro agent sessions.
7. **Arms light only on a real MCP result** (unchanged rule from R-28): after an Unreal Editor sync through the editor's
   MCP server (`S.parts["mcp"]`). Applying the fix in the Studio does not light the arms.
8. **No disabled buttons on the main screen.** A control that cannot run is not shown; its reason is shown as text
   (e.g. editor not reachable: "Unreal Editor is not open (reason) · Check again"). The only exception is the R-14/R-12
   gate: "Apply patch" stays visible but disabled until "I checked the matches and shape changes" is ticked.
9. **Lab notes** = one controlled expander (`S.notes_open`, button `#lab-notes-toggle` with `aria-expanded`, body
   `#lab-notes-body` rendered only when open), closed by default, with a screen-specific one-line summary. Every moved
   detail lives there (map in "Evidence labels" below).
10. **Plain-language result** comes from a new pure helper `pipeline.playtest_verdict(result, entities, lang)` (additive,
    unit-tested; no existing pipeline function changes). The gauge shows the learned tester (first `ppo*` controller).
11. **Recorded demo**: 9 steps grouped under the 4 bulbs by a new top-level manifest `stages` list (Draw: draw ·
    Bring to life: interpret, confirm, world · Test: playtest, revise, fall · Fix: fix, retest). Each step gets a
    `bubble` (`lead` + `text` with `{name}` placeholders resolved by JSON pointer) and optionally a `gauge` (lines with
    k and N pointers and a run ID). Typed bubble text carries no result numbers (test enforced, same regex as step text).
    Gauges on `fall` and `retest` only (`playtest` is the old one-run-per-controller format without k/N; no gauge there).
    The demo stays English only, as in R-27 (no TR toggle is drawn, because it would not work).
12. **Demo media**: the first artifact is the big media; every artifact gets a thumbnail in a strip under it
    (`.thumb[data-art-index]`; click swaps the big media; JSON artifacts are file chips). The last step replaces
    `#next` with a primary "Run it yourself ↗" link (`#run-it-primary`), so no disabled primary is shown.
13. **New Studio screenshot in the demo**: after the Studio validation run is committed, the demo `confirm` step gets
    the R-29 Studio "Bring to life" screenshot as its first artifact (run ID = Studio session from `ui6_result.json`);
    the older R-28/R-20 screenshots stay as thumbnails.
14. Grenze Gotisch is removed (Studio and demo stop using it) in the demo feature, after `build_demo.py` no longer copies it.

## Evidence labels: where each one ends up

| Label | Studio (R-29) | Demo (R-29) |
|---|---|---|
| Learned PPO vs hand-written reference "not RL" | Result card k/N lines, always visible: "…, learned tester (PPO)" / "…, hand-written reference, not RL" (TR "öğrenilmiş karakter (PPO)" / "elle yazılmış referans, RL değil"); Legs tag tooltip (`part_ppo` text); full results table (`#results`, `playtest_cards` names) in Lab notes | Gauge k/N lines on fall/retest (typed manifest labels, test-enforced "not RL"); artifact captions (unchanged labels) under the big media and as thumb titles; fact chips in Lab notes (unchanged labels); `controller_note` in Lab notes |
| Synthetic inputs | Draw screen: tape tag on the paper "Code-drawn example, not a hand drawing" / "Image-generated example, not a hand drawing" / "Your photo"; example cards keep `EXAMPLE_EN` names (code-drawn / image-generated) and the visible line "none is a real hand drawing"; revise examples keep "(code-drawn)" | Artifact captions unchanged ("synthetic", "not a hand drawing"); draw bubble text "drawn by code, not by hand" |
| "Recorded demo" banner, run IDs, recorded dates | – | Banner `#recorded-banner` always at the top (unchanged text); one run-ID line under the big media and under the gauge; every fact chip with run ID, recorded date and pinned GitHub/pointer link in Lab notes |
| k/N scope, "a fall does not prove the route is impossible", seed, start jitter, fall points | Gauge caption "k of N runs · seed s · this world and route only"; `test_note` text, job ID, jitter, fall points and the full table in Lab notes | Step notes and facts in Lab notes (unchanged text) |
| 2D precheck is not physics | "Why" line ends with "(2D precheck)" (existing `bridge_en/tr` strings) | Revise bubble says "2D precheck"; facts in Lab notes |
| Studio does not run the Kiro agent | Fix screen visible line; MCP call (`fix_call`) in Lab notes with the existing `mcp_call` sentence; Arms tooltip (`part_mcp`) | Fix step notes (unchanged) in Lab notes; scripted-loop note shown as the italic "honest" line on the fix step card |
| Editor sync is not a playtest | Editor capture caption + editor note in Lab notes | World step artifact caption |

## Ordered items

- [ ] 1. **Shared lab assets and pure helpers (FEAT-001).**
      a) Copy byte-identical from `docs/design/ui_concepts_r29/fonts/` to `apps/studio/assets/fonts/`:
      `Creepster-Regular.ttf`, `OFL-Creepster.txt`, `Fredoka-wdth-wght.ttf`, `OFL-Fredoka.txt`, `PatrickHand-Regular.ttf`,
      `OFL-PatrickHand.txt` (Python `shutil.copyfile`; compare sha256).
      b) Create `apps/studio/assets/lab/monster.svg` (from `make_mockups.monster()` with `ICONS["brain"]`/`["heart"]`
      inlined; `viewBox="0 0 420 860"`, no width/height attributes, class `monster`; four face groups, `zz`, `bolts`
      group with three bolts from `bolt()`), `head.svg` (from `head(52)`, calm mood), `bolt.svg` (`bolt()` path, fill
      `#FFD23F`), `gauge_dial.svg` (arc only, from `gauge()` without needle/ticks/text).
      c) Create `apps/studio/assets/lab/lab.css`: `@font-face` for Creepster, Fredoka (weight 300 700), Patrick Hand
      (`url("../fonts/…")`, `font-display: swap`); `:root` palette from the Phase 1 spec (wall `#EEF2E6`, tile `#DCE3D2`,
      ink `#24322A`, muted `#5E6B60`, line `#CBD5C2`, card `#FFFFFF`, green `#5DA94A`/`#2F6B2A`, skin `#8CC152`/`#4E8A2F`,
      jacket `#6E7F91`, copper `#B8662E`, brass `#D9A441`, spark `#FFE14D`/`#FFD23F`, red `#D64541`/`#B3322B`, ok
      `#3E9B4F`, volt `#7B5EA7`); `.lab-wall` (tile grid 64 px), `.lab-head` + `.brand` + `.apptitle` (Creepster) +
      `.rail/.wire/.bulb.done|.now|.todo/.glass/.lbl` (from `m.css` `.a-head` …), `.monster-wrap` part states + faces +
      `.ptag` states, `.bubble` (+ `.fail`, `.ok`, `.lead`; Patrick Hand; `.bubble .alive` Creepster), `.primary`
      (`background-color:#2F6B2A` plus the green gradient as `background-image`, white text: 6.6:1 for the AA check;
      bolt icon), `.media-frame` (brass border), `.card`, `.gauge` (`.dial`, `.needle`, `.gnum`, `.gcap`), `.kn`,
      `.bridge-sketch` (div-based, widths in %), `.paper`/`.tape`/`.tag`, `.labnotes` (`.toggle`, `.chev`, `.body`),
      `.thumbs/.thumb`. Text colours never lighter than `#5E6B60` on white or the wall (AA).
      d) In `apps/studio/pipeline.py` add (after `playtest_badge`, L619-634) two pure functions:
      `playtest_verdict(result, entities, lang="en")` → `dict(lead, sentence, k, n, seed, jitter_m, all_success,
      learned_fail, lines=[dict(label, kn, cls)])` (rules in FEAT-001), and `bridge_sketch(check)` → `dict(river_left,
      river_width, deck_left, deck_width, ok, bridge_m, river_m)` in % of a span `max(bridge_m, river_m) * 1.4` (deck from
      `river_left - west_end_over_land_m` to `river_right + east_end_over_land_m`).
      e) Tests in `apps/studio/test_pipeline.py`: new `class VerdictTest` with the recorded drawing_rev_b r2 walking shape
      (ppo 0/10 fell into `river_1`, reactive 0/10) → EN lead "The tester fell into the river.", sentence "0 of 10 runs
      crossed.", gauge k=0 n=10; r3 shape (10/10 both, `_jump`) → lead "It's alive!", all_success; TR strings; a
      `_level` controller keeps "not generalization"; `bridge_sketch` with r2 numbers (river 18.72, west −2.199, east
      −2.979, bridge 13.541) gives deck inside the river and `ok=False`, r3 (west 3.28, east 2.5) `ok=True`.
      Files: `apps/studio/assets/fonts/*` (6 new), `apps/studio/assets/lab/{lab.css,monster.svg,head.svg,bolt.svg,gauge_dial.svg}`, `apps/studio/pipeline.py`, `apps/studio/test_pipeline.py`
      Verify: `cd apps/studio; python -m unittest discover -p "test_*.py"` passes (new VerdictTest included);
      `python -c "import xml.etree.ElementTree as E,glob;[E.parse(p) for p in glob.glob('apps/studio/assets/lab/*.svg')]"`
      exits 0; `python scripts/kiro_checks.py` prints `KIRO CHECKS: PASS`. Commit "R-29 shared monster-lab assets, fonts (OFL) and playtest_verdict/bridge_sketch helpers".

- [ ] 2. **Studio UI rewrite to the four-step monster lab (FEAT-002, depends on 1).** Replace the UI section of
      `apps/studio/studio/studio.py` (L721-1113) and rewrite `apps/studio/assets/studio.css` (Studio layout only:
      `.m-root` grid 450 px | 1fr, screen layouts; tokens come from `lab.css`). Keep every event handler and its pipeline
      call (L349-718) unchanged except the additions listed in FEAT-002 (new vars, `screen`/`stage`/`mood`/
      `monster_cls`/`tags` computed vars, verdict/gauge/sketch fields set where `results_en` and `_bridge` are set,
      `fixed_rev`/`bridge_before` in `apply_fix`, `revising` / `view_draw` / `notes_open` toggles, example thumbnails
      published once in `check_editor`'s on_load path). New T keys EN+TR for bubbles, buttons, tags, lab-notes summaries.
      `app = rx.App(..., stylesheets=["/lab/lab.css", "/studio.css"])`. Screen contents, ids and the panel → screen map
      are in FEAT-002.
      Files: `apps/studio/studio/studio.py`, `apps/studio/assets/studio.css`
      Verify: `cd apps/studio; .venv\Scripts\python.exe -c "import studio.studio"` exits 0; restart the Studio on 3017
      (stop only the PIDs listening on 3017/8017, then `./apps/studio/start.ps1` in the background) and load
      http://localhost:3017 in headless Chromium with no page errors; `python scripts/kiro_checks.py` PASS. Commit "R-29 Studio: four-step monster lab, one screen and one primary action at a time".

- [ ] 3. **Studio validator `apps/studio/validate_ui6.py` and after run (FEAT-002, depends on 2).** Successor of
      `validate_ui5.py` (copy its `CONTRAST` JS L83-117, `wait_idle`, `img_loaded`, `lang`, `luminance`). Part A
      (drawing v3-A → Bring it to life → inspector polyline/polygon, confirm forest_1, terrain Autumn → Build the world →
      forest Pine → Render in Unreal (render scene has the chosen looks) → Start playtest r1 → editor capture if reachable
      → Draw the next version → Example v3-B → kept choices → Apply patch → Start playtest r2 → timeline 2 badges → TR).
      Part B (drawing 2 → … → r1 → Draw the next version → Example 2-B → Apply → playtest r2 → if a fall: worried monster,
      legs fail, "Fix my bridge" → fix screen → "Apply the fix" → "Test again" → result). R-29 checks per screen (one
      visible `.primary`, no visible disabled button outside Lab notes except the gate, page height ≤ 1000 px with Lab
      notes closed, Lab notes closed by default, bulb/stage, monster mood and tag states consistent with the results,
      gauge `data-k/data-n` equal the k/N text, wall background `#EEF2E6`, Creepster only on title/"It's alive!",
      Fredoka body, Patrick Hand bubble, WCAG AA contrast 0 failing) in EN and TR. Outcome numbers are recorded, never
      asserted; if r2 in part B has no fall, `fix_screen_reached` fails and the run is reported as is.
      Run once into `apps/studio/validation/r29_after_<YYYYMMDD>/` (`STUDIO_VALIDATION_OUT`); also update
      `apps/studio/validate_r20.py` selectors to the new UI and run it once into `validation/r20_r29_<YYYYMMDD>/`.
      Update `apps/studio/README.md` (look, four steps, panel map, Lab notes, validate_ui6 run numbers, older validators
      target the pre-R-29 UI).
      Files: `apps/studio/validate_ui6.py` (new), `apps/studio/validate_r20.py`, `apps/studio/README.md`, `apps/studio/validation/r29_after_<date>/*`, `apps/studio/validation/r20_r29_<date>/*`
      Verify: `python apps/studio/validate_ui6.py` exits 0 and prints `ok: true` with no page errors (EN and TR);
      `python apps/studio/validate_r20.py` exits 0; screenshots visibly match `m_1_start.png`/`m_2_result.png`/`m_3_fix.png`
      (open them side by side with the read tool). Commit the validator, README, screenshots and result JSONs: "R-29 validate_ui6: Studio full loop EN/TR + fix loop, after screenshots".

- [ ] 4. **Recorded demo in the same design (FEAT-003, depends on 1 and 3).** `demo/manifest.json`: add `stages`, a
      `bubble` per step and `gauge` on `fall`/`retest` (pointers listed in FEAT-003), and the R-29 Studio screenshot as
      first `confirm` artifact. `demo/build_demo.py`: validate and resolve `stages`/`bubble`/`gauge`, include their files
      in `manifest_files`, copy `apps/studio/assets/lab/` to `<out>/lab/`, new `FONT_FILES`, inline `monster.svg` at
      `<!--@monster-->`. Rewrite `demo/src/index.html`, `demo/src/demo.css` (demo layout only), `demo/src/demo.js`
      (bulbs + sub-step dots `#step-<id>`, monster states, bubble, big media + thumbs, gauge, Lab notes with all
      `.result` chips, `#prev` as a text link, `#next` primary, `#run-it-primary` on the last step). Extend
      `demo/test_build_demo.py`; update `demo/validate_demo.py` checks. Then `git rm` the two Grenze Gotisch files from
      `apps/studio/assets/fonts/`.
      Files: `demo/manifest.json`, `demo/build_demo.py`, `demo/src/{index.html,demo.css,demo.js}`, `demo/test_build_demo.py`, `demo/validate_demo.py`, `demo/validation/*`, `apps/studio/assets/fonts/GrenzeGotisch-wght.ttf` (delete), `apps/studio/assets/fonts/OFL-GrenzeGotisch.txt` (delete)
      Verify: `cd demo; python -m unittest discover -p "test_*.py"` passes; `python demo/build_demo.py --out demo/_site`
      prints "built …"; `python demo/validate_demo.py` prints `PASS n/n checks, page errors 0`; screenshots in
      `demo/validation/` match the concept; `python scripts/kiro_checks.py` PASS. Restart the static server on 8790 (stop
      only the PID listening on 8790, then `python -m http.server 8790 -d demo/_site` in the background). Commit "R-29 recorded demo: monster lab, four bulbs, crossing meter, Lab notes".

- [ ] 5. **Docs, spec, licenses, plan (FEAT-004, depends on 3 and 4).** Add "Requirement 29" to
      `.kiro/specs/next-phase/requirements.md` (after R-28: user story, the user's decisions of 19 Nov 2026 quoted from
      `docs/design/ui_concepts_r29/README.md` "Chosen", acceptance criteria 29.1-29.7) and "## R-29" to
      `.kiro/specs/next-phase/tasks.md` with `[x]` tasks and the real numbers from `ui6_result.json`,
      `r20_result.json` and `demo/validation/validate_result.json` (session IDs, checks passed, wall time, playtest k/N
      with seed, page errors, contrast counts). `docs/ASSETS.md`: replace "## Fonts (Studio, R-28)" with
      "## Fonts (Studio and recorded demo, R-29)" rows for the three fonts (file, bytes, license file, source
      `github.com/google/fonts` `ofl/creepster|fredoka|patrickhand`, use, sha256 first 12) and a note that Grenze Gotisch
      (R-28) was removed; add "## Own drawings (R-29)" (monster, head, bolt, gauge dial: drawn in SVG in this repo, no
      third-party art). Update `todos/sketch_world_todo.md` (Turkish section "Canavar laboratuvarı arayüzü — R-29" with
      honest limits), `.kiro/steering/product.md` "Current state" (one R-29 line), root `README.md` Studio/demo
      sentences (L13, L35, L104) and the `.kiro/steering/next-phase.md` order if it lists R-28 as next.
      Files: `.kiro/specs/next-phase/requirements.md`, `.kiro/specs/next-phase/tasks.md`, `docs/ASSETS.md`, `todos/sketch_world_todo.md`, `.kiro/steering/product.md`, `README.md`
      Verify: `python scripts/kiro_checks.py` PASS; `git diff --stat ec3fa9a -- experiments/` is empty (experiments
      untouched); `git status --short` shows only `unreal/SketchWorld/Config/DefaultGame.ini` unstaged. Commit "R-29 docs: requirement, tasks with results, font licenses, todo".

## Digest

Verified today (before any change): `git rev-parse HEAD` = `f902db10f52f8dfe7af76f60f484b32cd0c83030`; only
`unreal/SketchWorld/Config/DefaultGame.ini` modified. Studio venv Reflex 0.11.0 (`apps/studio/.venv`), `rx.html` and
`rx.el.details` exist. Studio listening on 3017 (PID 64116 at planning time; backend port 8017 per `rxconfig.py`), a
static server on 8790 (PID 66444). Playwright importable from the system Python. Not run during planning: the unit tests
and validators (the Phase 1 step reported `KIRO CHECKS: PASS` on `f902db1`).

- `apps/studio/studio/studio.py` (1113 lines). `STEPS` L34; `T = {"en": dict(...) L36-97, "tr": dict(...) L98-158}`;
  `publish()` L161; `class S(rx.State)` vars L185-238; `current_step` L241 (replace by `screen`/`stage`); `parts` L261-276
  (keep: feeds the tags); `_load_scene` L288; `_reset_after_drawing` L328-334 (add the new vars to the reset dict);
  `_bridge` L336-341 (also store `bridge_checks` → `sketch`); `_new_world_rev` L343; `check_editor` L349 (on_load);
  `example` L375 / `_use` L379; `interpret` L421; `build_world` L528; `editor_show` L553; `playtest` L595-621 (set
  verdict where `results_en` is set, L611-616); `record_video` L623; `plan` L651; `_apply` L679-689 (clear `revising` on
  applied/no_change); `suggest_fix` L696-705; `apply_fix` L707-714 (set `fixed_rev`, `bridge_before`); UI L721-1113
  (`header` L754, `stepper` L766, `left` L825, `world_view` L862, `choice_group` L897, `confirm_row` L917, `world_panel`
  L933, `results_table` L965, `test_panel` L975, `revise_panel` L997, `inspector` L1050, `notebook` L1070, `timeline_bar`
  L1086, `zoom_dialog` L1097, `index` L1104, `app` L1112-1113). Covered by `validate_ui6.py` (new) and `validate_r20.py`.
- `apps/studio/assets/studio.css` (whole file, R-28 parchment; replace). Covered by `validate_ui6.py`.
- `apps/studio/pipeline.py`: `EXAMPLES` L39-45, `REV_EXAMPLES` L46-47, `EXAMPLE_EN` L49-55, `STUDIO_CONTROLLER` L62,
  `playtest_cards(result, lang)` L596-616 (unchanged; result `summary[i]` has `controller`, `runs`, `successes`, `falls`,
  `fall_points[{last_support_m, fell_into, last_floor}]`, `success_sim_s`, `bridge_crossed_runs`, `jumps`; metadata has
  `seed`, `jitter_radius_m`), `playtest_badge` L619-634 (add new helpers after it), `suggest_bridge_fix` L723-731
  (bridge_checks keys: `bridge`, `bridge_length_m`, `river_width_m`, `reaches_both_banks`, `west_end_over_land_m`,
  `east_end_over_land_m`, `min_length_to_reach_both_banks_m`, `proposed_length_m`), `apply_ops` L740. Covered by
  `apps/studio/test_pipeline.py` (`HumanInTheLoopTest.test_badges` L120 shows the summary dict shape).
- `apps/studio/validate_ui5.py`: `MEASURE` L33-80, `CONTRAST` L83-117, `luminance` L120, `wait_idle` L127, `img_loaded`
  L136, `lang` L140; flow L145-232 (button names "Drawing v3-A (curved river, code-drawn)", "Example: Drawing v3-B
  (code-drawn)", ids `#ent-river_1`, `#ent-lake_1`, `#inspector`, `#confirm-forest_1`, `#card-terrain-autumn`,
  `#card-forest-pine`, `#timeline .tl`, `#ambiguous`, `#no-ambiguous`, `#matches-checked`, `#preserved`, `#editor-reason`).
  Keep as history; the successor reuses its JS.
- `apps/studio/validate_r20.py`: selectors L49-104 (`EXAMPLE` button exact, "Fast CV", "Interpret drawing",
  `#confirmations`, `#extend-bridge_1`, "Build world", `#ent-bridge_1`, `#inspector`, "Example: "+EXAMPLE, `#matches-checked`,
  `#preserved`, "Apply patch").
- `demo/build_demo.py`: `SRC_FILES` L23, `FONT_FILES` L24, `manifest_files` L42-57, `ident` L60, `check_tracked` L74,
  `resolve` L95, `run_id` L117, `recorded` L161, `fmt` L176, `build` L209-273 (step dict copy L229, data dict L251-259,
  src/font copy L261-266). Covered by `demo/test_build_demo.py` (`ManifestTest`, `BuildTest`; `NUMBER_RESULT` L13; fonts
  asserted L106; relative-URL regex L124).
- `demo/manifest.json`: top keys `title, subtitle, banner_template, repo_url, run_it_url, requirement, parts,
  controller_note, steps`; steps `draw, interpret, confirm, world, playtest, revise, fall, fix, retest` (fall: 4 artifacts
  video first, 14 facts; retest: 4 artifacts video first, 10 facts).
- `demo/src/index.html` (banner `#recorded-banner`, `#title`, `#subtitle`, `#parts`, `#run-it`, `#stepper`, `#panel`,
  `#prev`, `#counter`, `#next`, `#foot`, `#zoom`), `demo/src/demo.js` (`header()`, `figure()`, `chip()`, `show()`,
  fetch of `data.json`), `demo/src/demo.css` (R-28 parchment). Covered by `demo/validate_demo.py` (checks at L94-170).
- `demo/validate_demo.py`: global checks L95-104 (`light_paper_background` rgb(247, 243, 232), Grenze font checks),
  per-step checks L105-150, nav/zoom/deep-link L152-176; writes `demo/validation/validate_result.json`.
- `.kiro/specs/next-phase/requirements.md`: R-28 block L64-75, R-26 L77, R-27 L86-97 (insert R-29 after R-27, end of file).
  `.kiro/specs/next-phase/tasks.md`: R-28 section L53-73 is the format to follow.
- `docs/ASSETS.md`: "## Fonts (Studio, R-28)" L56-60.
- `scripts/kiro_checks.py`: `TEST_DIRS` includes `apps/studio` and `demo`, so both unit test suites run in the fast checks.
