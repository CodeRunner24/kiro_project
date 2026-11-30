"""Rebuild the archived, longer silent cut from measured Sketch World runs."""

from html import escape
import base64
import json
from pathlib import Path
import shutil
import subprocess
import tempfile
from time import perf_counter

import imageio_ffmpeg
from PIL import Image
from tqdm import tqdm

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
OUT = HERE / "artifacts"
EXP = ROOT / "experiments"
STUDIO = ROOT / "apps/studio/validation/r33_after_20261121"
FFMPEG = imageio_ffmpeg.get_ffmpeg_exe()


def doc(path):
    return json.loads(path.read_text(encoding="utf-8"))


def ffmpeg(args, cwd):
    subprocess.run([FFMPEG, "-nostdin", "-y", "-v", "error", "-filter_threads", "2", *args],
                   cwd=cwd, check=True)


def duration(path):
    return float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                                          "-of", "csv=p=0", str(path)], text=True).strip())


def shots():
    chase = EXP / "rl_video_character/artifacts"
    for key, folder, start_s, seconds, caption in (
        ("opening_fall", "revb_r2_wide_river", 2.5, 3.5, "Sketch World | The tester falls at the short bridge"),
        ("opening_cross", "revb_r3_bridge_fixed", 3.5, 4.5, "Same route. Longer bridge. The tester crosses."),
    ):
        recording = doc(chase / folder / "record.json")
        source_id = f"{recording['world']} r{recording['revision']} {recording['controller']} video"
        yield key, chase / folder / f"{folder}.mp4", seconds, caption, [source_id], start_s
    paper = EXP / "paper_to_world/artifacts/drawing_2"
    paper_run = doc(paper / "run.json")
    theme = EXP / "kiroween_theme/artifacts/renders"
    renders = doc(theme / "renders.json")
    race = EXP / "race_tester/artifacts"
    race_run = doc(race / "race.json")
    ghost = EXP / "ghost_runners/artifacts"
    r2 = doc(ghost / "r2_ghosts/record.json")
    r3 = doc(ghost / "r3_ghosts/record.json")
    training = EXP / "training_timelapse/artifacts"
    train = doc(training / "summary.json")
    drawing = EXP / "report_drawing_2/artifacts/drawing.png"
    live = OUT / "studio_live.json"
    studio = doc(live) if live.is_file() else None
    yield "drawing", drawing, 5, "Sketch World | From a drawing to a playable Unreal level (code-drawn example)", []
    if studio:
        yield "world_lightning", OUT / studio["file"], 1.6, "Build the world | Live Studio capture", [studio["job_ids"][0]], 1.4
    yield "paper_r1", paper / "render_r1.png", 5, "Fast CV to Unreal | Drawing 2, revision 1", [paper_run["steps"]["playtest_r1"]["job_id"]]
    yield "paper_r2", paper / "render_r2.png", 5, "Fast CV revision | The placed tree survives", [paper_run["steps"]["playtest_r2"]["job_id"]]
    yield "paper_tree", paper / "v2_overlay_tree.png", 4, "The placed tree in the revised map", [paper_run["steps"]["playtest_r2"]["job_id"]]
    for theme_id, caption in (("day", "Day lighting"), ("night", "Drawn moon switches on night lighting"),
                              ("night_haunted", "Haunted variant | Crooked pines and graveyard props")):
        yield theme_id, theme / f"{theme_id}.png", 5, caption, [renders[theme_id]["scene_sha256"]]
    yield "ghosts_r2", ROOT / r2["video"], 12.2, f"Short bridge | PPO replay: {r2['label']}", [r2["job"]]
    yield "ghosts_r3", ROOT / r3["video"], 12.2, f"Extended bridge | PPO replay: {r3['label']}", [r3["job"]]
    yield "training", ROOT / train["video"], 24, "Checkpoint time-lapse | One gap-bridge fixture (sped up)", [train["scene_sha256"]]
    yield "race", race / "race_smoke.mp4", 6, (
        f"Scripted walk probe {race_run['player_s']} s | Recorded PPO ghost {race_run['ghost_s']} s"), [race_run["job"]], 5.8
    if studio:
        yield "studio", OUT / studio["file"], 36, "Studio run | Fast CV, fall, bridge fix and retest (sped up)", studio["job_ids"]
        yield "studio_fix_hold", OUT / "studio_fix.png", 5, "Review the bridge extension in Studio", [studio["job_ids"][1]]
        yield "studio_retest_hold", OUT / "studio_retest.png", 5, "Live Studio retest | Both controllers cross", [studio["job_ids"][2]]
    else:
        studio = doc(STUDIO / "ui6_result.json")
        for name, file, caption in (("studio_fall", "ui6_b1_result_r2.png", "Studio validation still | The wider river exposes the short bridge"),
                                    ("studio_fix", "ui6_b2_fix.png", "Studio validation still | Review the bridge fix"),
                                    ("studio_retest", "ui6_b3_result_r3.png", "Studio validation still | Retest the fixed bridge")):
            ids = [studio["session_fix"]] if "session_fix" in studio else []
            yield name, STUDIO / file, 5, caption, ids
    mcp = EXP / "kiro_level_doctor/artifacts/codex_mcp"
    if (mcp / "summary.json").is_file():
        results = doc(mcp / "summary.json")
        for side in ("before", "after"):
            run = results[side]
            ppo, reference = run["controllers"]
            caption = (f"Codex MCP {side} | PPO {ppo['successes']}/{ppo['runs']}, "
                       f"reference {reference['successes']}/{reference['runs']} | seed {results['seed']}")
            yield f"codex_{side}", mcp / f"{side}_result.png", 5, caption, [run["job_id"]]
    developer = ROOT / "apps/studio/validation/playtest_export_20261122"
    if (developer / "replay_comparison.json").is_file():
        result = doc(developer / "replay_comparison.json")
        yield "developer_replay", developer / "replay_terminal.png", 5, "Export, rerun and compare a level test from the terminal", [
            result["before_job"], result["after_job"]]


def render_shot(shot, scratch):
    key, source, seconds, caption, ids, *clip_start = shot
    is_still = source.suffix.lower() == ".png"
    lead = clip_start[0] if clip_start else (0.35 if key == "studio" else 0)
    speed = min(1, seconds / (duration(source) - lead)) if key in {"studio", "training"} else 1
    (scratch / "caption.txt").write_text(caption, encoding="utf-8")
    filters = (f"setpts={speed}*PTS,scale=1280:654:force_original_aspect_ratio=decrease:force_divisible_by=2,"
               "pad=1280:720:(ow-iw)/2:(654-ih)/2,setsar=1,fps=30,"
               "drawtext=fontfile=Fredoka.ttf:textfile=caption.txt:expansion=none:"
               "fontcolor=white:fontsize=26:x=34:y=h-49")
    path = OUT / f"{key}.mp4"
    input_options = ["-loop", "1"] if is_still else (["-ss", str(lead)] if lead else [])
    ffmpeg([*input_options, "-i", str(source), "-t", str(seconds), "-vf", filters,
            "-an", "-c:v", "libx264", "-threads", "2", "-preset", "fast", "-crf", "23", "-pix_fmt", "yuv420p",
            "-movflags", "+faststart", str(path)], scratch)
    return {"file": path.name, "duration_s": duration(path), "source": source.relative_to(ROOT).as_posix(),
            "source_start_s": lead, "run_ids": ids, "label": caption}


def main():
    start = perf_counter()
    OUT.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=OUT) as tmp:
        scratch = Path(tmp)
        shutil.copyfile(ROOT / "apps/studio/assets/fonts/Fredoka-wdth-wght.ttf", scratch / "Fredoka.ttf")
        sequence = list(shots())
        clips = []
        for shot in tqdm(sequence, desc="Encoding demo clips", unit="clip"):
            clips.append(render_shot(shot, scratch))
        manifest = OUT / "concat.txt"
        manifest.write_text("".join(f"file '{clip['file']}'\n" for clip in clips), encoding="utf-8")
        draft = OUT / "legacy_draft.mp4"
        try:
            ffmpeg(["-f", "concat", "-safe", "0", "-i", str(manifest), "-c", "copy", "-movflags", "+faststart", str(draft)], scratch)
        finally:
            manifest.unlink()
        total = duration(draft)
        if total >= 180:
            raise RuntimeError(f"Draft is {total:.2f} s; required under 180 s")
        (OUT / "legacy_clips.json").write_text(json.dumps({"draft": draft.name, "duration_s": total, "audio": "none", "clips": clips},
                                                  indent=2) + "\n", encoding="utf-8")
        rows = []
        sheet = Image.new("RGB", (960, 180 * ((len(clips) + 2) // 3)), "white")
        for index, clip in enumerate(tqdm(clips, desc="Rendering contact stills", unit="clip")):
            still = scratch / "still.jpg"
            ffmpeg(["-ss", "0.4", "-i", str(OUT / clip["file"]), "-frames:v", "1", "-vf", "scale=640:-1", str(still)], scratch)
            with Image.open(still) as frame:
                sheet.paste(frame.resize((320, 180), Image.Resampling.LANCZOS), ((index % 3) * 320, (index // 3) * 180))
            data = base64.b64encode(still.read_bytes()).decode("ascii")
            rows.append(f'<figure><img src="data:image/jpeg;base64,{data}" alt=""><figcaption>'
                        f'{escape(clip["label"])} · {clip["duration_s"]:.2f} s<br>'
                        f'<small>{escape(", ".join(clip["run_ids"]))}</small></figcaption></figure>')
        sheet.save(OUT / "legacy_contact_sheet.png")
    (OUT / "legacy_results.html").write_text(
        '<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width">'
        '<title>Sketch World video draft</title><style>body{font:1rem system-ui;margin:2rem;color:#223322}'
        'main{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,20rem),1fr));gap:1rem}'
        'figure{margin:0}img{width:100%}small{overflow-wrap:anywhere}</style>'
        f'<h1>Sketch World video draft</h1><p>{total:.2f} s · English captions · silent</p><main>{"".join(rows)}</main></html>',
        encoding="utf-8")
    print(f"{draft.name}: {total:.2f} s from {len(clips)} clips ({perf_counter() - start:.1f} s encoding wall time)")


if __name__ == "__main__":
    main()
