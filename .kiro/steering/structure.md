---
inclusion: always
---
# Project structure

- `apps/route_lab/` – local Flask app: draw or upload a red route, preview, run real Unreal test, replay. `runs/` and `uploads/` are git-ignored runtime data.
- `experiments/<name>/` – one folder per experiment: script(s), `README.md`, `RESULTS.html` report, `artifacts/` with raw inputs/outputs and logs. Do not overwrite another experiment's artifacts; start a new folder.
- `unreal/SketchWorld/` – UE C++ project. `Content/Scenes/*.json` are scene contract fixtures; `Source/SketchWorld/SceneDefinition.cpp` is the authoritative parser.
- `demo/` – R-27 recorded browser demo: `manifest.json` (steps, artifacts, JSON-pointer facts), `build_demo.py` (stdlib; builds the static site from git-tracked artifacts into a git-ignored folder such as `demo/_site/`), `src/` (HTML/CSS/JS), `validate_demo.py` (headless Chromium), `validation/` (screenshots and result). Deployed by `.github/workflows/pages.yml`.
- `scripts/kiro_checks.py` – fast checks run by hooks.
- `todos/sketch_world_todo.md` – the living plan; update it with each finished experiment (checked items + honest limits).
- `plans_rules_htmls_documents/` – original planning documents; read-only history.
- `.kiro/` – steering, specs and hooks for Kiro.
