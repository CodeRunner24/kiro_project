# Design: Studio experience

## Decisions (from the overnight plan, section 1)
- **Studio playtest default:** stays `both`, unless `both_jump` does at least as well as `both` on the 3 drawing worlds and on drawing_v3 (one deterministic run each). MCP `run_playtest(controller="both")` never changes. The Studio fix button runs the existing `suggest_bridge_fix` and is labelled "Suggest fix". Studio cannot drive the Kiro agent, so the button shows the equivalent MCP call for Kiro.

## Layout
| Area | Content |
|---|---|
| Top | stepper: Draw → Interpret → World → Test → Revise; EN/TR toggle |
| Left | drawing with clickable entity overlay (`pipeline.overlay`) |
| Center | world view: Unreal render, playtest video or editor capture |
| Right | inspector: type, material, size, provenance tooltip; notebook |
| Bottom | revision timeline with playtest badges |

All non-UI logic stays in `apps/studio/pipeline.py` (testable); `studio/studio.py` is UI only, with background events for long jobs.

## Testing
- `validate_ui4.py` Chromium walk-through (EN), old scripts click TR first; pipeline unit tests in kiro_checks.
- R-28 (look and layout, `.kiro/specs/next-phase/tasks.md`): `validate_ui5.py` runs the ui4 flow and measures the theme, layout and WCAG AA contrast in EN and TR.
