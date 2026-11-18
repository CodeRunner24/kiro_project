---
inclusion: always
---
# Tech stack and commands

- Windows 11, PowerShell. GPU RTX 5070 Ti (16 GB VRAM), ~32 GB RAM. Large models and downloads go to the D: drive, not C:.
- Python 3.11. Root deps: `requirements.txt`; Route Lab: `apps/route_lab/requirements.txt` (Flask, OpenCV, SB3 via rl_path).
- Unreal Engine 5.8.4 + Visual Studio 2022 C++, project `unreal/SketchWorld` (see its README for build/run).
- Local vision model: Ollama `gemma4:12b`. Unload it from VRAM after experiments (`ollama stop gemma4:12b`).
- RL: Gymnasium + Stable Baselines3 PPO over a local TCP bridge to `SketchRLComponent` in Unreal.

## Checks
- Fast checks (scene contract + all Python unit tests, ~8 s): `python scripts/kiro_checks.py`
- Only scenes: `python scripts/kiro_checks.py --scenes`; only tests: `--tests`.
- Unit tests run per folder because imports are local: `cd <dir>; python -m unittest discover -p "test_*.py"`.
- Unreal automation tests and RL runs are slow; run them only when engine code or RL code changes, never from a save hook.
