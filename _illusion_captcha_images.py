"""Procedural renderers for the CAPTCHA's visual rounds."""

from io import BytesIO
from math import atan2, cos, degrees, radians, sin
from secrets import SystemRandom

from PIL import Image, ImageDraw


SIZE = (216, 168)
CHOICES_PER_ROUND = 6


def _png(image: Image.Image) -> bytes:
    # Use a fixed-size pixel representation so file length cannot identify
    # the easier-to-compress pattern. PNG metadata contains no render inputs.
    indexed = image.quantize(colors=64)
    indexed.putpalette(bytes(indexed.getpalette()).ljust(768, b"\0"))
    output = BytesIO()
    indexed.save(output, "PNG", compress_level=0)
    return output.getvalue()


def _cafe_wall(rng: SystemRandom, answer: int) -> tuple[str, tuple[bytes, ...]]:
    width, height = SIZE
    tile = rng.randint(18, 30)
    row_height = rng.randint(16, 23)
    mortar_width = rng.choice((1, 2))
    dark = tuple(rng.randint(10, 48) for _ in range(3))
    light = tuple(rng.randint(219, 252) for _ in range(3))
    mortar = (rng.randint(107, 146),) * 3
    shift = rng.choice((-1, 1)) * rng.randint(tile * 2 // 5, tile // 2)

    images = []
    for choice in range(CHOICES_PER_ROUND):
        image = Image.new("RGB", SIZE, mortar)
        draw = ImageDraw.Draw(image)
        phase = rng.randrange(2 * tile)
        for row, y in enumerate(range(-rng.randrange(row_height), height, row_height)):
            offset = shift * (row % 2) if choice == answer else 0
            start = (phase + offset) % (2 * tile) - 2 * tile
            for col, x in enumerate(range(start, width, tile)):
                draw.rectangle(
                    (x, y, x + tile - 1, y + row_height - mortar_width - 1),
                    fill=(dark, light)[(row + col) % 2],
                )
        images.append(_png(image))
    return "Which pattern makes the straight horizontal lines look tilted?", tuple(images)


def _kanizsa(rng: SystemRandom, answer: int) -> tuple[str, tuple[bytes, ...]]:
    width, height = SIZE
    count = rng.choice((3, 4))
    shape = "triangle" if count == 3 else "square"
    rotation = rng.uniform(0, 360)
    spread = rng.randint(39, 50)
    radius = rng.randint(18, 24)
    background = tuple(rng.randint(216, 254) for _ in range(3))
    ink = tuple(rng.randint(18, 65) for _ in range(3))
    images = []
    # Turn at least two cutouts away from the contour in each distractor.
    pairs = [(a, b) for a in range(count) for b in range(a + 1, count)]
    rng.shuffle(pairs)

    distractor = 0
    for choice in range(CHOICES_PER_ROUND):
        image = Image.new("RGB", (2 * width, 2 * height), background)
        draw = ImageDraw.Draw(image)
        cx = width / 2 + rng.randint(-6, 6)
        cy = height / 2 + rng.randint(-6, 6)
        altered = ()
        if choice != answer:
            altered = pairs[distractor % len(pairs)]
            distractor += 1
        for corner in range(count):
            angle = radians(rotation + 360 * corner / count)
            dx, dy = spread * cos(angle), spread * sin(angle)
            x, y = cx + dx, cy + dy
            box = (2 * (x - radius), 2 * (y - radius),
                   2 * (x + radius), 2 * (y + radius))
            direction = degrees(atan2(-dy, -dx))
            if corner in altered:
                direction += rng.choice((-1, 1)) * rng.randint(75, 160)
            half_opening = 30 if count == 3 else 45
            draw.ellipse(box, fill=ink)
            draw.pieslice(box, direction - half_opening, direction + half_opening,
                          fill=background)
        images.append(_png(image.resize(SIZE, Image.Resampling.LANCZOS)))
    return f"Which image suggests a {shape} in the center?", tuple(images)


RENDERERS = (_cafe_wall, _kanizsa)
