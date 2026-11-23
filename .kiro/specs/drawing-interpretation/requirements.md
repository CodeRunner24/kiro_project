# Requirements: Drawing interpretation (image → scene data)

Covers R-01 (drawing), R-09 (appearance and provenance), R-10 (scale note). Precise segmentation with SAM 3.1 is a separate spec: `.kiro/specs/sam31-segmentation/`.

## Introduction
A top-down drawing (digital, AI-generated test image, or later a paper photo) is turned into scene data. A local vision model (Ollama `gemma4:12b`) reads meaning: object types, labels, scale note, colors, material suggestions, relations. Precise geometry comes from deterministic code (color palette, CV, later SAM masks). The two are stored separately and the user approves the result.

## Requirement 1 — Measure the local model honestly
**User story:** As the developer, I want to know what the local model really gets right before building on it.

#### Acceptance criteria
1. WHEN a probe runs THEN the system SHALL send only the image and an explicit coordinate contract; ground truth SHALL NOT appear in the prompt.
2. WHEN the model answers THEN the system SHALL store prompt, model id, quantization, settings, raw stream, timing and token counts.
3. WHEN ground truth is known THEN the system SHALL compute box IoU, center error, missing/extra objects and invalid coordinates per image.
4. WHEN results are reported THEN boxes SHALL NOT be called polygons or Unreal geometry.
5. WHEN a probe finishes THEN the model SHALL be unloaded from VRAM.

## Requirement 2 — Meaning vs geometry
**User story:** As a user, I want object types and labels from the model but exact positions from measurement.

#### Acceptance criteria
1. WHEN building scene JSON THEN geometry SHALL come from a deterministic extractor (palette pixels, CV contours, or masks), not raw model boxes.
2. WHEN the model and the extractor disagree THEN both SHALL be kept and the disagreement shown.
3. WHEN the extractor fails on an input THEN the system SHALL refuse to generate rather than fall back to model boxes.

## Requirement 3 — Appearance and provenance
**User story:** As a user, I want to see where each value came from.

#### Acceptance criteria
1. WHEN an object is described THEN `description`, observed `drawing_color` and requested `material_type` SHALL be stored separately.
2. WHEN a value is stored THEN its source SHALL be recorded: user choice, user note, image measurement, color dictionary or model suggestion.
3. WHEN the user gave a prompt THEN `original_prompt` SHALL store it unchanged; IF the user gave only an image THEN it SHALL be empty.
4. IF the model returns a file path or an unknown material THEN the system SHALL reject it and ask, not substitute silently.

## Requirement 4 — Bridge relation check
**User story:** As a user, I want "the bridge crosses the river" to be checked, not believed.

#### Acceptance criteria
1. WHEN the model claims `bridge_spans_river` THEN the system SHALL compute `true_bridge_spans_river = model_true AND first_end_on_land AND second_end_on_land`, using bank boxes derived from the river box and bridge end bands.
2. IF either end has no land contact THEN the result SHALL be false.
3. The 2D check SHALL NOT be reported as physical crossing proof.

## Requirement 5 — Combined drawing (objects + red route + scale)
**User story:** As a user, I want one drawing with objects, a red route and a scale note to give one JSON.

#### Acceptance criteria
1. WHEN the combined image is analyzed THEN objects, scale and route SHALL be in one JSON in the same meter plane.
2. WHEN both a model route and a CV route exist THEN both SHALL be stored with sources; the CV route SHALL be used for movement.
3. WHEN map corners are marked manually THEN that SHALL be recorded.

## Requirement 6 — Real inputs and user correction *(open)*
1. The system SHALL be measured on real human drawings and phone photos in a held-out set separate from development inputs.
2. The user SHALL be able to correct labels, boundaries and scale before generation.
