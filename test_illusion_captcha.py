import secrets
import unittest
from concurrent.futures import ThreadPoolExecutor
from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Barrier
from unittest.mock import patch

from PIL import Image

from illusion_captcha import Captcha, RateLimited, RateLimits


class CaptchaTests(unittest.TestCase):
    def setUp(self):
        work = TemporaryDirectory()
        self.addCleanup(work.cleanup)
        self.database = Path(work.name) / "captcha.sqlite3"
        self.secret = secrets.token_bytes(32)
        self.captcha = Captcha(self.database, self.secret)
        self.context = dict(session="server-session", action="signup", client_key="network")
        self.answers = []

    def issue_with_known_answers(self):
        def render(rng, answer):
            self.answers.append(answer)
            return "Prompt", (b"png",) * 6

        self.answers.clear()
        with patch("illusion_captcha.RENDERERS", (render,)):
            return self.captcha.issue(**self.context)

    def test_verification_is_bound_to_session_and_action_and_single_use(self):
        challenge = self.issue_with_known_answers()
        for field in ("session", "action"):
            other_context = {**self.context, field: "another"}
            self.assertFalse(self.captcha.verify(challenge.id, self.answers, **other_context))
        self.assertTrue(self.captcha.verify(challenge.id, self.answers, **self.context))
        self.assertFalse(self.captcha.verify(challenge.id, self.answers, **self.context))

    def test_incorrect_or_malformed_submission_consumes_challenge(self):
        for malformed in (False, True):
            challenge = self.issue_with_known_answers()
            wrong = [] if malformed else [(answer + 1) % 6 for answer in self.answers]
            self.assertFalse(self.captcha.verify(challenge.id, wrong, **self.context))
            self.assertFalse(self.captcha.verify(challenge.id, self.answers, **self.context))

    def test_expired_challenge_is_rejected(self):
        with patch("illusion_captcha.time.time", return_value=1000):
            challenge = self.issue_with_known_answers()
        with patch("illusion_captcha.time.time", return_value=1180):
            self.assertFalse(self.captcha.verify(challenge.id, self.answers, **self.context))

    def test_only_one_worker_can_consume_challenge(self):
        challenge = self.issue_with_known_answers()
        second_worker = Captcha(self.database, self.secret)
        barrier = Barrier(2)

        def submit(worker):
            barrier.wait(timeout=5)
            return worker.verify(challenge.id, self.answers, **self.context)

        with ThreadPoolExecutor(max_workers=2) as executor:
            results = list(executor.map(submit, (self.captcha, second_worker)))
        self.assertEqual(sorted(results), [False, True])

    def test_client_issue_limit_applies_across_sessions_and_expires(self):
        self.captcha = Captcha(self.database, self.secret, issue_limits=RateLimits(1, 2, 10))
        with patch("illusion_captcha.time.time", return_value=1000):
            self.issue_with_known_answers()
            with self.assertRaises(RateLimited):
                self.issue_with_known_answers()
            self.context["session"] = "second"
            self.issue_with_known_answers()
            self.context["session"] = "third"
            with self.assertRaises(RateLimited):
                self.issue_with_known_answers()
        with patch("illusion_captcha.time.time", return_value=1300):
            self.issue_with_known_answers()

    def test_validly_formed_unknown_token_counts_toward_verify_limit(self):
        self.captcha = Captcha(self.database, self.secret, verify_limits=RateLimits(1, 2, 10))
        challenge = self.issue_with_known_answers()
        self.assertFalse(self.captcha.verify(secrets.token_urlsafe(32), [], **self.context))
        self.assertFalse(self.captcha.verify(challenge.id, self.answers, **self.context))

    def test_all_public_images_have_same_dimensions_and_length(self):
        challenge = self.captcha.issue(**self.context)
        self.assertEqual(len(challenge.rounds), 4)
        prompts = [round_.prompt for round_ in challenge.rounds]
        self.assertEqual(sum("tilted" in prompt for prompt in prompts), 2)
        self.assertEqual(sum("center" in prompt for prompt in prompts), 2)
        png_lengths = set()
        for round_ in challenge.rounds:
            self.assertEqual(len(round_.images), 6)
            for image_bytes in round_.images:
                png_lengths.add(len(image_bytes))
                with Image.open(BytesIO(image_bytes)) as image:
                    self.assertEqual(image.format, "PNG")
                    self.assertEqual(image.size, (216, 168))
                    image.verify()
        self.assertEqual(len(png_lengths), 1)


if __name__ == "__main__":
    unittest.main()
