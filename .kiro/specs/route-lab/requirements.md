# Requirements: Route Lab (draw or photograph a route, test it in Unreal)

Covers the user-facing part of R-05/R-06 and the route part of R-01.

## Introduction
A local web app where the user draws a route with the mouse or uploads a paper photo with a red route, previews it in meters, approves it, and runs the real Unreal test with the trained policy and/or the sensor controller, then replays the result.

## Requirement 1 — Draw and preview
#### Acceptance criteria
1. WHEN the user draws THEN pen points SHALL map directly to meters (1000 × 750 canvas → 100 × 75 m); loops and backtracking SHALL keep their order.
2. WHEN previewing THEN the app SHALL show meter points and ordered checkpoints and warn if the route crosses water or an obstacle, without rewriting the route.
3. WHEN the drawing or settings change THEN the old preview SHALL be invalid; a late stale preview response SHALL NOT overwrite the new drawing.
4. WHEN the start is not walkable THEN the preview SHALL be rejected.

## Requirement 2 — Photo route
#### Acceptance criteria
1. WHEN a JPG/PNG/WebP up to 10 MB / 20 MP is uploaded THEN EXIF orientation SHALL be applied.
2. WHEN the map frame is found THEN it SHALL be used; otherwise the user SHALL mark four corners. A random paper/route bbox SHALL NOT be used as the world boundary.
3. WHEN extracting THEN the pipeline SHALL be rectify → red mask → skeleton → ordered points, by CV only (no model call).
4. IF there are several red strokes, branches, crossings or a closed loop THEN extraction SHALL be rejected as ambiguous.
5. The left end SHALL be the default start and the user SHALL be able to reverse direction.
6. WHEN a route comes from a photo THEN the photo SHA-256 and point hash SHALL be stored in the route record; each extraction SHALL be immutable.

## Requirement 3 — Run the real test
#### Acceptance criteria
1. WHEN approved THEN the app SHALL run PPO, the sensor controller, or both on real Unreal physics; the start SHALL be exactly the user's first point.
2. Only one test SHALL run at a time; cancel SHALL work during engine startup and running.
3. WHEN the page reloads THEN the running or finished test SHALL be restored.
4. WHEN finished THEN success, fall and timeout SHALL be shown separately, with replay, JSON, PNG, HTML report and full terminal log in `runs/<id>/`.
5. No training or model file writes SHALL happen from the app.

## Requirement 4 — Security
1. The server SHALL listen on localhost only and reject cross-origin API requests.

## Requirement 5 — Open
1. Choose world size/scene generated from the user's own drawing instead of the fixed 100 × 75 m scene.
2. Live 3D viewport.
3. Phone access (LAN) — not enabled.
