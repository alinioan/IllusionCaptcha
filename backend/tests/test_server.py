import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from fastapi import HTTPException

from backend import server


def challenge(challenge_id: str, category: str, option: str) -> dict:
    return {
        "challenge_id": challenge_id,
        "category": category,
        "media_type": "single_image",
        "assets": [],
        "prompt": "Choose what you see.",
        "input_type": "radio",
        "evaluation": {
            "pass_rules": {"option_in": [option]},
            "fail_rules": {"option_in": ["geometric"]},
        },
    }


class BackendTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp_dir = tempfile.TemporaryDirectory()
        self.data_dir = Path(self.temp_dir.name) / "data"
        self.asset_dir = Path(self.temp_dir.name) / "assets"
        self.data_dir.mkdir()
        self.asset_dir.mkdir()
        self.data_patch = patch.object(server, "DATA_DIR", self.data_dir)
        self.asset_patch = patch.object(server, "ASSET_DIR", self.asset_dir)
        self.data_patch.start()
        self.asset_patch.start()
        self.sessions_patch = patch.dict(server._sessions, {}, clear=True)
        self.sessions_patch.start()

    def tearDown(self) -> None:
        self.sessions_patch.stop()
        self.asset_patch.stop()
        self.data_patch.stop()
        self.temp_dir.cleanup()

    def write_manifest(self) -> None:
        challenges = [
            challenge(f"challenge_{index}", f"category_{index}", "illusion")
            for index in range(3)
        ]
        (self.data_dir / "manifest.json").write_text(
            json.dumps({"challenges": challenges}),
            encoding="utf-8",
        )

    def test_start_and_submit_never_reveal_evaluation_or_intermediate_verdict(self) -> None:
        self.write_manifest()
        started = server.start_session(server.StartSessionRequest(total_tests=3))

        self.assertNotIn("evaluation", started["challenge"])
        self.assertEqual(started["current_test"], 1)

        response = server.submit_session(
            started["session_id"],
            server.SubmitRequest(payload={"option": "illusion"}, response_time_ms=1200),
        )
        self.assertEqual(response["status"], "in_progress")
        self.assertNotIn("verdict", response)
        self.assertNotIn("score", response)
        self.assertNotIn("evaluation", response["challenge"])

    def test_completion_issues_token_only_after_required_passes(self) -> None:
        self.write_manifest()
        started = server.start_session(
            server.StartSessionRequest(total_tests=3, min_passes_required=2)
        )
        result = None
        for answer in ("illusion", "illusion", "geometric"):
            result = server.submit_session(
                started["session_id"],
                server.SubmitRequest(payload={"option": answer}, response_time_ms=1000),
            )

        self.assertEqual(result["status"], "VERIFIED_HUMAN")
        self.assertTrue(result["verification_token"])
        self.assertNotIn("score", result)

    def test_missing_manifest_returns_service_unavailable(self) -> None:
        with self.assertRaises(HTTPException) as raised:
            server.start_session(server.StartSessionRequest(total_tests=3))
        self.assertEqual(raised.exception.status_code, 503)

    def test_asset_getter_rejects_paths_outside_asset_directory(self) -> None:
        with self.assertRaises(HTTPException) as raised:
            server.get_media_asset("..\\outside.png")
        self.assertEqual(raised.exception.status_code, 404)

    def test_rule_matching_supports_compound_and_alternative_conditions(self) -> None:
        challenge_spec = {
            "evaluation": {
                "pass_rules": {
                    "all": [
                        {"option_in": ["slanted", "wavy"]},
                        {"slider_abs_gte": 2},
                    ]
                },
                "fail_rules": {
                    "any": [
                        {"option_eq": "parallel"},
                        {"slider_abs_lte": 1},
                    ]
                },
            }
        }

        self.assertTrue(server.evaluate_submission(challenge_spec, {"option": "wavy", "slider": -3}))
        self.assertFalse(server.evaluate_submission(challenge_spec, {"option": "parallel", "slider": 0}))
        self.assertFalse(server.evaluate_submission(challenge_spec, {"option": "wavy"}))

    def test_unknown_rule_fails_closed(self) -> None:
        challenge_spec = {
            "evaluation": {
                "pass_rules": {"unrecognized_rule": True},
                "fail_rules": {},
            }
        }
        self.assertFalse(server.evaluate_submission(challenge_spec, {"option": "anything"}))


if __name__ == "__main__":
    unittest.main()
