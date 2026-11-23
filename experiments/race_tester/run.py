"""R-33 race the tester: smoke run of the race mode (-SketchGhosts + -SketchRace) in a rendered Unreal -game window.

The 'player' here is the scripted walk probe (-SketchWalkProbe, in race mode it walks the drawn route point by point):
a scripted stand-in, not a person and not RL. The ghost is ppo_jump run 0 of the recorded r3 playtest job (a replay of a
recorded run, not a new run), written by apps/studio/pipeline.race_ghost, the same code the Studio button uses.
A real race needs the user at the keyboard (U3).
    python -u experiments/race_tester/run.py
Outputs artifacts/: ghost.json, race.json, race_lines.log, result_frame.png, start_frame.png; frames/ and engine*.log stay local.
"""
import json
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "apps/studio"))
import pipeline  # noqa: E402

JOB = ROOT / "experiments/playtest_report_v2/artifacts/drawing_rev_b_r3/bc13ea0addc646198101b477b041df22"
FIXTURE = "ghost_runners_r3"  # committed by R-31: drawing 2-B r3 as r1/base 0, scene sha256 checked there against this job
RACE_LINE = re.compile(r"SketchRace player=(\S+) ghost=(\S+) winner=(\S+)")
KEEP = re.compile(r"SketchRace|SketchGhost|SketchGoal|WALK_PROBE")


def main():
    out = HERE / "artifacts"; frames = out / "frames"
    frames.mkdir(parents=True, exist_ok=True)
    result = json.loads((JOB / "result.json").read_text(encoding="utf-8"))
    doc = pipeline.race_ghost(result, JOB.name)
    doc["record_dir"] = str(frames)
    ghost = out / "ghost.json"; ghost.write_text(json.dumps(doc, separators=(",", ":")), encoding="utf-8")
    t = time.time(); crashes = []; text = ""
    for attempt in range(1, 4):
        for old in frames.glob("frame_*.png"):
            old.unlink()
        log = out / "engine.log"
        cmd = [str(pipeline.UE), str(pipeline.PROJECT), "/Game/SketchWorld/Maps/Demo", "-game", "-windowed", "-ResX=1280", "-ResY=720",
               "-WinX=60", "-WinY=60", "-ForceRes", "-unattended", "-nosound", "-nop4", "-nosplash", "-NoVSync", "-benchmark", "-fps=30",
               f"-SketchBaseline={FIXTURE}.json", f"-SketchRevision={FIXTURE}.json", f"-SketchGhosts={ghost}", "-SketchRace",
               "-SketchWalkProbe", f"-abslog={log}"]
        try:
            code = subprocess.run(cmd, timeout=300).returncode
            text = log.read_text(encoding="utf-8", errors="replace") if log.exists() else ""
            if "SketchRace done" not in text:
                raise RuntimeError(f"no 'SketchRace done' line (exit {code})")
            break
        except (RuntimeError, subprocess.TimeoutExpired, OSError) as exc:
            # rendered UE 5.8 sometimes hits a RenderGraph assertion: keep that log and retry (record.py pattern)
            if log.exists():
                log.replace(out / f"engine_crash_attempt{attempt}.log")
            crashes.append(dict(attempt=attempt, error=repr(exc))); print(f"attempt {attempt} failed: {exc!r}", flush=True)
    else:
        (out / "race.json").write_text(json.dumps(dict(result="run_failed", crashes=crashes), indent=2), encoding="utf-8")
        sys.exit("all race attempts failed")
    wall = round(time.time() - t, 1)
    lines = [ln.split("LogTemp: Display: ")[-1].strip() for ln in text.splitlines() if KEEP.search(ln)]
    (out / "race_lines.log").write_text("\n".join(lines) + "\n", encoding="utf-8")
    got = sorted(frames.glob("frame_*.png"))
    if got:
        shutil.copy(got[0], out / "start_frame.png"); shutil.copy(got[-1], out / "result_frame.png")
    m = RACE_LINE.search(text)
    run0 = next(r for r in result["results"] if r["controller"] == "ppo_jump" and r["run"] == 0)
    rec = dict(job=JOB.name, world="drawing_rev_b", revision=3, fixture=FIXTURE, ghost="ppo_jump run 0 (learned BC+PPO), replay of a recorded run",
               ghost_recorded_result=run0["result"], seed=result["metadata"]["seed"],
               player="scripted walk probe (AddMovementInput along route_m), not a person and not RL",
               race_line=m.group(0) if m else None, player_s=m.group(1) if m else None, ghost_s=m.group(2) if m else None,
               winner=m.group(3) if m else None, frames=len(got), wall_s=wall, engine_crashes_before_success=crashes,
               note="smoke run of the race mode; a real race needs the user (U3); one run, not a measurement of people")
    (out / "race.json").write_text(json.dumps(rec, indent=2), encoding="utf-8")
    print(json.dumps({k: rec[k] for k in ("race_line", "frames", "wall_s")}), flush=True)
    if not m:
        sys.exit("no SketchRace result line")


if __name__ == "__main__":
    main()
