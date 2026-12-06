# CAPTCHA backend

## Run locally

From the repository root, install `backend\requirements.txt`, then run:

```powershell
python -m uvicorn backend.server:app --reload
```

The API is available at `http://127.0.0.1:8000`; OpenAPI docs are at `/docs`.

## Generate the asset catalog

From the repository root, install the generator dependencies, enter its directory, and generate the catalog:

```bash
python -m pip install -r backend/illusion_generation/requirements.txt
cd backend/illusion_generation
python generate_assets.py --count 4 --fail-on-missing-sources
```

By default the generator writes `illusions/manifest.json` and `illusions/assets/` relative to the working directory. Use `--categories Blackhole CafeWall Enigma Footsteps DakinPexc` to generate comparisons only. Use `--out` and `--manifest` to direct a preview batch to a separate location, since each CLI run writes a complete catalog for its requested categories.

The comparison layouts use two columns. Blackhole panels are 640×640, Enigma panels are 512×512, Footsteps loops are 504×288, and DakinPexc panels are 480×480. Sorceress provides the compatible base stimuli. The generator uses numbers and letters inside the images so the same media works in English and Romanian. Regenerate older catalogs to replace comparison assets with English embedded labels. The active [technical specification](../.dev/perceptual_illusion_captcha_specification.md) lists all 10 categories, their scoring, and source requirements.

## Catalog and media

The backend loads `backend/illusion_generation/illusions/manifest.json` and serves media from its sibling `assets/` directory. It samples one pregenerated item per selected category at session start. Extra challenges use unseen items first. Once the catalog is exhausted, items can repeat, with a different challenge on consecutive tests. A manifest with too few distinct categories for the requested session returns `503`. Production use with one-time issues requires a pool that atomically reserves entries and replenishes stock in the background.

- `get_input_file()` and `get_manifest()` load server-only challenge input from the illusions directory.
- `get_media_asset()` resolves paths beneath its asset directory; manifest media URLs use `/assets/<relative-path>`.
- Set `CAPTCHA_ILLUSIONS_DIR`, `CAPTCHA_DATA_DIR`, `CAPTCHA_ASSET_DIR`, or `CAPTCHA_MANIFEST_FILENAME` to override the defaults.

The manifest can be a list of challenge definitions or an object containing a `challenges` list. Each challenge needs `challenge_id`, `category`, and server-only `evaluation` with `pass_rules` and `fail_rules`. Client responses omit both `evaluation` and `generation` metadata; the latter can contain expected-answer hints and generator parameters.

For comparison questions, send a `single_select` option ID as `{"option":"panel_1"}`. Enigma uses `multi_select` with `{"selections":["panel_1"]}` and an exclusive `none` choice. The IDs come from the returned `input_config.options`.

Rules support `option_in`, `option_not_in`, `option_eq`, `swatch_in`, `slider_side`, `slider_abs_gte`, `slider_abs_lte`, `slider_gte`, `slider_lte`, `slider_eq`, `selection_count_gte`, `selection_count_lte`, `selection_count_eq`, `panel_count_gte`, `empty_click_count_gte`, `none_selected`, `selection_is_empty`, `field_eq`, `field_in`, `field_not_in`, `field_gte`, `field_lte`, `field_gt`, `field_lt`, and nested `all`/`any`. A `swatch_in` rule reads `swatch`, `selected_swatch`, or `option` from the submitted payload. Conditions in one rule object are combined with AND; use `any` for alternatives. A rule that is missing, malformed, or unrecognized does not pass.

## Backend flow

```mermaid
flowchart TD
    A[Frontend] -->|POST /api/session/start| B[Validate session settings]
    B --> B1[Prune expired sessions]
    B1 --> C[Read illusions/manifest.json]
    C --> D{Enough distinct categories?}
    D -->|No or manifest unavailable| E[Return 503]
    D -->|Yes| F[Sample categories without replacement]
    F --> G[Store session with absolute TTL and challenge start time]
    G --> H[Return first challenge without evaluation rules]
    H --> I[Frontend renders prompt and /assets media]
    I -->|GET /assets/path| J[Resolve path under illusions/assets]
    J --> K[Return media file]
    I -->|POST /api/session/id/submit| T{Session TTL expired?}
    T -->|Yes| T1[Delete session; return 410]
    T -->|No| U{Server challenge deadline passed?}
    U -->|Yes| U1[Record failed test; ignore submitted answer]
    U -->|No| L[Evaluate payload against hidden rules]
    U1 --> M
    L --> M{More initial challenges?}
    M -->|Yes| N[Advance session; return next challenge]
    N --> I
    M -->|No| O{Overall accuracy above 66%?}
    O -->|Yes| P[VERIFIED_HUMAN and token]
    O -->|No| Q{Twelve answers recorded?}
    Q -->|Yes| V[VERIFICATION_FAILED]
    Q -->|No| W[Add one challenge]
    W --> N
    A -->|GET /api/session/id/status| S{Session TTL expired?}
    S -->|Yes| T1
    S -->|No| R[Return progress or final status]
```

## Session API

- `POST /api/session/start` accepts the initial `total_tests` (3–11, default 5) and optional `max_time_per_test_sec` (default 45). A request may choose a shorter per-test timeout but cannot raise the server maximum.
- `POST /api/session/{session_id}/submit` accepts `payload`, non-negative `response_time_ms`, and the optional `current_test` returned by the API. Including `current_test` allows the same submission to be retried without counting it twice. The server uses its monotonic clock to measure elapsed time and counts a late submission as incorrect.
- After the initial challenges, overall accuracy must be strictly above 66% to pass. When the score is 66% or lower, the response stays `in_progress` and adds one challenge, up to 12 in total. Every answer in the session counts toward the score. If the score is still 66% or lower after the 12th answer, the response is `VERIFICATION_FAILED`.
- `GET /api/session/{session_id}/status`: returns progress or the final status. A `verification_token` is returned only after `VERIFIED_HUMAN`.

Sessions have an absolute 15-minute TTL by default. Expired sessions are removed on session API activity, and attempts to access an expired session return `410 Gone`. Set `CAPTCHA_SESSION_TTL_SECONDS` to configure the TTL (1–86400 seconds), and `CAPTCHA_MAX_TIME_PER_TEST_SEC` to configure the server-enforced per-test ceiling (1–3600 seconds). Session data is in-memory and lost on restart; use shared persistent storage and add rate limiting at the edge for multi-worker or production deployments.

## Test the flow

From the repository root, run the unit and manifest-backed integration tests:

```powershell
.\backend\.venv\Scripts\python.exe -m unittest backend.tests.test_server -v
```

The tests cover timeout, session expiry, and both outcomes on the 12th challenge. The manifest-backed tests also confirm that the generated assets exist and a session can return `VERIFIED_HUMAN`.

For a live HTTP smoke test, start Uvicorn using the command above, then in another PowerShell terminal:

```powershell
$base = "http://127.0.0.1:8000"
$session = Invoke-RestMethod "$base/api/session/start" -Method Post `
  -ContentType "application/json" -Body '{"total_tests":3}'
Invoke-WebRequest "$base$($session.challenge.assets[0].url)" -UseBasicParsing

$body = '{"payload":{},"response_time_ms":1}'
1..3 | ForEach-Object {
  $result = Invoke-RestMethod "$base/api/session/$($session.session_id)/submit" `
    -Method Post -ContentType "application/json" -Body $body
}
Invoke-RestMethod "$base/api/session/$($session.session_id)/status"
```

The empty payloads count as incorrect. The session should still be `in_progress` with `current_test` and `total_tests` both set to 4.
