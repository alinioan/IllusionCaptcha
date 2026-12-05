# How the optical illusion CAPTCHA works

The CAPTCHA is a Python library that runs inside a server application. The application handles HTTP requests and displays the puzzles in the browser. The library generates fresh images, tracks attempts, and returns a pass or fail result.

| File | Role |
| --- | --- |
| [illusion_captcha.py](illusion_captcha.py) | Public API, challenge IDs, answer verification, and SQLite storage. |
| [_illusion_captcha_images.py](_illusion_captcha_images.py) | Procedural image generation with Pillow. |
| [test_illusion_captcha.py](test_illusion_captcha.py) | Tests for verification, expiry, concurrent submissions, rate limits, and PNG output. |

## What the user sees

A default challenge has four rounds, each with six images and one correct choice. The library shuffles the order of the Café Wall and Kanizsa renderers in pairs and chooses the correct image index independently for each round.

- **Café Wall.** The prompt asks which pattern makes straight horizontal lines look tilted. Every image has straight mortar lines. In the correct image, every other tile row is shifted sideways. The comparison images have aligned tile edges. Tile dimensions, colors, mortar, and crop placement vary.
- **Kanizsa.** The prompt asks which image suggests a triangle or square in the center. The correct image arranges three or four disks so their missing wedges point inward. The comparison images turn two wedges away. The design varies in rotation, size, spacing, and color.

Pillow renders each image as a 216 × 168 PNG in memory. The renderer uses a fixed-size palette and uncompressed PNG output to keep file lengths uniform and avoid giving away choices through differences in file size.

## How a challenge is issued

The server calls `Captcha.issue(session=..., action=..., client_key=...)`. The session identifies the browser session, the action identifies the operation being protected, and the client key groups traffic for rate limiting. The app supplies all three values from trusted server context.

The method first reserves an issuance attempt in SQLite. This happens before image rendering, so a request over the limit raises `RateLimited` without doing the rendering work. It then generates a random 43-character challenge ID and renders the images. A cryptographic randomness source chooses the challenge ID, correct indices, and rendering parameters.

The returned `Challenge` contains an `id` and an ordered tuple of rounds. Each round provides a prompt and a tuple of PNG bytes. The browser receives those fields and submits one zero-based image index for each round, in order.

## What SQLite stores

| Table | Contents |
| --- | --- |
| `captcha_challenges` | A keyed hash of the challenge ID, keyed hashes binding it to the session and action, a keyed hash of the correct index sequence, and the expiration time. |
| `captcha_attempts` | The operation type, timestamp, and keyed identifiers for the session and client. |

The keyed hashes use HMAC-SHA-256 and a server secret of at least 32 bytes. The answer hash also incorporates the challenge ID hash, so equal answer sequences on different challenges produce different hashes. SQLite stores challenge and attempt state. The image bytes are passed directly to the application in the returned challenge.

SQLite gives local workers a shared record of issued challenges and attempts. Workers on the same host use the same database file, secret, and configuration. Old challenge and attempt rows are removed during rate-limit checks.

## How an answer is verified

1. The server calls `verify(challenge_id, choices, **context)` with the submitted selections and trusted context. A malformed challenge ID is rejected immediately.
2. The method checks the verification quota, then looks up the unexpired challenge and checks its session and action binding. The client key affects rate limits and can change between issuance and verification.
3. If the binding matches and the request is within its quota, the method deletes the challenge in the same SQLite write transaction as the lookup. Concurrent requests therefore cannot both claim it.
4. The method checks that the selections are integers from `0` through `5` and that there is exactly one per round. It calculates the answer hash and compares it with the stored hash. Every selection must match for `verify()` to return `True`.

A wrong answer or malformed selection list still consumes a matching challenge. An expired challenge fails verification. The application uses the result to decide whether to perform the protected operation.

## Default limits

Challenges expire after **three minutes**. Each row of the table gives the allowed attempts in a rolling **five-minute** window.

| Operation | Per session | Per client key | Across the database |
| --- | ---: | ---: | ---: |
| Issue | 5 | 30 | 300 |
| Verify | 10 | 60 | 1,200 |

`Captcha(...)` accepts `rounds`, `ttl_seconds`, `window_seconds`, `issue_limits`, and `verify_limits` as keyword arguments. The last two take `RateLimits` values. Six images per round is fixed by the renderers.

## Application integration

Initialize the library once per worker using a SQLite path in an existing private directory and a persistent random secret. The rendering dependency is Pillow.

```python
from illusion_captcha import Captcha

captcha = Captcha(database_path, secret)

# In the challenge endpoint
context = dict(session=server_session_id, action="signup", client_key=network_key)
challenge = captcha.issue(**context)

# In the signup endpoint
context = dict(session=request_session_id, action="signup", client_key=request_network_key)
passed = captcha.verify(submitted_id, submitted_choices, **context)
```

In the browser, present each round's images in the returned order so the submitted indices match what the server expects. The application handles delivery, sessions, and the protected operation itself. It also provides an accessible verification path for users who cannot complete the visual puzzle.

## What the tests establish

The implementation grades answers against the known geometry of the generated images. Measuring how strongly a person perceives an illusion would require a calibrated scoring model. The tests exercise expiration, cross-session and cross-action rejection, one-time consumption, concurrent verification, attempt limits, and image output. Estimates of human completion and bot resistance would require separate evaluation. The visual geometry remains measurable from the pixels, so the puzzle fits as one layer of a broader abuse-control system.

```bash
venv/bin/python -B -m unittest -v test_illusion_captcha
```
