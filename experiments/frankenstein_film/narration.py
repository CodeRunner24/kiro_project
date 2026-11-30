"""English voice-over for the Sketch World film, synthesized locally with Kokoro (Apache-2.0, no network calls).

    runtime/tts-venv/Scripts/python.exe -u experiments/frankenstein_film/narration.py [--voice bm_george]

Model files: runtime/tts-models/{kokoro-v1.0.onnx, voices-v1.0.bin}
         (https://github.com/thewh1teagle/kokoro-onnx/releases/tag/model-files-v1.0)
Output: runtime/award-evidence/frankenstein-film/v2/vo/<section>.wav and vo.json with each line's duration.
"""
import argparse
import json
from pathlib import Path

import numpy as np
import soundfile as sf
from kokoro_onnx import Kokoro

ROOT = Path(__file__).resolve().parents[2]
MODELS = ROOT / "runtime/tts-models"
OUT = ROOT / "runtime/award-evidence/frankenstein-film/v2/vo"

# One line per film section; cut_film_v2.py starts each section on its line.
LINES = {
    "hook": "This bridge was drawn on paper. Unreal built it, and our tester fell in.",
    "fix": "Lengthen the bridge, run the same test, and it crosses.",
    "title": "This is Sketch World. Draw a level on paper, and we stitch it to life.",
    "studio": "Computer vision measures the ink. SAM and Gemma read what you meant.",
    "worlds": "Every house, stall, well and bridge you draw becomes a real Unreal actor, and a learned tester walks your route through them.",
    "camp": "A night camp, with its tents, campfire and river crossing.",
    "river": "A winding river, and the bridge that has to reach both banks.",
    "parkour": "Even a quick marker sketch: three houses, two stalls and a well.",
    "redraw": "Move a house by hand, then redraw the map. Sketch World keeps your edit.",
    "break": "But a redraw can break a rule. The delivery route now misses the checkpoint by the well.",
    "doctor": "Through MCP, a Kiro agent built this world in the Unreal Editor and ran the playtest itself. Our Level Doctor agent previews the smallest fix, and asks before it changes anything.",
    "retest": "Tested again in Unreal. Same starts, same seed, and the delivery route passes.",
    "kiro": "Built with Kiro. Fifty-five sessions, six autonomous workflows, nearly five thousand agent actions, and over nine hundred hook checks, all steered by our specs and scene contract.",
    "close": "Sketch World. Draw it. Break it. Fix it. It's alive.",
}


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--voice", default="bm_george")
    parser.add_argument("--speed", type=float, default=1.0)
    args = parser.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    tts = Kokoro(str(MODELS / "kokoro-v1.0.onnx"), str(MODELS / "voices-v1.0.bin"))
    record = {}
    for key, text in LINES.items():
        samples, rate = tts.create(text, voice=args.voice, speed=args.speed, lang="en-gb" if args.voice.startswith("b") else "en-us")
        samples = np.asarray(samples, dtype=np.float32)
        nz = np.flatnonzero(np.abs(samples) > 0.01)  # trim leading and trailing silence
        if len(nz):
            samples = samples[max(nz[0] - int(.03 * rate), 0):nz[-1] + int(.12 * rate)]
        path = OUT / f"{key}.wav"
        sf.write(path, samples, rate)
        record[key] = dict(text=text, file=path.name, seconds=round(len(samples) / rate, 2))
        print(f"{key:8} {record[key]['seconds']:5.2f} s  {text}", flush=True)
    (OUT / "vo.json").write_text(json.dumps(dict(voice=args.voice, speed=args.speed, lines=record), indent=2), encoding="utf-8")
    print(f"total {sum(r['seconds'] for r in record.values()):.1f} s of narration", flush=True)


if __name__ == "__main__":
    main()
