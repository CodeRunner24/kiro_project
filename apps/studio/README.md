# Sketch World Studio

One screen for the whole product: drawing → interpretation (Gemma scale note, CV or hybrid SAM 3.1 + Gemma geometry, user corrections) → versioned world → real Unreal render → real RL playtest (frozen PPO + hand-written reference) → second drawing → patch → fix → re-test. A lab notebook on the right logs every real step.

```powershell
./apps/studio/start.ps1        # http://localhost:3017
python apps/studio/validate_ui.py   # real Chromium walk-through, screenshots in apps/studio/validation/
```
Backend logic is `pipeline.py` (no Reflex), reusing `apps/sketch_to_world`, `apps/world_mcp` and the Unreal/RL code. Session data lives in `runtime/` (git-ignored). Needs: Ollama for "Gemma okusun", the SAM env on D: for hybrid mode, built Unreal project for render/playtest.

Validated 19 Nov 2026 (one run): Kroki 2 → CV interpretation 0.5 s → world r1 → manual roof edit → playtest both controllers crossed → Kroki 2-B revision (river 6.78 → 18.72 m) → playtest both fell → suggested bridge fix → playtest both crossed. No page errors.
