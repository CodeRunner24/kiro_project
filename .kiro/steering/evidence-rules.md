---
inclusion: always
---
# Evidence rules

These rules exist because the project's claims are judged on real, reproducible results.

- A model's text or JSON is never a test result. Results come from code measurements or the Unreal engine.
- Keep raw model output (prompt, model id, settings, raw response) separate from checked/derived data. Never edit raw output by hand; write derived files next to it (e.g. `*.checked.json`).
- Do not overstate scope: box extraction is not geometry; 2D extraction is not a 3D scene; scene generation is not RL; one training run is not generalization; synthetic/AI-generated images are not real hand drawings or phone photos.
- An agent failing is not proof a route is impossible. A partial route is not success. A bridge test passes only through bridge entry → deck → exit checkpoints.
- Scripted controllers or NavMesh may be used for comparison, never presented as RL.
- Do not invent missing measurements (world size, height, material). Show unknowns to the user. If user input and drawing disagree, ask.
- Do not silently switch models or libraries the user chose. If the chosen one is unavailable, stop and report.
- Record timings, sample counts and seeds with every reported number. Unknown ETA is not an estimate.
- Before claiming existing experiments are untouched, compare hashes of existing artifact/source files.
