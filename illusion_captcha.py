"""Server-side CAPTCHA using freshly generated optical illusions.

On startup, initialize an instance with a private database path and a
persistent key generated with secrets.token_bytes(32). Issue challenges
and check answers at the server boundary:

    captcha = Captcha(database_path, secret)
    context = dict(session=server_session_id, action="signup", client_key=network_key)
    challenge = captcha.issue(**context)
    # Render challenge.rounds in order. Each contains a prompt and PNG bytes.
    # Submit the challenge ID and one zero-based image index per round.
    passed = captcha.verify(submitted_id, submitted_choices, **context)

Reconstruct context at both endpoints. Derive the session from a validated
session cookie, the action from the protected endpoint, and the client key
from the peer address or a client address established by a trusted proxy.
Use private, no-store responses. Handle RateLimited as HTTP 429 at issuance,
limit request body size, and enforce the protected action on the server
after a successful verification. Treat database errors as service errors
and keep the operation gated.

Workers on one host should use the same local database, secret, and config
so they share attempt limits and one-time challenge state. The default
window is five minutes. Expired challenges and attempts are removed during
issue and verify transactions. Serve the visual challenge alongside an
accessible verification path and upstream abuse controls.
"""

import hmac
import os
import re
import sqlite3
import time
from contextlib import closing, contextmanager
from dataclasses import dataclass
from pathlib import Path
from secrets import SystemRandom, token_urlsafe

from _illusion_captcha_images import CHOICES_PER_ROUND, RENDERERS


_TOKEN_PATTERN = re.compile(r"[A-Za-z0-9_-]{43}")
_RNG = SystemRandom()
_SCHEMA = """
CREATE TABLE IF NOT EXISTS captcha_challenges (
    token BLOB PRIMARY KEY NOT NULL,
    binding BLOB NOT NULL,
    solution BLOB NOT NULL,
    expires REAL NOT NULL
);
CREATE INDEX IF NOT EXISTS captcha_expiry ON captcha_challenges(expires);

CREATE TABLE IF NOT EXISTS captcha_attempts (
    operation TEXT NOT NULL,
    attempted_at REAL NOT NULL,
    session_key BLOB NOT NULL,
    client_key BLOB NOT NULL
);
CREATE INDEX IF NOT EXISTS captcha_attempt_expiry
    ON captcha_attempts(attempted_at);
CREATE INDEX IF NOT EXISTS captcha_attempt_operation
    ON captcha_attempts(operation, attempted_at);
CREATE INDEX IF NOT EXISTS captcha_attempt_session
    ON captcha_attempts(operation, session_key, attempted_at);
CREATE INDEX IF NOT EXISTS captcha_attempt_client
    ON captcha_attempts(operation, client_key, attempted_at);
"""


class RateLimited(RuntimeError):
    """Challenge issuance exceeded a server-side quota."""


@dataclass(frozen=True)
class RateLimits:
    per_session: int
    per_client: int
    total: int

    def __post_init__(self):
        counts = (self.per_session, self.per_client, self.total)
        if any(type(value) is not int or value < 1 for value in counts):
            raise ValueError("Rate limits must be positive integers")


@dataclass(frozen=True)
class Round:
    prompt: str
    images: tuple[bytes, ...]


@dataclass(frozen=True)
class Challenge:
    id: str
    rounds: tuple[Round, ...]


class Captcha:
    """Issue and verify one-time challenges backed by a local SQLite database.

    Use a shared database path and secret across workers on the same host.
    Session, action and client key must come from trusted server context.
    """

    def __init__(
        self,
        database: str | Path,
        secret: bytes,
        *,
        rounds: int = 4,
        ttl_seconds: int = 180,
        window_seconds: int = 300,
        issue_limits: RateLimits = RateLimits(5, 30, 300),
        verify_limits: RateLimits = RateLimits(10, 60, 1200),
    ):
        if not isinstance(secret, bytes) or len(secret) < 32:
            raise ValueError("Provide at least 32 bytes from a cryptographic random source")
        if type(rounds) is not int or not 2 <= rounds <= 6:
            raise ValueError("rounds must be between 2 and 6")
        if type(ttl_seconds) is not int or not 1 <= ttl_seconds <= 600:
            raise ValueError("ttl_seconds must be between 1 and 600")
        if type(window_seconds) is not int or not 1 <= window_seconds <= 3600:
            raise ValueError("window_seconds must be between 1 and 3600")
        if not isinstance(issue_limits, RateLimits) or not isinstance(verify_limits, RateLimits):
            raise TypeError("issue_limits and verify_limits must be RateLimits")

        self._database = Path(database).resolve()
        self._secret = secret
        self._round_count = rounds
        self._ttl_seconds = ttl_seconds
        self._window_seconds = window_seconds
        self._issue_limits = issue_limits
        self._verify_limits = verify_limits
        # Protect newly created databases even under a permissive umask.
        try:
            fd = os.open(self._database, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        except FileExistsError:
            pass
        else:
            os.close(fd)
        with closing(sqlite3.connect(self._database)) as db:
            db.executescript(_SCHEMA)

    @contextmanager
    def _transaction(self):
        with closing(sqlite3.connect(self._database)) as db, db:
            db.execute("BEGIN IMMEDIATE")
            yield db

    def _digest(self, purpose: bytes, data: bytes) -> bytes:
        return hmac.digest(self._secret, purpose + b"\0" + data, "sha256")

    def _context(self, session: str, action: str, client_key: str):
        if any(not isinstance(value, str) or not 1 <= len(value) <= 512
               for value in (session, action, client_key)):
            raise ValueError("Session, action and client key must be nonempty strings")
        session_hash = self._digest(b"session", session.encode())
        action_hash = self._digest(b"action", action.encode())
        client_hash = self._digest(b"client", client_key.encode())
        return session_hash, client_hash, session_hash + action_hash

    def _reserve_attempt(self, db, operation, limits, session_hash, client_hash, now):
        cutoff = now - self._window_seconds
        db.execute("DELETE FROM captcha_challenges WHERE expires <= ?", (now,))
        db.execute("DELETE FROM captcha_attempts WHERE attempted_at <= ?", (cutoff,))
        count = "SELECT COUNT(*) FROM captcha_attempts WHERE operation = ? AND attempted_at > ?"
        checks = (
            (count, (operation, cutoff), limits.total),
            (count + " AND session_key = ?", (operation, cutoff, session_hash), limits.per_session),
            (count + " AND client_key = ?", (operation, cutoff, client_hash), limits.per_client),
        )
        if any(db.execute(query, params).fetchone()[0] >= limit
               for query, params, limit in checks):
            return False
        db.execute(
            """INSERT INTO captcha_attempts (operation, attempted_at, session_key, client_key)
               VALUES (?, ?, ?, ?)""",
            (operation, now, session_hash, client_hash),
        )
        return True

    def issue(self, *, session: str, action: str, client_key: str) -> Challenge:
        """Return the public challenge ID, prompts and PNG bytes."""
        session_hash, client_hash, binding = self._context(session, action, client_key)
        with self._transaction() as db:
            allowed = self._reserve_attempt(
                db, "issue", self._issue_limits, session_hash, client_hash, time.time()
            )
        if not allowed:
            raise RateLimited("Challenge issuance limit reached")

        token = token_urlsafe(32)
        token_hash = self._digest(b"token", token.encode("ascii"))
        rounds, answers = [], []
        renderers = []
        while len(renderers) < self._round_count:
            renderers.extend(_RNG.sample(RENDERERS, k=len(RENDERERS)))
        for render in renderers[:self._round_count]:
            answer = _RNG.randrange(CHOICES_PER_ROUND)
            prompt, images = render(_RNG, answer)
            rounds.append(Round(prompt, images))
            answers.append(answer)

        solution = self._digest(b"solution", token_hash + bytes(answers))
        with self._transaction() as db:
            db.execute(
                """INSERT INTO captcha_challenges (token, binding, solution, expires)
                   VALUES (?, ?, ?, ?)""",
                (token_hash, binding, solution, time.time() + self._ttl_seconds),
            )
        return Challenge(token, tuple(rounds))

    def verify(
        self,
        challenge_id: str,
        choices: list[int] | tuple[int, ...],
        *,
        session: str,
        action: str,
        client_key: str,
    ) -> bool:
        """Check zero-based selections and consume the bound challenge on submission."""
        if (not isinstance(challenge_id, str) or len(challenge_id) != 43
                or not _TOKEN_PATTERN.fullmatch(challenge_id)):
            return False
        session_hash, client_hash, binding = self._context(session, action, client_key)
        token_hash = self._digest(b"token", challenge_id.encode("ascii"))
        with self._transaction() as db:
            if not self._reserve_attempt(
                db, "verify", self._verify_limits, session_hash, client_hash, time.time()
            ):
                return False
            row = db.execute(
                "SELECT binding, solution FROM captcha_challenges WHERE token = ?",
                (token_hash,),
            ).fetchone()
            if row is None or not hmac.compare_digest(binding, row[0]):
                return False
            # The write lock spans the lookup and delete, even across processes.
            db.execute("DELETE FROM captcha_challenges WHERE token = ?", (token_hash,))

        if (type(choices) not in (list, tuple) or len(choices) != self._round_count
                or any(type(choice) is not int or not 0 <= choice < CHOICES_PER_ROUND
                       for choice in choices)):
            return False
        submitted = self._digest(b"solution", token_hash + bytes(choices))
        return hmac.compare_digest(submitted, row[1])
