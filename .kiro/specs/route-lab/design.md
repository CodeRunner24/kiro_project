# Design: Route Lab

## Components (`apps/route_lab/`)
| File | Role |
|---|---|
| `server.py` | Flask app on `127.0.0.1:17841`. `Jobs` (single active job, cancel file, status JSON with Windows replace retry). Endpoints: `GET /api/meta`, `POST /api/preview`, `POST /api/photos`, `POST /api/photos/<key>/extract`, `GET /api/photos/<key>/<kind>`, `POST /api/jobs`, `GET /api/jobs/<key>`, `POST /api/jobs/<key>/cancel`, `GET /api/jobs/<key>/<kind>`. Origin check → 403. |
| `route_contract.py` | `preview()`: validate points/scene, simplify (0.20 m), checkpoints, surface/obstacle warnings, `preview_hash`. `RouteError` → 400. |
| `photo_path.py` | `decode` (EXIF, size limits), `detect_frame`, `order_quad`, `thin` (skeleton), `ordered_line`, `extract`. |
| `photo_store.py` | Immutable per-upload folders: original, rectified, mask, skeleton, overlay, extraction.json, meta.json. |
| `worker.py` | Separate process: `UserRouteEnv(SensorEnv)` from `rl_sensor`, runs PPO and/or `ReactiveSensor`, writes `result.json`, `result.png`, `report.html`. |
| `static/` | `index.html`, `app.js` (drawing, preview, jobs, replay), `photo.js` (upload, corners, extraction), `style.css`. |

## Flow
```mermaid
flowchart LR
  D[Mouse draw] --> P[POST /api/preview]
  U[Photo upload] --> X[POST extract: rectify→mask→skeleton→points] --> P
  P --> A[User approves preview_hash]
  A --> J[POST /api/jobs] --> W[worker.py + Unreal NullRHI]
  W --> R[runs/id: route.json, result.json, report.html, logs]
  R --> V[Replay in UI]
```

## Decisions
- A job is bound to `preview_hash`; a changed drawing cannot start with an old preview.
- Photo route only; photo objects/scale OCR are not wired here (see `drawing-interpretation`).
- Runtime data (`runs/`, `uploads/`) is git-ignored.

## Testing
- `test_app.py` (8) and `test_photo.py` (6): contract, stale preview, busy, origin, upload/extract/provenance/immutability, Windows status retry.
- `validate_ui.py`, `validate_edges.py` (Playwright + real Unreal): forward/reverse draw, reload, cancel, import/export, bad file, delayed preview, mobile.
- `verify_preservation.py`: earlier experiment files unchanged by hash.
