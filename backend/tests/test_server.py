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
        "generation": {"sorceress": {"args": {"expected_option": "secret"}}},
        "evaluation": {
            "pass_rules": {"option_in": [option]},
            "fail_rules": {"option_in": ["geometric"]},
        },
    }


def passing_payload(pass_rules: dict) -> dict:
    if "any" in pass_rules:
        return passing_payload(pass_rules["any"][0])

    payload: dict = {}
    if "option_in" in pass_rules:
        payload["option"] = pass_rules["option_in"][0]
    if "option_eq" in pass_rules:
        payload["option"] = pass_rules["option_eq"]
    if "field_in" in pass_rules:
        field_rule = pass_rules["field_in"]
        payload[field_rule["field"]] = field_rule["value"][0]
    if "swatch_in" in pass_rules:
        payload["swatch"] = pass_rules["swatch_in"][0]
    if "slider_gte" in pass_rules:
        payload["slider"] = pass_rules["slider_gte"]
    if "slider_abs_gte" in pass_rules:
        payload["slider"] = max(pass_rules["slider_abs_gte"], 1)
    if "slider_side" in pass_rules:
        side = pass_rules["slider_side"]
        magnitude = max(pass_rules.get("slider_abs_gte", 1), 1)
        payload["slider"] = -magnitude if side in ("-", "left") else magnitude
    if "panel_count_gte" in pass_rules:
        payload["selected_panels"] = [
            str(index) for index in range(pass_rules["panel_count_gte"])
        ]
    if "empty_click_count_gte" in pass_rules:
        payload["empty_click_count"] = pass_rules["empty_click_count_gte"]
    return payload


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

    def write_manifest(self, count: int = 3) -> None:
        challenges = [
            challenge(f"challenge_{index}", f"category_{index}", "illusion")
            for index in range(count)
        ]
        (self.data_dir / "manifest.json").write_text(
            json.dumps({"challenges": challenges}),
            encoding="utf-8",
        )

    def test_start_and_submit_never_reveal_evaluation_or_intermediate_verdict(self) -> None:
        self.write_manifest()
        started = server.start_session(server.StartSessionRequest(total_tests=3))

        self.assertNotIn("evaluation", started["challenge"])
        self.assertNotIn("generation", started["challenge"])
        self.assertEqual(started["current_test"], 1)

        response = server.submit_session(
            started["session_id"],
            server.SubmitRequest(payload={"option": "illusion"}, response_time_ms=1200),
        )
        self.assertEqual(response["status"], "in_progress")
        self.assertNotIn("verdict", response)
        self.assertNotIn("score", response)
        self.assertNotIn("evaluation", response["challenge"])

    def test_completion_issues_token_after_initial_tests_above_threshold(self) -> None:
        self.write_manifest()
        started = server.start_session(server.StartSessionRequest(total_tests=3))
        result = None
        for answer in ("illusion", "illusion", "geometric"):
            result = server.submit_session(
                started["session_id"],
                server.SubmitRequest(payload={"option": answer}, response_time_ms=1000),
            )

        self.assertEqual(result["status"], "VERIFIED_HUMAN")
        self.assertTrue(result["verification_token"])
        self.assertNotIn("score", result)

    def test_final_challenge_can_pass_or_end_the_session_without_another_retry(self) -> None:
        self.write_manifest(count=5)
        for final_answer, expected_status in (
            ("illusion", "VERIFIED_HUMAN"),
            ("geometric", "VERIFICATION_FAILED"),
        ):
            with self.subTest(final_answer=final_answer):
                response = server.start_session(server.StartSessionRequest(total_tests=3))
                session_id = response["session_id"]
                seen_ids = set()
                previous_id = None

                # Four misses followed by seven correct answers leave the score at 7/11.
                for test_number, answer in enumerate(
                    ["geometric"] * 4 + ["illusion"] * 7 + [final_answer], start=1
                ):
                    self.assertEqual(response["status"], "in_progress")
                    self.assertNotIn("verification_token", response)
                    self.assertEqual(response["current_test"], test_number)
                    challenge_id = response["challenge"]["challenge_id"]
                    self.assertNotEqual(challenge_id, previous_id)
                    if test_number <= 5:
                        self.assertNotIn(challenge_id, seen_ids)
                    seen_ids.add(challenge_id)
                    previous_id = challenge_id
                    submission = server.SubmitRequest(
                        payload={"option": answer}, response_time_ms=1, current_test=test_number
                    )
                    response = server.submit_session(session_id, submission)

                self.assertEqual(response["status"], expected_status)
                self.assertEqual(response["current_test"], 12)
                self.assertEqual(response["total_tests"], 12)
                self.assertNotIn("challenge", response)
                self.assertEqual("verification_token" in response, final_answer == "illusion")
                self.assertEqual(server.get_session_status(session_id), response)
                self.assertEqual(server.submit_session(session_id, submission), response)
                self.assertEqual(len(server._sessions[session_id].results), 12)

                with self.assertRaises(HTTPException) as raised:
                    server.submit_session(
                        session_id,
                        server.SubmitRequest(
                            payload={"option": "illusion"}, response_time_ms=1, current_test=13
                        ),
                    )
                self.assertEqual(raised.exception.status_code, 409)

    def test_missing_manifest_returns_service_unavailable(self) -> None:
        with self.assertRaises(HTTPException) as raised:
            server.start_session(server.StartSessionRequest(total_tests=3))
        self.assertEqual(raised.exception.status_code, 503)

    def test_late_answer_fails_using_server_clock_not_client_timing(self) -> None:
        self.write_manifest()
        with patch.object(server.time, "monotonic", return_value=100.0):
            started = server.start_session(
                server.StartSessionRequest(
                    total_tests=3,
                    max_time_per_test_sec=5,
                )
            )

        with patch.object(server.time, "monotonic", return_value=106.0):
            response = server.submit_session(
                started["session_id"],
                server.SubmitRequest(
                    payload={"option": "illusion"},
                    response_time_ms=0,
                ),
            )

        self.assertEqual(response["status"], "in_progress")
        session = server._sessions[started["session_id"]]
        self.assertEqual(session.passed, 0)
        self.assertEqual(session.results[0]["response_time_ms"], 6000)

    def test_session_ttl_expires_and_removes_session(self) -> None:
        self.write_manifest()
        with patch.object(server, "SESSION_TTL_SECONDS", 10):
            with patch.object(server.time, "monotonic", return_value=100.0):
                started = server.start_session(server.StartSessionRequest(total_tests=3))

            with patch.object(server.time, "monotonic", return_value=110.0):
                with self.assertRaises(HTTPException) as raised:
                    server.get_session_status(started["session_id"])

        self.assertEqual(raised.exception.status_code, 410)
        self.assertNotIn(started["session_id"], server._sessions)

    def test_session_ttl_is_swept_when_starting_another_session(self) -> None:
        self.write_manifest()
        with patch.object(server, "SESSION_TTL_SECONDS", 10):
            with patch.object(server.time, "monotonic", return_value=100.0):
                started = server.start_session(server.StartSessionRequest(total_tests=3))

            with patch.object(server.time, "monotonic", return_value=110.0):
                server.start_session(server.StartSessionRequest(total_tests=3))

        self.assertNotIn(started["session_id"], server._sessions)

    def test_client_cannot_increase_server_maximum_challenge_timeout(self) -> None:
        with self.assertRaises(ValueError):
            server.StartSessionRequest(
                max_time_per_test_sec=server.MAX_TIME_PER_TEST_SEC + 1
            )

    def test_asset_getter_rejects_paths_outside_asset_directory(self) -> None:
        with self.assertRaises(HTTPException) as raised:
            server.get_media_asset("../outside.png")
        self.assertEqual(raised.exception.status_code, 404)

    def test_asset_getter_supports_future_category_subdirectories(self) -> None:
        category_dir = self.asset_dir / "new_category"
        category_dir.mkdir()
        asset = category_dir / "illusion.png"
        asset.write_bytes(b"image")

        self.assertEqual(server.get_media_asset("new_category/illusion.png"), asset)

    def test_generated_manifest_assets_resolve_and_start_default_session(self) -> None:
        illusions_dir = server.ILLUSIONS_DIR
        manifest_path = illusions_dir / "manifest.json"
        if not manifest_path.is_file():
            self.skipTest("Generated illusion manifest is not present")

        with patch.object(server, "DATA_DIR", illusions_dir), patch.object(
            server, "ASSET_DIR", illusions_dir / "assets"
        ):
            challenges = server.get_challenges()
            self.assertTrue(challenges)
            for challenge_spec in challenges:
                for asset in challenge_spec.get("assets", []):
                    asset_path = asset["url"].removeprefix("/assets/")
                    served_asset = server.get_asset(asset_path)
                    self.assertTrue(Path(served_asset.path).is_file())

            session = server.start_session(server.StartSessionRequest())
            self.assertEqual(session["status"], "in_progress")
            self.assertNotIn("evaluation", session["challenge"])
            self.assertNotIn("generation", session["challenge"])

    def test_full_session_passes_with_current_generated_manifest(self) -> None:
        illusions_dir = server.ILLUSIONS_DIR
        if not (illusions_dir / "manifest.json").is_file():
            self.skipTest("Generated illusion manifest is not present")

        with patch.object(server, "DATA_DIR", illusions_dir):
            manifest_challenges = server.get_challenges()
            challenges_by_id = {
                challenge_spec["challenge_id"]: challenge_spec
                for challenge_spec in manifest_challenges
            }
            response = server.start_session(server.StartSessionRequest(total_tests=5))
            for _ in range(5):
                self.assertEqual(response["status"], "in_progress")
                public_challenge = response["challenge"]
                challenge_spec = challenges_by_id[public_challenge["challenge_id"]]
                self.assertNotIn("evaluation", public_challenge)
                self.assertNotIn("generation", public_challenge)
                response = server.submit_session(
                    response["session_id"],
                    server.SubmitRequest(
                        payload=passing_payload(
                            challenge_spec["evaluation"]["pass_rules"]
                        ),
                        response_time_ms=1,
                    ),
                )

        self.assertEqual(response["status"], "VERIFIED_HUMAN")
        self.assertTrue(response["verification_token"])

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

    def test_generated_manifest_rules_evaluate(self) -> None:
        panel_challenge = {
            "evaluation": {
                "pass_rules": {"panel_count_gte": 2},
                "fail_rules": {"option_in": ["none"]},
            }
        }
        dot_challenge = {
            "evaluation": {
                "pass_rules": {"empty_click_count_gte": 2},
                "fail_rules": {"option_in": ["none"]},
            }
        }
        whiteill_challenge = {
            "evaluation": {
                "pass_rules": {"slider_side": "-", "slider_abs_gte": 1},
                "fail_rules": {"slider_abs_lte": 0},
            }
        }

        self.assertTrue(
            server.evaluate_submission(
                panel_challenge, {"selected_panels": ["1", "2"]}
            )
        )
        self.assertTrue(
            server.evaluate_submission(dot_challenge, {"empty_click_count": 2})
        )
        self.assertTrue(
            server.evaluate_submission(whiteill_challenge, {"slider": -2})
        )
        chromatic_challenge = {
            "evaluation": {
                "pass_rules": {"swatch_in": ["C"]},
                "fail_rules": {"swatch_in": ["A", "B", "D"]},
            }
        }
        self.assertTrue(
            server.evaluate_submission(chromatic_challenge, {"swatch": "C"})
        )
        self.assertFalse(
            server.evaluate_submission(chromatic_challenge, {"swatch": "B"})
        )


if __name__ == "__main__":
    unittest.main()
