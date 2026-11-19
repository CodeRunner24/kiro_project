# Requirements: Studio experience (R-18)

Builds on R-01, R-04, R-07, R-08.

## Introduction
Studio (Reflex, port 3017) is a 3,500 px Turkish form today. Judges read English and the demo video is English. This spec makes Studio one screen, English first, with a Turkish toggle, and links every pane to the same selected entity.

## Requirement 18 — One-screen Studio (R-18)
**User story:** As a user, I want to see my drawing, the world, the selected object and the revision history on one screen.

#### Acceptance criteria
1. Studio SHALL show a stepper; the drawing with a clickable overlay on the left; a large world view (render, video or editor capture) in the center; an inspector on the right (provenance in a tooltip, plus the notebook); and a revision timeline with playtest badges at the bottom.
2. Selecting an entity in any pane SHALL select it in the others.
3. The UI SHALL default to English with a TR toggle; the old `validate_ui*.py` scripts SHALL click TR first.
4. WHEN a revision has ambiguous identity matches (R-14) THEN Studio SHALL ask the user to confirm them before applying.
5. Studio SHALL offer "Show in Unreal Editor" (R-15), "Play it yourself" (R-16) and a tester choice (R-17).
6. The fix button SHALL run the existing `suggest_bridge_fix` and be labelled "Suggest fix"; Studio cannot drive the Kiro agent, so it SHALL show the equivalent MCP call for Kiro.
7. The Studio playtest default SHALL stay `both` unless `both_jump` does at least as well as `both` on the 3 drawing worlds and on drawing_v3 (one deterministic run each).
8. The Reflex badge SHALL be hidden.
9. `python apps/studio/validate_ui4.py` SHALL exit 0 in Chromium with no page errors and save screenshots.
