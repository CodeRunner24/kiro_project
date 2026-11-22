# R-22 · Demo video draft

[Watch the draft](artifacts/submission_draft.mp4) · [Offline shot sheet](RESULTS.html) · [Contact sheet PNG](artifacts/contact_sheet.png) · [Clip manifest](artifacts/clips.json)

The 177.23-second draft opens with eight seconds of Unreal chase-camera footage showing a fall and a successful crossing on the same route. It includes the Studio world-build lightning, moving Unreal race footage and the terminal replay comparison. It uses English captions and contains no audio track. The race player is scripted and the maps are code-drawn.

The live Studio session `11cdd98efc` tested three revisions with `both_jump`, 10 runs per controller, seed 0. The wider river produced 0/10 crossings for both controllers (`bde086416e3246a89c37caac7c1d9778`). After the Studio fix, both crossed 10/10 (`d5596601fe044435bb1d3c160c294f56`). The first revision was job `fd000cced6374e6a9113d466c539f285`. The [recording metadata](artifacts/studio_live.json) keeps all three job IDs and the controller results.

To rebuild the cut from the included recording and artifacts:

```powershell
python -u experiments/demo_clips/make_clips.py
```

To capture a new run, start Studio on port 3017 first, then run `python -u experiments/demo_clips/record_studio.py`. The dedicated R-34 Level Doctor session, a real paper run, and a human race are separate recordings. [Final shot list](../../docs/DEMO_SCRIPT.md)
