# CAPTCHA backend

## Run locally

From the repository root, install `backend\requirements.txt`, then run:

```powershell
python -m uvicorn backend.server:app --reload
```

The API is available at `http://127.0.0.1:8000`; OpenAPI docs are at `/docs`.

## Future data and media

No challenge inputs or media are required to import or start the application. Until a manifest is present, `POST /api/session/start` returns `503`.

- `get_input_file()` and `get_manifest()` load server-only challenge input from `backend\data\manifest.json`.
- `get_media_asset()` serves future files from `backend\static\assets`; media URLs in the manifest can use `/assets/<relative-path>`.
- Set `CAPTCHA_DATA_DIR`, `CAPTCHA_ASSET_DIR`, or `CAPTCHA_MANIFEST_FILENAME` to override these paths.

The manifest can be a list of challenge definitions or an object containing a `challenges` list. Each challenge needs `challenge_id`, `category`, and server-only `evaluation` with `pass_rules` and `fail_rules`. Other challenge fields (prompt, input configuration, and asset references) are sent to the client; `evaluation` is always removed.

Rules support `option_in`, `option_not_in`, `option_eq`, `slider_abs_gte`, `slider_abs_lte`, `slider_gte`, `slider_lte`, `slider_eq`, `selection_count_gte`, `selection_count_lte`, `selection_count_eq`, `none_selected`, `selection_is_empty`, `field_eq`, `field_in`, `field_not_in`, `field_gte`, `field_lte`, `field_gt`, `field_lt`, and nested `all`/`any`. Conditions in one rule object are combined with AND; use `any` for alternatives. A rule that is missing, malformed, or unrecognized does not pass.

## Session API

- `POST /api/session/start`: optional JSON `total_tests` (3–11, default 5), `min_passes_required` (default 4, capped to `total_tests`), and `max_time_per_test_sec` (default 45).
- `POST /api/session/{session_id}/submit`: JSON `payload` plus non-negative `response_time_ms`. A submission receives the next challenge, not its individual verdict.
- `GET /api/session/{session_id}/status`: returns progress or the final status. A `verification_token` is returned only after `VERIFIED_HUMAN`.

Sessions are in-memory and are lost when the process restarts; use shared persistent storage for multi-worker or production deployments.
