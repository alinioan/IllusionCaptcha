# Perceptual Illusion CAPTCHA — Technical Specification

## 1. System Overview & Core Philosophy

This specification defines a multi-stage, web-based **Perceptual Illusion CAPTCHA** system built around visual illusions generated primarily with Sorceress v1.8.8 and exported as a pregenerated asset catalog.

### Inverted Verification Logic
Unlike traditional CAPTCHAs that test objective recognition, this system exploits the divergence between **human biological perception** and **Vision-Language Model (VLM) / programmatic pixel analysis**:
* **PASS (Human-Expected):** The user is fooled by the optical illusion and submits an **illusion answer**.
* **FAIL (VLM/Bot-Expected):** The user sees through the illusion (via pixel inspection, geometric measurement, or lack of biological visual biases) and submits the **geometrically/factually correct answer**.

### Design Principles
* **Human-Friendly UX:** Prompts must be natural, intuitive, and easy to understand at a glance. Avoid clinical or technical jargon that tips off the user to measure pixels.
* **Rich Input Variety:** Use diverse interaction patterns (sliders, multi-select grids, interactive canvas clicks, ranking, multi-image comparisons, and structured choices) rather than simple Yes/No questions.
* **Multi-Test Session Loop:** Users must complete a sequence of $N$ challenges sampled from different illusion categories before receiving a final verification verdict.

---

## 2. System Architecture

### 2.1 Components

1. **Asset generator.** `backend/illusion_generation/generate_assets.py` generates PNGs and looping GIFs and writes a server-only catalog. Sorceress provides the compatible base stimuli. Local code builds matched controls, lays out panels, and implements CCOB and KineticCamouflage.
2. **FastAPI backend.** `backend/server.py` loads the pregenerated catalog and samples one entry from each selected category. It serves the referenced media and evaluates answers server-side.
3. **Client.** Catalog-backed clients render the returned media, prompt, and `input_config`. The repository's standalone frontend currently uses its own bundled definitions.

See [the backend README](../backend/README.md) for regeneration, API payloads, and local test commands.

---

## 3. Data Models (JSON Schemas)

### 3.1 Challenge Definition (`ChallengeSpec`)
```json
{
  "challenge_id": "f74d2431d0d286bf1358e307",
  "category": "CafeWall",
  "media_type": "single_image",
  "assets": [
    { "id": "img_1", "url": "/assets/095ee9006f57f799f5b32547.png", "label": null }
  ],
  "prompt": "Look at the two tinted mortar lines. Where do they look closest together?",
  "instruction_hint": "Answer based on your first visual impression.",
  "input_type": "single_select",
  "input_config": {
    "options": [
      { "id": "left", "label": "At the left end" },
      { "id": "right", "label": "At the right end" },
      { "id": "same", "label": "The same all along" }
    ]
  },
  "evaluation": {
    "pass_rules": { "option_eq": "left" },
    "fail_rules": { "option_not_in": ["left"] }
  }
}
```

### 3.2 Session state and API response

The backend keeps selected challenges, progress, pass count, server timestamps, and verdicts in memory. An in-progress response contains `session_id`, `status`, `total_tests`, `current_test`, and the public `challenge`. The server removes `evaluation` and `generation` before returning the challenge. A successful completed response includes `verification_token`.

---

## 4. Testing Loop & Session Flow

* **Start.** `POST /api/session/start` accepts `total_tests` from 3 to 11 (default 5), optional `min_passes_required` (defaults to the smaller of 4 and `total_tests`), and optional `max_time_per_test_sec` (default server ceiling of 45 seconds). The server samples distinct categories and returns 503 if the catalog has too few.
* **Submit.** `POST /api/session/{id}/submit` accepts `payload` and nonnegative `response_time_ms`. The server measures the deadline on its own clock. Each submission advances the session. A late submission counts as a fail.
* **Status.** `GET /api/session/{id}/status` returns the current challenge or final verdict. Individual scores stay server-side during the session. Sessions expire after 15 minutes by default.
* **Catalog lifecycle.** The current backend can reuse a catalog entry across sessions. A production pool with single-use challenges needs atomic reservation and background replenishment.

---

## 5. Detailed Test Specifications (All 11 Active Categories)

Each category below specifies the **Media Format**, **User Prompt**, **Input Type**, **PASS (Illusion) Criteria**, and **FAIL (Geometric/VLM) Criteria**.

---

### 1. `Blackhole`

#### 1a. Which one opens up?

* **Media:** One PNG with three labeled 640×640 panels in two columns, with the third centred below. All three share the Sorceress dot lattice. The target uses the native Sorceress gradient and dots. The controls have a flat dark centre and a reversed light-to-dark gradient. Panel order is seeded and shuffled.
* **Prompt:** *"Look at the middle of each panel for about 2 seconds. Which panel's centre seems to open up or move the most?"*
* **Input type:** `single_select` with `panel_1`, `panel_2`, `panel_3`, or `none` ("None of them").
* **PASS:** Select the gradient-hole panel. **FAIL:** Select either control or "None of them."
* **Chance baseline:** `q = 0.25` for uniform random selection among four choices.

---

### 2. `CafeWall`

#### 2b. Where is the gap narrowest?

* **Media:** One PNG with an 800×504 field of subtly tinted Sorceress tiles separated by 5 px mortar. Bricks are stretched horizontally by about 10–19%. Seeded row pitches vary from 50 to 62 px, averaging 56 px. The two selected mortar lines have a blue-green tint close in brightness to the gray mortar. The tile field can be mirrored horizontally. About one in four generated items is a **twin** whose white and pale green mortar stay brighter than the light tiles.
* **Prompt:** *"Look at the two tinted mortar lines. Where do they look closest together?"*
* **Input type:** `single_select` with `left` ("At the left end"), `right` ("At the right end"), or `same` ("The same all along").
* **PASS:** Select the predicted narrow end for the highlighted row, accounting for mirroring. For a twin, select "The same all along." **FAIL:** Any other selection.
* **Chance baseline:** `q = 1/3` (about `0.33`) for uniform random selection among three choices.
* **Direction model:** The predicted narrow end follows the alternating directions of apparent tilt between rows. [Kitaoka, Pinna, and Brelstaff, *Contrast Polarities Determine the Direction of Café Wall Tilts*](https://doi.org/10.1068/p3346)

---

### 3. `Chromatic`

* **Media:** One looping GIF with a fixed CMCCAT2000 transform and grayscale phase, plus a still reference. Labels A–D and their swatches appear on both GIF frames and the reference.
* **Prompt:** *"Watch the animation, then select the palette that best matches the colors you perceived."*
* **Input type:** `swatch_selector`. Each option has three colors. The raw option uses exact samples from the dominant source colors. The other options are a slightly muted palette and two distractor palettes.
* **PASS:** Select the muted palette. **FAIL:** Select any other palette.

---

### 4. `DakinPexc`
* **Media:** One PNG with a 2×2 grid of 480×480 panels (`Panel 1`–`Panel 4`) of Dakin-Bex lightness illusions. All 4 panels contain target gray patches that are **pixel-identical**, or 3 are pixel-identical and 1 is a control.
* **Prompt:** *"In each panel, compare the two marked gray regions (`Left` and `Right`). Select all panels where the two regions look like **different** shades of gray."*
* **Input Type:** `multi_select_image_grid` (checkboxes on `Panel 1`, `Panel 2`, `Panel 3`, `Panel 4`, plus a `"None — they all look the same"` button).
* **PASS (Illusion):** User selects $\ge 2$ panels where the illusion induces perceived lightness differences (and does **not** select `"None"`).
* **FAIL (Geometric):** User selects `"None — they all look the same"` (or selects only a control panel that actually has different RGB values).

---

### 5. `Dotill`

* **Media:** One Sorceress dot-grid PNG with nine numbered intersections. The numbers sit beside visible dots.
* **Prompt:** *"Look across the grid naturally. Select any numbered dots that seem to fade or vanish."*
* **Input type:** `interactive_canvas_points`. Submit distinct selected IDs as ascending strings in `empty_clicks`.
* **PASS:** Select at least two valid numbered dots. **FAIL:** Select "I don't see any change" or submit an empty list.

---

### 6. `Enigma`

#### 4a. Which panels shimmer?

* **Media:** One PNG with three labeled 512×512 panels in two columns, with the third centred below. All panels use matching fixation dots. The Enigma panel has rings over spokes. Its controls contain the same spokes alone and the same rings alone. Panel order is seeded and shuffled.
* **Prompt:** *"Rest your gaze near the centre of each panel for a few seconds. Select every panel where something seems to shimmer or turn."*
* **Input type:** `multi_select` with `panel_1`, `panel_2`, and `panel_3`. The exclusive `none` choice ("None") represents the empty subset. Submit the selected IDs as a `selections` array.
* **PASS:** Select exactly the Enigma panel. **FAIL:** Select a control, choose "None," or submit no panels.
* **Chance baseline:** `q = 0.125` for a uniform random choice among the eight subsets of three panels, including the empty subset.

---

### 7. Retired category

`Eyecolour` was retired. The section numbers below retain their original category references.

---

### 8. `Footsteps`

#### 6a. Which loop walks?

* **Media:** One looping GIF with three labeled, synchronized 504×288 loops in two columns, with the third centred below. All loops use the same bars, trajectories, speed, timing, and fixation marker. One has a striped background. The two controls have plain backgrounds. Loop order is seeded and shuffled.
* **Prompt:** *"Watch each loop for a few seconds. Which one makes the bars look like they're walking in stops and starts?"*
* **Input type:** `single_select` with `loop_1`, `loop_2`, `loop_3`, or `none` ("None").
* **PASS:** Select the striped loop. **FAIL:** Select a plain loop or "None."
* **Chance baseline:** `q = 0.25` for uniform random selection among four choices.

---

### 9. `Grids2`

* **Media:** One PNG with small circles at grid corners and a fixation cross.
* **Prompt:** *"Stare at the + for 5 seconds. What happens to the small circles at the corners?"*
* **Input type:** `radio_plus_count_estimate` with `some_disappear`, `all_stay_visible`, and `circles_change_color`, plus a 0–100% slider.
* **PASS:** Select `some_disappear` and report at least 10%. **FAIL:** Select `all_stay_visible` or report 0%.

---

### 10. `Whiteill`

* **Media:** One PNG with two equal-gray target bars labeled A and B. One is embedded in dark stripes and the other in light stripes.
* **Prompt:** *"Compare Bar A and Bar B. Which looks lighter, and by how much?"*
* **Input type:** `comparative_slider` from −5 (Bar A looks lighter) through 0 (identical) to +5 (Bar B looks lighter).
* **PASS:** Choose the predicted direction at a magnitude of at least 1. **FAIL:** Choose 0 or the opposite direction at a magnitude of at least 1.

---

### 11. `CCOB`

* **Media:** One PNG with a Cornsweet luminance edge and pixel-identical gray at the far-left and far-right plateaus. A source photograph provides subtle interior texture.
* **Prompt:** *"Look at the overall brightness of the Left side versus the Right side. Drag the marker to show which side looks brighter overall."*
* **Input type:** `comparative_slider` from −5 (left looks much brighter) through 0 (both look equally bright) to +5 (right looks much brighter).
* **PASS:** Choose the direction predicted by the edge at a magnitude of at least 1. **FAIL (geometric):** Choose 0.

---

### 12. `KineticCamouflage`

* **Media:** A 544×544 looping GIF containing 45 frames timed to 3 seconds. A masked silhouette, sized 218–248 px on its longest side, moves through a quantized stipple grid. Up to two moving distractors stay in side lanes with at least 36 px of horizontal clearance from the silhouette's swept bounds before stipple rasterization.
* **Prompt:** *"Watch the stippled grid for 3 seconds (without pausing). Which real object do you perceive moving across the scene, and how clear is the motion-defined shape?"*
* **Input type:** `radio_plus_slider`. Select one of seven object IDs or `none` ("No hidden object / Niciun obiect"). The bundled objects are umbrella, car, cat, star, airplane, sailboat, and tree. The clarity slider runs from 0 (completely hidden) to 10 (immediately recognizable).
* **PASS:** Select the actual object with clarity 2–10. **FAIL:** Select a different object or “No hidden object,” or report clarity 0–1.

---

## 6. Image Generation and Randomization

### 6.1 Renderer and catalog principles

* Use Sorceress for compatible base stimuli. Match geometry and timing across experimental panels and controls.
* Keep source file names, renderer parameters, and answer keys on the server. Return opaque IDs and asset URLs to the client.
* Run generation in a separate process. Sorceress writes files in a temporary working directory and some library code uses process-wide graphics state.
* Calibrate the stimuli with a human pilot before using them as a production verification control.

### 6.2 Generate a catalog

1. Derive a seeded RNG from the secret, session ID, category, and challenge index.
2. Choose a source asset when required, sample renderer arguments, render in a fresh temporary directory, and check the encoded output.
3. Write media under opaque names and replace the manifest after the batch succeeds. The generator attempts rendering up to three times when a generated asset fails validation.
4. Serve the resulting catalog through the backend. The backend samples it at session start.

The default catalog and media live in `backend/illusion_generation/illusions/manifest.json` and `backend/illusion_generation/illusions/assets/`. The CLI accepts `--categories`, `--count` per selected category, `--source-dir`, `--out`, and `--manifest`. Pass `--fail-on-missing-sources` when every requested source-backed category is required.

### 6.3 Source files

The generator uses `--source-dir`, then `ILLUSION_IMAGE_DIR`, then the bundled `source_images/` root. The root contains these category directories.

| Folder | Accepted source | Minimum size |
| --- | --- | --- |
| `chromatic/` | Photograph | 480×480 |
| `ccob/` | Photograph or textured image | 400×400 |
| `kineticcamouflage/` | Binary or transparent object silhouette keyed by filename stem | 400×400 |

The recognized extensions are `.png`, `.jpg`, and `.jpeg`. The generator ignores unreadable, undersized, or invalid assets. In a multi-item category batch it shuffles the usable files, uses each once, and reshuffles for the next pass. It also avoids immediate repeats across the boundary when at least two files are available. Keep provenance and usage rights alongside contributed files.

### 6.4 Rendering recipes

| Category | Renderer and composition | Private scoring data |
| --- | --- | --- |
| Blackhole | `sorceress.blackhole` renders the target at native size, including its circular dot lattice. The wrapper derives flat and reversed controls using a second render with dots suppressed, then copies the target's dot positions into both controls. | `panel_order`, `correct_option` |
| CafeWall | `sorceress.cafeWall` renders a seeded tint with gray mortar at level 128. The wrapper stretches horizontally, trims the row interiors to varied heights, mirrors, and tints the two lines bordering the selected row. A seeded draw selects the white-mortar twin at a 25% rate. | `highlighted_row`, `highlighted_lines`, `highlight_rgb`, `mortar_centres`, `mirror_x`, `twin`, `correct_option` |
| Chromatic | `sorceress.chromatic` produces the fixed CMCCAT2000 and grayscale frames. The wrapper adds four three-color palettes and preserves their exact RGBs through GIF encoding. | `swatch_roles`, `option_order` |
| DakinPexc | `sorceress.dakinPex` renders the four panels. The wrapper checks target pixels, can introduce a single control, and shuffles their positions. | `panel_positions`, `illusion_panels`, `control_panels` |
| Dotill | `sorceress.dotill` renders the grid. The wrapper numbers nine existing dots without covering them. | `zone_positions` |
| Enigma | `sorceress.enigma` renders all three panels. The wrapper suppresses circle or line drawing for the controls and applies a common fixation marker. | `panel_order`, `correct_option` |
| Footsteps | `sorceress.footsteps` renders the striped loop on an offscreen Pygame surface. The wrapper matches its bar trajectory on two plain backgrounds, wraps the bars at the image edge, and combines synchronized panels into one GIF. | `panel_order`, `correct_option` |
| Grids2 | `sorceress.grids2` renders a 640×340 PNG. The wrapper adds a fixation cross. | `fixation_xy` |
| Whiteill | `sorceress.whiteill` renders equal-gray bars. The wrapper labels them A and B and records the predicted slider direction. | `illusion_predicted_side` |
| CCOB | A NumPy Cornsweet luminance profile guarantees identical far-left and far-right plateaus. The interior photo texture fades around the edge and outer plateaus. The library's `ccob` output is a spatially filtered photo and uses a different stimulus. | `source_image`, `predicted_brighter_side` |
| KineticCamouflage | A Pillow/NumPy renderer composites a moving source mask on a shared six-color stipple grid with optional distractors. | `actual_object`, `object_mask`, `motion_path`, `option_order` |

### 6.5 Answer space and manifest

Store `generation` and `evaluation` only in the server catalog. `generation.sorceress` records the library version, function, and arguments where used. `generation.renderer` records wrapper details or a custom renderer. The comparison wrappers record panel size and origins in display order. Their `generation.answer_space` contains the correct option, chance baseline, and panel order when it applies.

Submit single choices as `{"option":"panel_1"}` and Enigma multi-selections as `{"selections":["panel_1"]}`. Rules use exact option IDs from `input_config.options`. Missing or ambiguous answers fail unless the generated passing rule explicitly accepts the payload.

### 6.6 Validation gates

* **Determinism:** The same seed, arguments, and source image reproduce the same output in the same software environment.
* **Matched controls:** Blackhole shares a lattice. Enigma isolates the spoke or ring layer in each control. Footsteps shares bar trajectories and timing across all loops.
* **Ground truth:** Café Wall uses straight mortar with the recorded luminance. DakinPexc and Whiteill keep matched target pixels where required. CCOB checks identical plateau pixels and the polarity of its edge.
* **Format:** Validate encoded PNGs or looping GIFs and remove identifying metadata. Verify the Chromatic GIF and reference swatch pixels against the manifest. Validate the KineticCamouflage frame count, timing, palette, and movement range.
* **Distinctness:** Chromatic enforces a mean pairwise CIEDE2000 distance of at least 10 across corresponding chips. Perceptual-hash history for recently issued images remains a production requirement.

### 6.7 Calibration and monitoring

Measure human success and false rejects for each category before production. Calibrate the Café Wall direction and twin behavior, the brightness comparisons, and the control panels separately. Track pass rates by renderer settings. For varying per-category chance baselines, calculate session-level chance from the individual probabilities of the selected categories and the required pass count.

#### Additional parameters to pilot

| Category | Candidate variation | Scoring invariant |
| --- | --- | --- |
| Blackhole | Shift the dot lattice phase using a common crop. | Keep the lattice identical across all three panels. |
| Chromatic | Expand the source set across lighting and color palettes. | Keep the adaptation settings fixed and verify rendered swatches against the manifest. |
| DakinPexc | Vary the surrounding checker contrast within each panel. | Equal targets retain identical RGB values except in a designated control. |
| Dotill | Vary dot-to-grid contrast within a visible range. | Numbered targets remain on actual rendered intersections. |
| Enigma | Rotate the complete pattern and both controls together. | Related spoke and ring layers stay aligned across panels. |
| Footsteps | Vary stripe phase and the gray levels of the two plain backgrounds. | All three loops retain the same bar trajectories, colors, and timing. |
| Grids2 | Test modest changes in grid-to-circle contrast. | Preserve the circles and the visible fixation cross. |
| Whiteill | Vary stripe luminance while keeping a clear contrast order. | Both marked bars retain the same RGB value. |
| CCOB | Vary the strength of the photographic texture. | Preserve equal outer plateaus and the recorded edge polarity. |
| KineticCamouflage | Add stipple palettes matched for contrast. | Use the same palette for the silhouette and background and preserve distractor clearance. |

---

## 7. Frontend and accessibility

* Show the returned prompt beside the original media and input control. Keep the two-column comparison layouts large enough for each panel to be viewed comfortably, with scrolling or zoom when the viewport is narrow.
* Render one radio choice for `single_select`. For Enigma, make “None” exclusive in `multi_select` and send the selected IDs.
* Keep evaluation data on the server. Use the server deadline for scoring and the client timer for feedback.
* Provide an accessible fallback for users who cannot perceive the stimuli or who experience discomfort with motion.

---

## 8. Implementation status

* [x] Generate opaque PNG and GIF assets, a pregenerated catalog, and supported scoring rules for 11 active categories.
* [x] Compose enlarged comparison panels with shared Sorceress stimuli and matched controls.
* [x] Load source folders with seeded per-batch rotation and validate encoded media.
* [x] Load and score catalog challenges through the FastAPI session endpoints.
* [ ] Wire the standalone frontend to render the backend catalog and its input types.
* [ ] Add production pool reservation, recent-issuance perceptual-hash checks, human calibration, and monitoring.
