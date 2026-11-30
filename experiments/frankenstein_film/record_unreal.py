"""Record the exact Studio scene through authored Unreal camera paths."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
from timeit import default_timer

import numpy as np
from tqdm import tqdm

HERE = Path(__file__).resolve().parents[2] / 'runtime/award-evidence/frankenstein-film'  # recorded takes and edits
ROOT = Path(__file__).resolve().parents[2]
for folder in ('apps/world_mcp', 'experiments/rl_sensor', 'experiments/rl_path'):
    sys.path.insert(0, str(ROOT / folder))
import pilot
from playtest_worker import InlineSceneEnv
from stable_baselines3 import PPO
from world_store import scene_sha256

STEP = 8 / 60
BASE = ROOT / 'unreal/SketchWorld/SketchWorld.uproject'  # cinematic camera + backdrop live in the main project
FFMPEG = shutil.which('ffmpeg')
FFPROBE = shutil.which('ffprobe')
POLICY = ROOT / 'experiments/rl_sensor/artifacts/policy.zip'
read = lambda p: json.loads(p.read_text(encoding='utf-8'))


def shot(name, seconds, fov, eye_start, eye_end, look_start, look_end=None, track_tester=False):
    return dict(name=name, seconds=seconds, fov=fov, eye_start=eye_start, eye_end=eye_end,
                look_start=look_start, look_end=look_end or look_start, track_tester=track_tester)


house = {**shot('house-match', 3.1, 54, [1.3, -3.6, 5.7], [2.9, -1.8, 5.5], [10.6, 11.4, 1.8]), 'fov_end': 48,
         'orbit': dict(center=[10.6, 11.4, 1.6], radius_start=15, radius_end=12, height_start=7, height_end=4.5, angle_start=215, angle_end=250)}
plan = {
    'original': [
        {**shot('flight', 3.2, 68, [12, 19, 35], [29, 25, 28], [43, 32, 0], [48, 37, 0]), 'fov_end': 58, 'ease': 'cubic',
         'eye_path': [[6, 70, 40], [18, 40, 30], [29, 25, 24]], 'look_path': [[40, 28, 0], [46, 34, 0]]},
        shot('street', 3.45, 66, [-5, -2.1, 2.65], [-3.3, -2.4, 1.75], [1.9, .1, .45], track_tester=True),
        house,
    ],
    'hand-edit': [house],
    'house-original': [house],
    'house-edit': [house],
    'redraw': [
        house,
        {**shot('side-track', 4.1, 60, [1.5, -5.3, 1.7], [-2, -4.25, 1.3], [.4, .0, .32], track_tester=True), 'follow_heading': True,
         'eye_path': [[1.5, -6.0, 2.4], [-1.0, -5.0, 1.9], [-3.0, -3.6, 1.8]], 'look_path': [[.8, 0, .5], [.8, 0, .7]]},
        {**shot('final-run', 4.4, 64, [-6.3, 2.15, 3.3], [-4.1, 1.1, 2.5], [2.2, .1, .62], track_tester=True), 'follow_heading': True, 'fov_end': 56},
        shot('past-stalls', 3.65, 57, [45, 31, 2.4], [52.0, 31.5, 1.95], [61, 42, 1.35], [63, 40, 1.35]),
        shot('courtyard-rise', 4.0, 61, [48, 24, 7], [45, 19, 26], [61, 40, 1], [53, 36, .2]),
    ],
    'smoke': [
        shot('smoke-flight', .8, 53, [20, 7, 26], [23, 8, 24], [31, 19, 0]),
        shot('smoke-tracking', .8, 65, [-4, -3, 2], [-3, -2, 2], [1, 0, .5], track_tester=True),
    ],
}


class CinemaTransport(pilot.UnrealTransport):
    engine_hz = 60
    frames_per_action = 8

    def __init__(self, out, shot_file, size):
        frames = out / 'frames'
        frames.mkdir(exist_ok=True)
        width, height = size
        engine, project, native_popen = pilot.ENGINE, pilot.PROJECT, pilot.subprocess.Popen

        def capture(args, **kwargs):
            args = [a.replace('-fps=30', '-fps=60') for a in args if a != '-NullRHI']
            args += ['-RenderOffscreen', '-ForceRes', f'-ResX={width}', f'-ResY={height}', '-SketchRecord60',
                     f'-SketchRecordDir={frames}', f'-SketchFilmPlan={shot_file}',
                     '-ExecCmds=r.ScreenPercentage 100,r.MotionBlurQuality 0,r.Tonemapper.Sharpen .4']
            print('UNREAL CAMERA COMMAND:', subprocess.list2cmdline(args), flush=True)
            return native_popen(args, **kwargs)

        pilot.ENGINE = engine.with_name('UnrealEditor.exe')
        pilot.PROJECT = BASE
        pilot.subprocess.Popen = capture
        try:
            super().__init__(output_dir=out)
        finally:
            pilot.ENGINE, pilot.PROJECT, pilot.subprocess.Popen = engine, project, native_popen


def record(revision, source, tries):
    shots = plan[revision]
    duration = sum(s['seconds'] for s in shots)
    size = (960, 540) if revision == 'smoke' else (1920, 1080)
    doc = read(source)
    scene = {**doc, 'scene_revision': 1, 'base_revision': 0}
    route = np.asarray(scene['route_m'])
    model = PPO.load(POLICY, device='cpu')
    crashes = []
    for attempt in range(1, tries+1):
        out = HERE / 'unreal' / revision / f'take-{attempt}'
        out.mkdir(parents=True, exist_ok=False)
        shot_file = out / 'shot-plan.json'
        shot_file.write_text(json.dumps(shots, indent=2), encoding='utf-8')
        started = default_timer()
        try:
            tr = CinemaTransport(out, shot_file, size)
            try:
                env = InlineSceneEnv(tr, route, np.array(pilot.resample(route)), json.dumps(scene, separators=(',', ':')))
                obs, _ = env.reset(seed=0)
                steps = int(np.ceil(duration / STEP)) + 2
                info = {}
                completed = False
                for _ in tqdm(range(steps), desc=f'{revision} Unreal', unit='policy step', file=sys.stdout):
                    action = np.zeros(2) if completed else model.predict(obs, deterministic=True)[0]
                    obs, _, success, timeout, last = env.step(action)
                    if (success or timeout) and not completed:
                        info = last
                        completed = True
            finally:
                tr.close()
            log = (out/'engine.log').read_text(encoding='utf-8', errors='replace')
            marks = [(name, int(n)) for name, n in re.findall(r'SketchFilm ([-\w]+) starts at capture frame (\d+)', log)]
            frames = sorted((out / 'frames').glob('frame_*.bmp'))
            assert [s['name'] for s in shots] == [name for name,_ in marks], marks
            assert frames and frames[0].name == 'frame_00000.bmp' and abs(len(frames) - duration * 60) <= 3, len(frames)
            mp4 = out / 'take.mp4'
            subprocess.run([FFMPEG, '-v', 'error', '-y', '-framerate', '60', '-i', str(out/'frames/frame_%05d.bmp'),
                            '-c:v', 'h264_nvenc', '-preset', 'p6', '-tune', 'hq', '-cq', '15', '-pix_fmt', 'yuv420p', str(mp4)], check=True)
            probe = json.loads(subprocess.check_output([FFPROBE, '-v', 'error', '-select_streams','v:0','-show_streams','-of','json',str(mp4)]))['streams'][0]
            assert (probe['width'],probe['height'],probe['r_frame_rate'],int(probe['nb_frames'])) == (*size, '60/1', len(frames)), probe
            digest = hashlib.sha256(mp4.read_bytes()).hexdigest()
            data = dict(revision=doc['scene_revision'], source=str(source), source_sha256=scene_sha256(doc), capture_sha256=scene_sha256(scene),
                        resolution=list(size), clip=str(mp4), clip_hash=digest, frames=len(frames), starts=marks,
                        controller='frozen PPO', result=info.get('result'), wall_s=round(default_timer()-started,2), crashes=crashes)
            (HERE / f'unreal-{revision}.json').write_text(json.dumps(data, indent=2), encoding='utf-8')
            print(json.dumps(data), flush=True)
            assert (out/'frames').resolve().parent == out.resolve()
            for frame in frames:
                frame.unlink()
            return
        except (OSError, RuntimeError, AssertionError, subprocess.CalledProcessError) as error:
            crashes.append(repr(error))
            print(f'Unreal take {attempt} failed: {error!r}', flush=True)
    raise RuntimeError(crashes)


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('revision', choices=list(plan))
    parser.add_argument('--source', type=Path)
    parser.add_argument('--tries', type=int, default=2)
    args = parser.parse_args()
    record(args.revision, args.source or HERE / f'{args.revision}.json', args.tries)
