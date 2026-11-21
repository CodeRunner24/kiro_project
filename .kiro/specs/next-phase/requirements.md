# Requirements: Next phase (after the overnight workflow)

Covers R-20 … R-29. Starts after the `sketch-world-overnight` workflow (R-12 … R-19) has finished. Context and the assessment these come from: `notes.md` in this folder (kept as written).

## Introduction

The overnight run builds curved rivers, outlines, identity matching, the game layer and world look, the live editor link, playtest report v2 and the one-screen Studio. This spec records what remains for a winning submission.

**Order set by the user:** improve the product first (R-20, R-23, R-24, R-25 and whatever the overnight run left open). The real hand-drawing evaluation (R-21) and the demo video (R-22) are done last, in the final days before the deadline (5 Dec 2026 01:00 Turkey time).

## Requirement 20 — Bridges come out too short (R-20)

**User story:** As a user, when I draw a bridge across a river, I want the Unreal bridge to reach both banks, so the tester does not fall off a bridge I drew correctly.

**Observation (user, 19 Nov 2026):** generated bridges are generally too short. The cause is not yet known. Candidates to check: the SAM/CV mask loses the bridge ends where they overlap the river or bank colour; the min-area box shortens a tilted deck; river slicing in Unreal cuts into the deck ends; the 2D precheck and the engine disagree on where land starts; the drawn bridge is in fact short.

#### Acceptance criteria
1. Before any fix, bridge length error SHALL be measured against known truth on every code-drawn fixture with a bridge (extracted length vs drawn length, west/east overhang over land). The extraction step, the scene JSON and the Unreal build SHALL be compared separately, so the step that shortens the bridge is identified. Results SHALL state run count and inputs.
2. WHEN a drawn bridge visually spans the river but an extracted end stops short of a bank (or within a small margin of it) THEN the system SHALL flag it with `needs_confirmation` and reason `bridge_end_short_of_bank`, and SHALL offer the user "extend to reach both banks" with the proposed length. It SHALL NOT lengthen the bridge silently: a short bridge may be the user's intent (the revision test scenes depend on one).
3. WHEN the user accepts THEN the change SHALL be stored as a user choice with provenance, preserved across later drawing revisions like other user overrides.
4. The Unreal bridge SHALL rest on land at both ends when its length reaches the banks: a deck trace at each end SHALL hit terrain, verified by an automation test.
5. After the fix, the same measurement as criterion 1 SHALL be repeated and both results reported side by side, plus a real playtest on each affected scene.
6. The Level Doctor agent and `world-tools.md` SHALL use the same rule: propose a length from `min_length_to_reach_both_banks_m` plus a stated margin, and show the preview before applying.

## Requirement 21 — Real hand drawings and phone photos (R-21, final days)

**User story:** As a judge, I want to see the system work on a real drawing on paper, because that is the product's promise.

#### Acceptance criteria
1. The user SHALL provide 2–3 real hand drawings with a legend and the size note, photographed with a phone. Nothing synthetic SHALL be presented as one of these.
2. Each SHALL be measured with the same pipeline and metrics as the synthetic sets, with truth taken from the user's own annotation or measured on the paper, kept separate from model output.
3. Failures found SHALL be fixed or listed as known limits; the synthetic results SHALL stay reported separately.

## Requirement 22 — Demo video (R-22, final days)

**User story:** As a judge, I want a clear video under 3 minutes that shows the full loop working.

#### Acceptance criteria
1. The video SHALL follow `docs/DEMO_SCRIPT.md` (updated to the final product), be under 3 minutes, in English, uploaded publicly to YouTube, with no copyrighted music.
2. Every shot SHALL be a real recording; every number on screen SHALL trace to a run ID in the repo.
3. The key moment SHALL be shown: widen the river on paper → the tester falls in → Kiro lengthens the bridge through MCP → the same tester crosses.

## Requirement 23 — "Functional application" for the submission (R-23)

**User story:** As a judge without a 16 GB GPU and Unreal 5.8, I want a way to see or try the application.

#### Acceptance criteria
1. A decision SHALL be recorded among: repo + video only; a packaged Windows build; a Studio demo mode that replays recorded real runs (clearly labelled as recorded). The reasoning SHALL be written down.
2. Whatever is chosen SHALL be tested on a clean path (fresh clone, documented steps) before submission.

## Requirement 24 — The "why RL" answer in the product and write-up (R-24)

**User story:** As a judge, I want to understand what the learned tester adds over NavMesh or a script.

#### Acceptance criteria
1. The README and write-up SHALL state, with the measured numbers: the tester acts through physics and sensors like a player; it runs on any drawn world without per-level code; it learned a new mechanic (jump) from demonstrations; and that it matches but does not beat the hand-written reference.
2. The goal-only exploration experiment (postponed from R-17) SHALL stay an open item; it MAY be run if time allows, with a held-out set hashed before training.

## Requirement 25 — Position against prior work (R-25)

#### Acceptance criteria
1. The write-up SHALL name Sketch2Scene (arXiv 2408.04567) and state the difference: revisions that keep manual edits, a learned tester on every revision, and an agent that repairs the world through MCP, all local.

## Requirement 28 — Light "Frankenstein lab" theme and layout fixes for Studio (R-28)

**User story:** As a judge, I want the first screen to say "a monster stitched from parts" within seconds, while staying easy to read.

**User decision (19 Nov 2026):** a Frankenstein theme, but **light, not dark**: a bright lab look, not a dark horror page. Starts after the overnight workflow has pushed (it touches the same Studio files).

#### Acceptance criteria
1. The Studio SHALL use a light palette (e.g. parchment/pale lab-paper background, lab-green accents, bolt-grey and a little electric blue), with Frankenstein cues used sparingly: stitched card borders, bolt/rivet details, a lightning motif on the stepper's active step, a display font for section titles only. Body text, tables and numbers SHALL stay plain and high-contrast (WCAG AA for text).
2. The header SHALL show the chimera idea at a glance: each part (CV, SAM 3.1, Gemma, Unreal, PPO, Kiro MCP) as a stitched-on piece, lighting up when its step is running or has produced a real result.
3. Layout fixes found on the 19 Nov validation screenshots: page height reduced so World and Revise are reachable without long scrolling; the playtest table does not cut columns ("jump") or wrap headers awkwardly; variant cards are larger with labels on one line ("Cobblestone"); the empty world view shows a helpful first-step state instead of a large blank area.
4. No data or behaviour change: the same pipeline calls, the same labels for learned vs hand-written controllers and for synthetic inputs.
5. Chromium validation (validate_ui4 or a successor) SHALL pass with no page errors, and before/after screenshots SHALL be saved; EN and TR both checked.

## Requirement 26 — Blog post on dev.to (R-26, final days)

**Context:** the Bonus Blog Prize goes to the 100 highest-scoring eligible submissions that include a public blog post about Kiro. The post must say it is written for the Kiroween 2026 hackathon and must be published during the submission period (before 4 Dec 2026, 14:00 PT = 5 Dec 01:00 Turkey time).

#### Acceptance criteria
1. A public post on dev.to SHALL state that it is written as part of the Kiroween 2026 hackathon and SHALL be published before the deadline. Its URL SHALL go into the Devpost submission form.
2. The post SHALL be about Kiro: how specs, steering, hooks, MCP (our server and Unreal Editor's own), the custom agent and workflows were used, with concrete examples from this repo.
3. Every number in the post SHALL match the README and trace to a run in the repo. The same evidence rules apply as for the README (nothing synthetic called real, no scripted controller called RL).

## Requirement 27 — Recorded demo mode in the browser (R-27)

**User story:** As a judge without Unreal 5.8 and a 16 GB GPU, I want to click through the product in my browser and see real results.

**Context:** judges may score from the video and description alone, and most cannot install this project. This is the preferred answer to R-23's "functional application" question.

#### Acceptance criteria
1. A demo mode SHALL let a judge walk the full loop in a browser without Unreal, GPU, SAM or Ollama: drawing → interpretation → choices/confirmations → world → playtest → revision → fall → Kiro fix → re-test.
2. Every step SHALL show artifacts from real recorded runs: renders, RL videos, playtest JSON, revision diffs, MCP session logs. No result SHALL be generated or invented for the demo.
3. The UI SHALL label the mode clearly, e.g. "Recorded demo: results from real runs on <date>, run IDs shown", and SHALL show the run ID next to each result.
4. It SHALL be reachable through a public URL (static hosting is acceptable) and SHALL be tested from a fresh browser session before submission. The URL SHALL go into the Devpost form.
5. The README SHALL explain both modes: the recorded demo (anyone), and the full local install (Windows, UE 5.8.4, 16 GB GPU).

## Requirement 29 — Frankenstein "monster lab" interface for Studio and the recorded demo (R-29)

**User story:** As a judge, I want the app to look like Frankenstein's lab at first glance and to be simple: one step at a time, one button, a plain answer.

**User decisions:**
- 19 Nov 2026 feedback on the R-28 Studio: it does not look like Frankenstein, and the interface is far too complicated. The earlier decision stays: light, not dark.
- Phase 1 choice (quoted in `docs/design/ui_concepts_r29/README.md`, section "Chosen"): mix **M** of the three concepts: B's big friendly monster whose body parts show the status, with the result in its speech bubble; A's light tiled lab with the copper pipe and step bulbs; C's crossing meter (needle from 0/10 to 10/10) with the k/N text; not C's dark slate wall. Apply it to both the Studio and the recorded demo. Mockups: `docs/design/ui_concepts_r29/m_1_start.png`, `m_2_result.png`, `m_3_fix.png`.

#### Acceptance criteria
1. Look: a light tiled lab wall (`#EEF2E6`), a white header with a copper pipe and four step bulbs (Draw / Bring to life / Test / Fix), and the monster whose body parts are the six technologies (hand = your drawing, eyes = computer vision, brain = Gemma 4 + SAM 3.1, heart = Unreal Engine 5.8, legs = PPO tester, arms = Kiro MCP tools) and show their status (grey = not run, green = done, yellow = running, red = the last test failed). Creepster SHALL be used only for the title and "It's alive!", Fredoka for the UI text and numbers, Patrick Hand for the speech bubble. Text SHALL meet WCAG AA.
2. Simplicity: one step on screen at a time with one primary action; no disabled button on the main screen except the R-14/R-12 "Apply patch" gate; each screen fits 1600 × 1000 with the Lab notes closed; the result is a plain sentence in the monster's bubble; technical details (run IDs, seed, jitter, tables, inspector, timeline, advanced controls) are in a "Lab notes" expander that is closed by default.
3. The playtest result SHALL show the crossing meter (needle at k of N of the learned tester) with the k/N text and one line per tester: learned tester (PPO) and hand-written reference, not RL.
4. The recorded demo SHALL use the same design: its nine recorded steps grouped under the four bulbs, the "Recorded demo" banner always visible, run IDs, recorded dates and JSON pointers in the Lab notes, and every shown value read from a JSON pointer into a git-tracked recorded artifact.
5. No pipeline behaviour or data change (additive pure helpers only). Every evidence label SHALL be kept: learned PPO vs hand-written reference "not RL"; synthetic inputs labelled synthetic, not hand drawings; the "Recorded demo" banner and run IDs; the Studio does not run the Kiro agent; the bridge check is a 2D precheck; k/N applies to this world and route only.
6. The Studio SHALL keep EN/TR; the demo stays English, as in R-27.
7. Fonts and images SHALL be free (OFL/CC0 or drawn in this repository), with licences listed in `docs/ASSETS.md`.
8. `apps/studio/validate_ui6.py` (EN and TR, including fall → fix → re-test) and `demo/validate_demo.py` SHALL pass with no page errors, and after screenshots SHALL be saved.
## Requirement 30 — Paper to world: one command from paper photos to a tested world, hand-placed tree kept (R-30)
**User story:** As a user, I want to draw a map on paper, photograph it, get a tested Unreal world, redraw the same paper and see the world change while the tree I placed by hand stays.
**User decisions:** 21 Nov 2026: the final push builds paper-to-world first; real photos come from the user (U1), until then the runner uses the code-drawn pairs. Links R-21, R-03, R-04.
#### Acceptance criteria
1. `WorldStore.place_entity(world, type, center_m, variant, size_m)` SHALL store a user-placed tree (`forest` with `tree_points_m=[[x, y]]`, 3 × 3 × 6 m by default) or rock in `placed.json` with `source: manual_add` and provenance (time, tool or script). `effective()` SHALL append it; `base()` and `revision.diff` SHALL never include it, so a drawing revision cannot delete it.
2. A point on water, in a house or outside the playable area (`playtest.start_problem`), an id clash or a contract violation SHALL be rejected with a ToolError; `apply_scene_patch` ops on a placed id SHALL be rejected ("placed by the user").
3. The MCP tool `place_entity(world, type, center_m, variant)` SHALL exist, be in the Level Doctor's `ask` list and be documented in `.kiro/steering/world-tools.md`.
4. `python -u experiments/paper_to_world/run.py --code-drawn` SHALL run each pair v1 → world → placed tree → playtest (both_jump, 10 runs, seed 0) → Unreal render → v2 → diff + apply → tree check in the effective scene and the render fixture → playtest → render, and write `run.json` (input sha256, job IDs, k/N per controller, seed, wall times, `tree_survived`). A failure SHALL be recorded, not hidden.
5. `--inbox` SHALL read `inbox/<name>/v1.*`, `v2.*`, `info.json`; an empty inbox or a missing `world_m` SHALL stop with instructions, never with a guessed world size. Code-drawn inputs SHALL be labelled "code-drawn, not a hand drawing or photo".
6. `cd apps/world_mcp; python -m unittest discover -p "test_*.py"` SHALL pass with tests for: tree survives a river-widening patch and a revert, tree on water rejected, patch on a placed id rejected, MCP tool listed. `python scripts/kiro_checks.py` SHALL pass.
## Requirement 31 — Ghost runners and training time-lapse (R-31)
**User story:** As a judge, I want to see the RL tester's recorded runs at once and how the jump was learned, so "10/10" becomes visible.
#### Acceptance criteria
1. `ASketchGhostReplay` SHALL replay recorded playtest traces (`-SketchGhosts=<json>`) as NoCollision translucent mini-characters, log `SketchGhost <label> <result> at <t>`, and be covered by the automation test `SketchWorld.MVP.GhostReplay`; `mvp.ps1 Build` and `Test` SHALL pass.
2. Replays SHALL refuse to render unless the rebuilt scene's sha256 equals the recorded `metadata.scene_sha256`; the r2 replay log SHALL show the recorded falls and r3 the recorded successes; captions SHALL say "Replay of N recorded runs, job <id>", not new runs.
3. The training time-lapse SHALL use real checkpoints with 10 NullRHI runs each (seed 0) and label that the jump was learned by behaviour cloning of the hand-written reference, then PPO.
4. Both mp4 files SHALL exist with ffprobe duration > 0; README and RESULTS.html SHALL give job IDs, seeds, wall times and frame counts.
## Requirement 32 — Kiroween theme: night, haunted, "It's alive!" (R-32)
**User story:** As a judge, I want a drawn moon to turn the world to night and "haunted" to bring spooky trees and pumpkins, with a lightning flash when the world comes alive.
#### Acceptance criteria
1. Optional `time_of_day` `day|night` and variant `haunted` (terrain/meadow, forest) SHALL be in both parsers with the same rule order and messages and negative self-test cases.
2. A moon (round yellow component) SHALL become `time_of_day: night` with provenance; legend labels night/moon/gece and haunted/spooky/perili SHALL map on the hybrid path only.
3. Unreal night SHALL dim the sun, lower the sky light and raise fog, and day SHALL restore them; haunted SHALL keep the collision of the normal forest (automation test).
4. Studio and demo SHALL show a lightning flash (≤ 1.2 s, off with `prefers-reduced-motion`) and "It's alive!" when the world is built; `validate_ui6.py` SHALL pass with 0 page errors.
5. The playtest k/N of the night+haunted world SHALL equal the day world's for the same scene (both_jump, 10 runs, seed 0).
## Requirement 33 — Race the tester (R-33)
**User story:** As a player, I want to race the trained tester's recorded run in "Play it yourself".
#### Acceptance criteria
1. With `-SketchRace` the ghost of the learned `ppo_jump` run 0 of the current revision SHALL start at the player's first movement input; the log SHALL contain `SketchRace player=<s|dnf> ghost=<s|fell> winner=<player|tester|none>`; `RaceWinner` SHALL have an automation test.
2. The Studio button "Race the tester" SHALL appear only when the current revision has a playtest; the smoke run with `-SketchWalkProbe` SHALL be labelled "scripted walk probe, not a person".
## Requirement 34 — Kiro fixes it: a real Kiro IDE session following Level Doctor (R-34)
**User story:** As a judge, I want to see Kiro inspect a failing world, propose the fix, ask, apply and re-test through the sketch-world MCP tools.
#### Acceptance criteria
1. `experiments/kiro_level_doctor/artifacts/session.jsonl` SHALL hold every call and response: inspect → playtest (fall, k/10) → preview → user approval → apply → playtest (k/10) with job IDs.
2. The fix SHALL be applied only after the user's approval; the label SHALL say "Kiro IDE workflow agent following the Level Doctor instructions"; `docs/LEVEL_DOCTOR_SESSION.md` SHALL give the chat script for the user's recording.
## Requirement 35 — Submission packaging (R-35)
**User story:** As the owner, I want the repository ready to submit: correct licence, Devpost text, Kiro write-up and consistent numbers.
#### Acceptance criteria
1. LICENSE SHALL be the standard MIT text (third-party notes moved to README); GitHub SHALL then detect MIT.
2. `docs/DEVPOST.md`, `docs/KIRO.md` and README SHALL quote the same test counts from one fresh `python scripts/kiro_checks.py` run, with measured numbers, run IDs and honest limits.
3. `docs/USER_TODO.md` SHALL list what only the user can do (paper photos, Level Doctor recording, race recording, video, making the repo public).
