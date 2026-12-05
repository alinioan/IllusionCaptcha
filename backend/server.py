import json
import os
import random
import secrets
import threading
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field


BACKEND_DIR = Path(__file__).resolve().parent
DATA_DIR = Path(os.environ.get("CAPTCHA_DATA_DIR", BACKEND_DIR / "data")).resolve()
ASSET_DIR = Path(os.environ.get("CAPTCHA_ASSET_DIR", BACKEND_DIR / "static" / "assets")).resolve()
MANIFEST_FILENAME = os.environ.get("CAPTCHA_MANIFEST_FILENAME", "manifest.json")
DEFAULT_TOTAL_TESTS = 5
DEFAULT_MIN_PASSES = 4
DEFAULT_MAX_TIME_PER_TEST_SEC = 45

app = FastAPI(title="Perceptual Illusion CAPTCHA API")
_sessions: dict[str, "Session"] = {}
_sessions_lock = threading.Lock()


class ManifestError(Exception):
    """Raised when the challenge catalog is missing or malformed."""


class StartSessionRequest(BaseModel):
    total_tests: int = Field(default=DEFAULT_TOTAL_TESTS, ge=3, le=11)
    min_passes_required: int | None = Field(default=None, ge=1, le=11)
    max_time_per_test_sec: int = Field(default=DEFAULT_MAX_TIME_PER_TEST_SEC, gt=0)


class SubmitRequest(BaseModel):
    payload: dict[str, Any]
    response_time_ms: int = Field(ge=0)


@dataclass
class Session:
    challenges: list[dict[str, Any]]
    min_passes_required: int
    max_time_per_test_sec: int
    current_index: int = 0
    passed: int = 0
    results: list[dict[str, Any]] = field(default_factory=list)
    status: str = "in_progress"
    verification_token: str | None = None


def _resolve_under(root: Path, relative_path: str) -> Path:
    candidate = (root / relative_path).resolve()
    if not candidate.is_relative_to(root):
        raise HTTPException(status_code=404, detail="File not found")
    return candidate


def get_input_file(relative_path: str) -> Path:
    """Resolve a future input file beneath the backend data directory."""
    path = _resolve_under(DATA_DIR, relative_path)
    if not path.is_file():
        raise FileNotFoundError(f"Input file not found: {relative_path}")
    return path


def get_media_asset(relative_path: str) -> Path:
    """Resolve a future challenge asset beneath the backend asset directory."""
    path = _resolve_under(ASSET_DIR, relative_path)
    if not path.is_file():
        raise FileNotFoundError(f"Media asset not found: {relative_path}")
    return path


def get_manifest() -> dict[str, Any] | list[dict[str, Any]]:
    try:
        manifest_path = get_input_file(MANIFEST_FILENAME)
        with manifest_path.open("r", encoding="utf-8") as manifest_file:
            manifest = json.load(manifest_file)
    except (FileNotFoundError, json.JSONDecodeError) as error:
        raise ManifestError("Challenge manifest is unavailable or invalid") from error

    if isinstance(manifest, list):
        challenges = manifest
    elif isinstance(manifest, dict):
        challenges = manifest.get("challenges")
    else:
        challenges = None
    if not isinstance(challenges, list) or not challenges:
        raise ManifestError("Challenge manifest must contain a non-empty challenges list")
    if any(
        not isinstance(challenge, dict)
        or not isinstance(challenge.get("challenge_id"), str)
        or not isinstance(challenge.get("category"), str)
        or not isinstance(challenge.get("evaluation"), dict)
        for challenge in challenges
    ):
        raise ManifestError("Every challenge must define its ID, category, and evaluation")
    return manifest


def get_challenges() -> list[dict[str, Any]]:
    """Get challenge definitions from the server-only manifest input file."""
    manifest = get_manifest()
    if isinstance(manifest, list):
        return manifest
    return manifest["challenges"]


def _public_challenge(challenge: dict[str, Any]) -> dict[str, Any]:
    return {key: value for key, value in challenge.items() if key != "evaluation"}


def _number_from_payload(payload: dict[str, Any], preferred_key: str = "slider") -> float | None:
    aliases = {
        "slider": ("slider", "intensity", "estimate", "value"),
        "intensity": ("intensity", "slider", "value"),
        "estimate": ("estimate", "slider", "value"),
    }
    for key in aliases.get(preferred_key, (preferred_key,)):
        value = payload.get(key)
        if isinstance(value, (int, float)) and not isinstance(value, bool):
            return float(value)
    return None


def _matches_rule(payload: dict[str, Any], rules: dict[str, Any]) -> bool:
    if not rules:
        return False

    option = payload.get("option", payload.get("choice", payload.get("selected_option")))
    for key, expected in rules.items():
        if key in ("all", "any"):
            if not isinstance(expected, list) or not expected or any(
                not isinstance(condition, dict) for condition in expected
            ):
                return False
            matched = (
                all(_matches_rule(payload, condition) for condition in expected)
                if key == "all"
                else any(_matches_rule(payload, condition) for condition in expected)
            )
            if not matched:
                return False
            continue
        if key == "option_in":
            if not isinstance(expected, list) or option not in expected:
                return False
            continue
        if key == "option_not_in":
            if not isinstance(expected, list) or option in expected:
                return False
            continue
        if key == "option_eq":
            if option != expected:
                return False
            continue
        if key in ("slider_abs_gte", "slider_abs_lte", "slider_gte", "slider_lte", "slider_eq"):
            number = _number_from_payload(payload)
            if (
                number is None
                or not isinstance(expected, (int, float))
                or isinstance(expected, bool)
            ):
                return False
            comparisons = {
                "slider_abs_gte": abs(number) >= expected,
                "slider_abs_lte": abs(number) <= expected,
                "slider_gte": number >= expected,
                "slider_lte": number <= expected,
                "slider_eq": number == expected,
            }
            if not comparisons[key]:
                return False
            continue
        if key in ("selection_count_gte", "selection_count_lte", "selection_count_eq"):
            selections = payload.get("selections", payload.get("selected"))
            if (
                not isinstance(selections, list)
                or not isinstance(expected, int)
                or isinstance(expected, bool)
            ):
                return False
            comparisons = {
                "selection_count_gte": len(selections) >= expected,
                "selection_count_lte": len(selections) <= expected,
                "selection_count_eq": len(selections) == expected,
            }
            if not comparisons[key]:
                return False
            continue
        if key in ("none_selected", "selection_is_empty"):
            explicit_none = payload.get("none", payload.get("none_selected"))
            selections = payload.get("selections", payload.get("selected"))
            if isinstance(explicit_none, bool):
                is_empty = explicit_none
            elif isinstance(selections, list):
                is_empty = not selections
            else:
                return False
            if not isinstance(expected, bool) or is_empty is not expected:
                return False
            continue
        if key.startswith("field_"):
            if not isinstance(expected, dict) or not isinstance(expected.get("field"), str):
                return False
            if expected["field"] not in payload:
                return False
            value = payload.get(expected["field"])
            target = expected.get("value")
            operation = key[6:]
            if operation == "in":
                matched = isinstance(target, list) and value in target
            elif operation == "not_in":
                matched = isinstance(target, list) and value not in target
            elif operation in ("eq", "gte", "lte", "gt", "lt"):
                if operation != "eq" and (
                    not isinstance(value, (int, float))
                    or isinstance(value, bool)
                    or not isinstance(target, (int, float))
                    or isinstance(target, bool)
                ):
                    return False
                matched = {
                    "eq": value == target,
                    "gte": value >= target if isinstance(value, (int, float)) else False,
                    "lte": value <= target if isinstance(value, (int, float)) else False,
                    "gt": value > target if isinstance(value, (int, float)) else False,
                    "lt": value < target if isinstance(value, (int, float)) else False,
                }[operation]
            else:
                return False
            if not matched:
                return False
            continue
        return False
    return True


def evaluate_submission(challenge: dict[str, Any], payload: dict[str, Any]) -> bool:
    evaluation = challenge.get("evaluation")
    if not isinstance(evaluation, dict):
        return False
    pass_rules = evaluation.get("pass_rules")
    fail_rules = evaluation.get("fail_rules")
    if isinstance(pass_rules, dict) and _matches_rule(payload, pass_rules):
        return True
    if isinstance(fail_rules, dict) and _matches_rule(payload, fail_rules):
        return False
    return False


def _session_response(session_id: str, session: Session) -> dict[str, Any]:
    response: dict[str, Any] = {
        "session_id": session_id,
        "status": session.status,
        "total_tests": len(session.challenges),
        "current_test": min(session.current_index + 1, len(session.challenges)),
    }
    if session.status == "in_progress":
        response["challenge"] = _public_challenge(session.challenges[session.current_index])
    elif session.status == "VERIFIED_HUMAN":
        response["verification_token"] = session.verification_token
    return response


@app.post("/api/session/start")
def start_session(request: StartSessionRequest) -> dict[str, Any]:
    try:
        available = get_challenges()
    except ManifestError as error:
        raise HTTPException(status_code=503, detail=str(error)) from error

    by_category: dict[str, list[dict[str, Any]]] = {}
    for challenge in available:
        by_category.setdefault(challenge["category"], []).append(challenge)
    if len(by_category) < request.total_tests:
        raise HTTPException(
            status_code=503,
            detail=f"At least {request.total_tests} distinct challenge categories are required",
        )

    selected_categories = random.sample(list(by_category), request.total_tests)
    selected = [random.choice(by_category[category]) for category in selected_categories]
    min_passes = request.min_passes_required
    if min_passes is None:
        min_passes = min(DEFAULT_MIN_PASSES, request.total_tests)
    if min_passes > request.total_tests:
        raise HTTPException(
            status_code=422,
            detail="min_passes_required cannot exceed total_tests",
        )

    session_id = secrets.token_urlsafe(24)
    session = Session(
        challenges=selected,
        min_passes_required=min_passes,
        max_time_per_test_sec=request.max_time_per_test_sec,
    )
    with _sessions_lock:
        _sessions[session_id] = session
    return _session_response(session_id, session)


@app.post("/api/session/{session_id}/submit")
def submit_session(session_id: str, request: SubmitRequest) -> dict[str, Any]:
    with _sessions_lock:
        session = _sessions.get(session_id)
        if session is None:
            raise HTTPException(status_code=404, detail="Session not found")
        if session.status != "in_progress":
            raise HTTPException(status_code=409, detail="Session is already complete")

        current_challenge = session.challenges[session.current_index]
        passed = evaluate_submission(current_challenge, request.payload)
        session.passed += int(passed)
        session.results.append(
            {
                "challenge_id": current_challenge["challenge_id"],
                "category": current_challenge["category"],
                "verdict": "PASS" if passed else "FAIL",
                "response_time_ms": request.response_time_ms,
            }
        )
        session.current_index += 1
        if session.current_index < len(session.challenges):
            return _session_response(session_id, session)

        if session.passed >= session.min_passes_required:
            session.status = "VERIFIED_HUMAN"
            session.verification_token = secrets.token_urlsafe(32)
        else:
            session.status = "VERIFICATION_FAILED"
        return _session_response(session_id, session)


@app.get("/api/session/{session_id}/status")
def get_session_status(session_id: str) -> dict[str, Any]:
    with _sessions_lock:
        session = _sessions.get(session_id)
        if session is None:
            raise HTTPException(status_code=404, detail="Session not found")
        return _session_response(session_id, session)


@app.get("/assets/{asset_path:path}")
def get_asset(asset_path: str) -> FileResponse:
    try:
        path = get_media_asset(asset_path)
    except FileNotFoundError as error:
        raise HTTPException(status_code=404, detail="Media asset not found") from error
    return FileResponse(path)
