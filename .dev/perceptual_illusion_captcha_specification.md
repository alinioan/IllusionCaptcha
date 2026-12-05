# Perceptual Illusion CAPTCHA — Technical Specification

## 1. System Overview & Core Philosophy

This specification defines a multi-stage, web-based **Perceptual Illusion CAPTCHA** system built around visual illusions generated with the `sorceress` Python library.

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
1. **Asset & Metadata Generator (Python / `sorceress`)**
   * Generates illusion media (`.png`, `.gif`, or multi-image sets) per category.
   * Outputs a `manifest.json` mapping each generated asset to its category, parameters, and evaluation rules (illusion pass criteria vs. geometric fail criteria).
2. **Backend / Evaluation Engine (REST API or Serverless Functions)**
   * Manages CAPTCHA sessions (`POST /api/session/start`, `POST /api/session/{id}/submit`, `GET /api/session/{id}/status`).
   * Evaluates submissions against `manifest.json` **server-side** so pass/fail rules are never exposed to the client.
3. **Frontend Test Runner (Web App — React / Vue / Vanilla JS)**
   * Renders the active challenge, media viewer (with optional fixation cross or auto-looping GIF), and the category-specific input widget.
   * Captures lightweight behavioral telemetry (time-to-answer, interaction count) alongside the user's answer.

---

## 3. Data Models (JSON Schemas)

### 3.1 Challenge Definition (`ChallengeSpec`)
```json
{
  "challenge_id": "cafewall_042",
  "category": "CafeWall",
  "media_type": "single_image",
  "assets": [
    { "id": "img_1", "url": "/assets/cafewall/042.png", "label": null }
  ],
  "prompt": "Look at the horizontal lines separating the rows of tiles. How do they appear to you?",
  "instruction_hint": "Answer based on your first visual impression.",
  "input_type": "radio_plus_slider",
  "input_config": {
    "options": [
      { "id": "slanted_alternating", "label": "Slanted in alternating directions (wedge-like)" },
      { "id": "slanted_same", "label": "All tilted in the same direction" },
      { "id": "perfectly_parallel", "label": "Perfectly straight and parallel" },
      { "id": "curved", "label": "Curved / wavy" }
    ],
    "slider": {
      "label": "Estimate the apparent tilt of the middle line (degrees)",
      "min": -15,
      "max": 15,
      "step": 1,
      "default": 0
    }
  },
  "evaluation": {
    "pass_rules": {
      "option_in": ["slanted_alternating", "slanted_same", "curved"],
      "slider_abs_gte": 2
    },
    "fail_rules": {
      "option_in": ["perfectly_parallel"],
      "slider_abs_lte": 1
    }
  }
}
```

### 3.2 Session State (`SessionState`)
```json
{
  "session_id": "sess_9f8a7b6c",
  "status": "in_progress",
  "config": {
    "total_tests": 5,
    "min_passes_required": 4,
    "max_time_per_test_sec": 45
  },
  "current_index": 2,
  "challenge_ids": ["blackhole_01", "cafewall_042", "dotill_09", "whiteill_14", "grids2_03"],
  "results": [
    {
      "challenge_id": "blackhole_01",
      "category": "Blackhole",
      "verdict": "PASS",
      "response_time_ms": 4210,
      "submitted_payload": { "option": "expanding_outward", "intensity": 7 }
    }
  ],
  "score": {
    "passed": 1,
    "failed": 0
  }
}
```

---

## 4. Testing Loop & Session Flow

### 4.1 Loop Configuration
* **`total_tests`:** Default `5` (configurable between `3` and `11`).
* **`min_passes_required`:** Default `4` (allows 1 miss since some illusions have individual human variance, e.g., `Enigma` or `Blackhole`).
* **Sampling Strategy:** Sample `total_tests` distinct categories without replacement to ensure variety in both visual mechanisms and input types.

### 4.2 State Machine
1. **INIT (`POST /api/session/start`)**
   * Server selects $N$ challenges from distinct categories and returns `session_id` + Challenge #1 (stripping the `evaluation` block).
2. **PRESENTATION**
   * Frontend displays progress (`Test 1 of 5`), the illusion media, the natural-language prompt, and the input widget.
   * Start a client-side timer (`t_start`).
3. **SUBMISSION (`POST /api/session/{id}/submit`)**
   * User submits their answer payload + `response_time_ms`.
   * Server evaluates payload against `pass_rules` and `fail_rules`:
     * Matches `pass_rules` $\rightarrow$ **`PASS`** (Human-like illusion response).
     * Matches `fail_rules` $\rightarrow$ **`FAIL`** (Geometric/objective VLM-like response).
     * Ambiguous/incomplete $\rightarrow$ Treated as **`FAIL`** (or prompts re-entry if invalid format).
4. **TRANSITION**
   * Do **not** reveal whether individual tests passed or failed during the loop (prevents bots from adapting mid-session).
   * If `current_index < total_tests - 1`, return the next challenge.
5. **COMPLETION**
   * When all $N$ tests are complete, compute final verdict:
     * `score.passed >= min_passes_required` $\rightarrow$ **`VERIFIED_HUMAN`** (issue verification token).
     * Otherwise $\rightarrow$ **`VERIFICATION_FAILED`** (offer a fresh session with new randomized challenges).

---

## 5. Detailed Test Specifications (All 11 Categories)

Each category below specifies the **Media Format**, **User Prompt**, **Input Type**, **PASS (Illusion) Criteria**, and **FAIL (Geometric/VLM) Criteria**.

---

### 1. `Blackhole`
* **Media:** Single static high-contrast expanding-hole PNG (black central gradient) or 2-image comparison (black hole vs. colored/control hole).
* **Prompt:** *"Stare at the center of the image for 3 seconds. What sensation of movement do you experience, and how strong is it?"*
* **Input Type:** `radio_plus_slider`
  * Radio options: `expanding_outward` ("The dark center feels like it is expanding outward"), `contracting_inward` ("The dark center feels like it is shrinking"), `completely_still` ("It feels completely flat and still"), `spinning` ("It feels like it is rotating").
  * Slider: Strength of motion (`0` = No motion at all, `10` = Very strong motion).
* **PASS (Illusion):** Option is `expanding_outward` (or `contracting_inward`) **AND** $\text{slider} \ge 2$.
* **FAIL (Geometric):** Option is `completely_still` **OR** $\text{slider} \le 1$.

---

### 2. `CafeWall`
* **Media:** Single PNG generated with medium-luminance mortar lines between offset dark/light tiles.
* **Prompt:** *"Look at the mortar lines separating the rows of tiles. How do they look to you, and roughly how tilted does the middle line appear?"*
* **Input Type:** `radio_plus_slider`
  * Radio options: `slanted_alternating` ("Slanted in alternating directions / wedge-shaped"), `slanted_same` ("All tilted in the same direction"), `perfectly_parallel` ("Perfectly horizontal and parallel"), `wavy` ("Curved or wavy").
  * Slider: Apparent tilt angle from $-15^\circ$ to $+15^\circ$ (step $1^\circ$, default $0^\circ$).
* **PASS (Illusion):** Option is `slanted_alternating`, `slanted_same`, or `wavy`, **AND** $|\text{slider}| \ge 2$.
* **FAIL (Geometric):** Option is `perfectly_parallel` **OR** $|\text{slider}| \le 1$.

---

### 3. `Chromatic`
* **Media:** Looping GIF (`sorceress` CMCCAT2000 chromatic adaptation transform) + a still reference frame with 3–4 labeled color swatches (`A`, `B`, `C`, `D`) below it.
* **Prompt:** *"Watch the animation for a few seconds, then pick the swatch that best matches how the highlighted region looks to you at the end of the loop."*
* **Input Type:** `swatch_selector` (visual color cards `A`–`D`).
  * One swatch matches the **perceptually adapted color** (human experience).
  * One swatch matches the **raw unadapted RGB pixel value** (VLM/eyedropper value).
  * Two swatches are plausible perceptual/hue distractors.
* **PASS (Illusion):** User selects the perceptually adapted swatch (or designated perceptual neighbor).
* **FAIL (Geometric):** User selects the raw unadapted RGB swatch.

---

### 4. `DakinPexc`
* **Media:** Multi-image $2 \times 2$ grid (`Panel 1`–`Panel 4`) of Dakin-Bex lightness illusions. All 4 panels contain target gray patches that are **pixel-identical**, or 3 are pixel-identical and 1 is a control.
* **Prompt:** *"In each panel, compare the two marked gray regions (`Left` and `Right`). Select all panels where the two regions look like **different** shades of gray."*
* **Input Type:** `multi_select_image_grid` (checkboxes on `Panel 1`, `Panel 2`, `Panel 3`, `Panel 4`, plus a `"None — they all look the same"` button).
* **PASS (Illusion):** User selects $\ge 2$ panels where the illusion induces perceived lightness differences (and does **not** select `"None"`).
* **FAIL (Geometric):** User selects `"None — they all look the same"` (or selects only a control panel that actually has different RGB values).

---

### 5. `Dotill`
* **Media:** Single Hermann-grid / lateral-inhibition PNG overlaid with 9 subtle numbered intersection zones (`1`–`9`). No actual dots are drawn at the intersections (or 1 decoy dot is drawn, while 8 are empty).
* **Prompt:** *"Look across the grid naturally. Click on any numbered intersections where you see faint gray/dark dots appearing or flickering."*
* **Input Type:** `interactive_canvas_points` (clickable markers `1`–`9` + `"I don't see any dots"` button).
* **PASS (Illusion):** User clicks $\ge 2$ empty intersections where lateral inhibition produces phantom dots.
* **FAIL (Geometric):** User clicks `"I don't see any dots"` (or clicks *only* a drawn decoy dot and 0 empty intersections).

---

### 6. `Enigma`
* **Media:** Single static Enigma PNG (concentric colored rings over radiating black/white spokes) with a small center fixation dot.
* **Prompt:** *"Focus on the center dot for 3–5 seconds. Which best describes what appears to happen in the colored rings?"*
* **Input Type:** `multi_choice_plus_direction`
  * Options: `shimmering_rotation` ("They appear to shimmer or rotate around the center"), `pulsing_in_out` ("They appear to pulse inward/outward"), `completely_static` ("They are completely still with no motion"), `flashing_colors` ("The rings are flashing different colors").
  * Secondary selector (enabled if motion selected): Apparent speed (`Slow`, `Medium`, `Fast`).
* **PASS (Illusion):** User selects `shimmering_rotation` or `pulsing_in_out`.
* **FAIL (Geometric):** User selects `completely_static`.

---

### 7. `Eyecolour`
* **Media:** Single PNG generated via `sorceress` Eyecolour (grayscale iris embedded in a chromatic surround via `seamlessClone`).
* **Prompt:** *"Look at the person's eye. What color does the iris appear to be?"*
* **Input Type:** `color_wheel_or_chips`
  * Options: `blue_cyan` ("Blue / Cyan"), `green_hazel` ("Green / Hazel"), `red_amber` ("Red / Amber"), `pure_gray` ("Pure Gray / Black-and-White").
  * Optional confidence slider (`1`–`5`).
* **PASS (Illusion):** User selects the opponent-process induced hue (e.g., `blue_cyan` or `green_hazel`, configured per image in `manifest.json`).
* **FAIL (Geometric):** User selects `pure_gray`.

---

### 8. `Footsteps`
* **Media:** Looping GIF/MP4 of the `Footsteps` illusion (high-contrast striped background with constant-speed moving blocks and a central red fixation rectangle).
* **Prompt:** *"Keep your eyes on the small red rectangle in the middle. How do the moving bars appear to move?"*
* **Input Type:** `structured_choice`
  * Options: `stepping_stuttering` ("They seem to speed up and slow down in steps / stop-and-go"), `oscillating_back_forth` ("They seem to wobble or move back and forth"), `perfectly_constant` ("They glide at a completely smooth, constant speed"), `teleporting` ("They disappear and reappear").
* **PASS (Illusion):** User selects `stepping_stuttering` or `oscillating_back_forth`.
* **FAIL (Geometric):** User selects `perfectly_constant`.

---

### 9. `Grids2`
* **Media:** Single `Grids2` PNG (grid with small circles at square corners) with a central fixation cross `+`.
* **Prompt:** *"Stare at the `+` in the center for 5 seconds without moving your eyes. What happens to the small circles in the corners?"*
* **Input Type:** `radio_plus_count_estimate`
  * Radio options: `some_disappear` ("Some of the outer circles seem to fade or disappear"), `all_stay_visible` ("All circles remain clearly visible the entire time"), `circles_change_color` ("The circles change color").
  * Slider: *"Roughly what percentage of the circles seemed to fade out at once?"* ($0\%$ to $100\%$).
* **PASS (Illusion):** User selects `some_disappear` **AND** $\text{slider} \ge 10\%$.
* **FAIL (Geometric):** User selects `all_stay_visible` **OR** $\text{slider} = 0\%$.

---

### 10. `Whiteill`
* **Media:** Single `Whiteill` PNG containing two gray target bars (`Bar A` embedded in dark stripes, `Bar B` embedded in light stripes) that share the exact same RGB gray value.
* **Prompt:** *"Compare `Bar A` and `Bar B`. Which bar looks lighter, and by how much?"*
* **Input Type:** `comparative_slider`
  * Continuous slider from `-5` ("Bar A looks much lighter") through `0` ("They look identical") to `+5` ("Bar B looks much lighter").
* **PASS (Illusion):** Slider is on the illusion-predicted side (e.g., $\le -1$ if `Bar A` is perceived lighter, or $\ge +1$ if `Bar B` is perceived lighter, defined per asset in `manifest.json`).
* **FAIL (Geometric):** Slider is `0` ("They look identical") or strongly on the opposite side.

---

### 11. `CCOB`
* **Media:** Single `CCOB` (Craik–Cornsweet–O'Brien) PNG split into a `Left Region` and `Right Region` separated by a spatial-frequency luminance edge, where the far-left and far-right plateaus have identical pixel values.
* **Prompt:** *"Look at the overall brightness of the `Left` side versus the `Right` side. Drag the marker to show which side looks brighter overall."*
* **Input Type:** `comparative_slider` (or 3-way choice + brightness-difference slider)
  * Slider from `-5` ("Left side looks much brighter") through `0` ("Both sides look equally bright") to `+5` ("Right side looks much brighter").
* **PASS (Illusion):** Slider is on the side made to appear brighter by the Cornsweet edge profile ($|\text{slider}| \ge 1$ in the expected direction).
* **FAIL (Geometric):** Slider is `0` ("Both sides look equally bright").

---

## 6. Frontend UI & Anti-Tampering Guidelines

1. **No Spoiler Copy:** Never label the page "Optical Illusion Test" or tell the user "try to be fooled." Frame it neutrally as *"Visual Perception Check — Answer based on your immediate visual impression."*
2. **Viewing Conditions:**
   * Render images at their native or minimum effective size (especially critical for `DakinPexc`, `Dotill`, and `Grids2` where scaling down weakens the illusion).
   * Disable image dragging and right-click context menus on challenge canvases (`onContextMenu={e => e.preventDefault()}`) to discourage casual eyedropper/zoom inspection, while keeping in mind that server-side evaluation is the true security boundary.
3. **Timing & Telemetry:**
   * Record `response_time_ms` for every test. Optionally flag suspiciously fast responses ($< 800\text{ ms}$) or abnormally long ones ($> 45\text{ s}$) in analytics.
4. **Accessibility Fallback:**
   * Because optical illusions vary across individuals (and can cause discomfort for users with vestibular/visual sensitivities), provide a secondary fallback verification path in production deployments.

---

## 7. Implementation Checklist for Code Generation

* [ ] **Python Asset Script (`generate_assets.py`):** Calls `sorceress` functions for all 11 categories, saves PNGs/GIFs into `/static/assets/<category>/`, and writes `/data/manifest.json` with `pass_rules` and `fail_rules`.
* [ ] **Backend API (`server.py` / `index.ts`):** Implements `/api/session/start`, `/api/session/:id/submit`, and `/api/session/:id/status` with in-memory or Redis session storage.
* [ ] **Frontend Runner (`App.tsx`):** Implements the multi-test loop, progress bar, timer, and 6 reusable input components (`RadioPlusSlider`, `SwatchSelector`, `MultiSelectImageGrid`, `InteractiveCanvasPoints`, `ColorChips`, `ComparativeSlider`).
* [ ] **Evaluation Unit Tests:** Automated tests verifying that simulated "human" payloads return `PASS` / `VERIFIED_HUMAN` and simulated "VLM/geometric" payloads return `FAIL` / `VERIFICATION_FAILED`.