"""Capture overview and player-height Unreal frames of the release benchmark."""

import argparse
from pathlib import Path
import subprocess
import sys
from timeit import default_timer

from tqdm import tqdm

from measure_studio import read, studio


# Cameras for the measured images. Coordinates are in scene meters, then pitch and yaw in degrees.
CASES = {
    "market": ("studio_04_pazar", (53, 42, 1.68, -2, -53)),
    "camp": ("studio_05_gece_kampi_add", (52.4, 42, 1.68, -8, -92)),
    "explore": ("studio_02_kivrimli_nehir", (34.7, 33.45, 1.68, -2, -32)),
}


def capture(scene, output, tag, pose):
    output.mkdir(parents=True, exist_ok=True)
    images = []
    for i, label in enumerate(("baseline", "revision"), 1):
        filename = f"studio_capture_{tag}_{label}.json"
        studio.write_json(studio.SCENES / filename, {**scene, "scene_revision": i, "base_revision": i - 1})
        images.append(filename)
    command = [
        str(studio.UE.with_name("UnrealEditor-Cmd.exe")), str(studio.PROJECT),
        "/Game/SketchWorld/Maps/Demo", "-game", "-RenderOffscreen", "-unattended", "-nop4", "-nosound",
        "-ResX=1440", "-ResY=1080", "-ForceRes", "-NoSplash",
        f"-SketchBaseline={images[0]}", f"-SketchRevision={images[1]}", "-SketchCaptureView=perspective",
        f"-SketchCaptureDir={output}", f"-abslog={output / 'unreal.log'}",
    ]
    if pose:
        command.append("-SketchCapturePose=" + ",".join(map(str, pose)))
    tqdm.write(subprocess.list2cmdline(command), file=sys.stdout)
    start = default_timer()
    with (output / "terminal.log").open("w", encoding="utf-8") as stream:
        subprocess.run(command, check=True, stdout=stream, stderr=subprocess.STDOUT, timeout=180)
    image = output / "baseline_unreal.png"
    if not image.is_file():
        raise RuntimeError(f"No render written. See {output / 'unreal.log'}")
    tqdm.write(f"{tag} | {default_timer() - start:.2f}s | {image}", file=sys.stdout)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("worlds", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--only", choices=CASES, nargs="+")
    parser.add_argument("--camera", choices=("overview", "player"), nargs="+", default=("overview", "player"))
    args = parser.parse_args()
    output = args.output.resolve()
    jobs = [(key, label) for key in (args.only or CASES) for label in args.camera]
    for key, label in tqdm(jobs, desc="Unreal captures", unit="image", file=sys.stdout):
        world, eye = CASES[key]
        revision = max((args.worlds / world).glob("rev_*.json"))
        capture(read(revision), output / f"{key}-{label}", f"{key}_{label}", eye if label == "player" else None)


if __name__ == "__main__":
    main()
