# Drawing vocabulary and confirmation flags (R-19a)

**The input is a code-drawn synthetic image** (`make_drawing.py`), not a hand drawing or a photo. Every
object's true box is in `artifacts/truth.json`. Turkish report with embedded images: `RESULTS.html`.

The drawing (60 m x 40 m) has a river, a bridge, a house, a forest with drawn trees and a red route, plus a
legend with new symbols: windmill, tent (2 drawn), campfire, well, lamp (3 drawn), meadow (a light-green area
with flowers) and `shrine`, a label the vocabulary does not know.

## Method

```
python experiments/drawing_vocab/make_drawing.py
python experiments/drawing_vocab/run.py models      # hybrid.py, legend read (Gemma), legend SAM step, ollama stop
python experiments/drawing_vocab/run.py legend_sam  # run 2 of the SAM legend step only (see below)
python experiments/drawing_vocab/run.py derive      # code only: interpretation + measurement + overlay
python experiments/drawing_vocab/run.py report
```

1. `apps/sketch_to_world/hybrid.py` (SAM 3.1 + gemma4:12b verify, unchanged prompt) gives the base masks; it now
   also writes `final_sources.json` (which draft candidate each final mask came from).
2. `legend.read_legend`: one gemma4:12b call reads each legend label and points at its symbol (raw:
   `artifacts/legend/legend.gemma.json`). Code maps every label through the fixed synonym table
   (`legend.map_label`); unmapped or ambiguous labels become questions.
3. `apps/sketch_to_world/legend_sam.py`: for each mapped new-type label, SAM 3.1 runs the type's text prompt and
   the drawn legend symbol as a visual exemplar.
4. `derive`: hybrid entities of contract types form `scene_base.checked.json` (valid against the contract).
   Hybrid masks that Gemma typed with a new word, and the legend SAM masks, become proposals. Every entity gets
   `needs_confirmation` and `confirmation_reason` (`legend.confirmation_reasons`).

Models: SAM 3.1 (confidence 0.5) and gemma4:12b through Ollama (think=False, temperature 0, seed 42).
Timings (1 run): hybrid 48.6 s, legend read 9.64 s, legend SAM run 1 23.3 s, run 2 18.2 s. `ollama ps` was
empty afterwards.

## Run 1 and run 2

Run 1 (`artifacts/run1/`) snapped each symbol box inside Gemma's own legend box. Gemma's boxes were shifted
(its legend box started about 80 px below the drawn frame), so tent, campfire and well all snapped to the well
symbol. Result: 7/14 objects found with the right type, 4/9 new-type objects, 18 unmatched predictions.

After looking at run 1, two changes were made: the legend box snaps to the drawn frame (`legend_frame`) and
symbols are paired one-to-one with Gemma's entries by layout (`assign_symbols`); and hybrid masks that Gemma
typed with a new word are also used. Gemma was not called again; only the SAM legend step re-ran. **Run 2 used
the same image, so it is not an independent test.**

## Measured results (run 2, `artifacts/measure.json`)

| Object | Found as | Box IoU | Center error |
|---|---|---|---|
| river | river_1 (hybrid) | 0.99 | 0.03 m |
| bridge | bridge_1 (hybrid) | 1.0 | 0.0 m |
| house | house_1 (hybrid) | 0.958 | 0.053 m |
| windmill | windmill_8 (legend SAM) | 0.717 | 0.213 m |
| tent 1 / tent 2 | tent_1 / tent_6 (legend SAM) | 0.834 / 0.813 | 0.136 / 0.146 m |
| campfire | campfire_9 (legend SAM) | 0.737 | 0.04 m |
| well | well_1 (legend SAM) | 0.891 | 0.027 m |
| lamp x3 | lamp_3 / lamp_6 / lamp_8 | 0.459 each | 0.508 / 0.508 / 0.48 m |
| shrine | unknown_1 (hybrid, label unmapped) | 0.138 | 2.075 m |
| forest | not found as forest | — | — |
| meadow | not found as meadow | — | — |

12/14 objects were found with the right type (8/9 new-type objects); mean box IoU 0.705 and mean center error
0.351 m over those 12. Lamp boxes cover only the yellow light, not the post, hence IoU 0.459.

Precision is low: 53 predictions, 41 unmatched. The legend SAM step made 41 proposals and 8 matched a true
object; the campfire exemplar alone matched the forest, the meadow, the house, the tree crowns and the shrine.
The hybrid forest is the union of the tree masks and a Gemma `forest` box that was the meadow, so it became one
huge box; it was **not** flagged, because it contains drawn trees. The hybrid `lake` is the well.

Flags: 50 entities need confirmation. All new-type proposals carry "type not in scene contract v3 yet (R-19b)";
other reasons seen: tiny mask (< 0.1 % of the image), unmapped label (`shrine`), and type conflicts (the house
overlaps a campfire and a windmill proposal). Questions for the user: 1 (`shrine` is not in the vocabulary).

## Limits

- New types are proposals only; the contract and Unreal do not have them yet (R-19b, FEAT-003).
- The visual-exemplar query gives many false positives on small icons; every proposal needs the user.
- Open rule: a region made of separate parts (the hybrid forest here) should ask the user.
- One synthetic drawing; no hand drawing or photo was measured.
