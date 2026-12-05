"""Seeded motion-defined silhouettes on a shared stipple grid."""

import base64
import re
import zlib
from pathlib import Path

import numpy as np
from PIL import Image, ImageOps


SIZE = 544
FPS = 15
FRAME_COUNT = 3 * FPS
DISTRACTOR_GAP = 36
DEFAULT_OBJECTS = ("umbrella", "car", "cat", "star", "airplane", "sailboat", "tree")
PALETTES = (
    ((38, 63, 67), (69, 107, 111), (118, 144, 126), (172, 168, 127), (205, 194, 161), (140, 91, 80)),
    ((43, 53, 78), (72, 81, 117), (106, 128, 144), (156, 162, 167), (206, 191, 170), (129, 83, 105)),
    ((46, 61, 52), (80, 104, 79), (120, 139, 102), (163, 159, 103), (199, 186, 152), (128, 89, 73)),
)


def object_id(path: Path) -> str:
    identifier = path.stem.lower()
    if identifier == "none" or not re.fullmatch(r"[a-z0-9]+(?:[_-][a-z0-9]+)*", identifier):
        raise ValueError(f"Invalid silhouette object ID: {path.name}")
    return identifier


def read_silhouette(path: Path) -> Image.Image:
    with Image.open(path) as source:
        image = ImageOps.exif_transpose(source)
        alpha = image.convert("RGBA").getchannel("A")
        if alpha.getextrema()[0] < 128:
            mask = alpha.point(lambda value: 255 if value >= 128 else 0)
        else:
            gray = np.asarray(image.convert("L"), dtype=np.int16)
            border = np.concatenate((gray[0], gray[-1], gray[:, 0], gray[:, -1]))
            threshold = (int(gray.min()) + int(gray.max())) / 2
            foreground = gray < threshold if np.median(border) > threshold else gray > threshold
            mask = Image.fromarray(foreground.astype(np.uint8) * 255)
    bounds = mask.getbbox()
    if bounds is None or bounds[2] - bounds[0] < 8 or bounds[3] - bounds[1] < 8:
        raise ValueError(f"Empty or undersized silhouette: {path.name}")
    occupancy = np.asarray(mask, dtype=bool).mean()
    if not 0.01 <= occupancy <= 0.90:
        raise ValueError(f"Silhouette must contain an object and a background: {path.name}")
    if np.asarray(mask.crop(bounds), dtype=bool).mean() < 0.10:
        raise ValueError(f"Silhouette coverage is too sparse: {path.name}")
    return mask.crop(bounds)


def frame_durations() -> list[int]:
    # GIF stores centiseconds. Round cumulative times to keep the loop at exactly 3 seconds.
    ticks = [round(index * 100 / FPS) for index in range(FRAME_COUNT + 1)]
    return [10 * (end - start) for start, end in zip(ticks, ticks[1:])]


def _texture(rng: np.random.Generator, shape: tuple[int, int], block_size: int, ncolors: int) -> np.ndarray:
    rows, cols = (int(np.ceil(side / block_size)) for side in shape)
    return rng.integers(ncolors, size=(rows, cols), dtype=np.uint8)


def _paint(board: np.ndarray, centers: np.ndarray, position: tuple[int, int], mask: np.ndarray,
           texture: np.ndarray, block_size: int) -> None:
    x, y = position
    rows = np.flatnonzero((centers >= y) & (centers < y + mask.shape[0]))
    cols = np.flatnonzero((centers >= x) & (centers < x + mask.shape[1]))
    local_y, local_x = centers[rows] - y, centers[cols] - x
    region = np.ix_(rows, cols)
    foreground = mask[np.ix_(local_y, local_x)]
    moving_texture = texture[np.ix_(local_y // block_size, local_x // block_size)]
    board[region] = np.where(foreground, moving_texture, board[region])


def render(src: Path, rng: np.random.Generator, available_ids: list[str]) -> tuple[list[Image.Image], dict]:
    actual = object_id(src)
    rotation = int(rng.integers(-12, 13))
    diameter = int(rng.integers(218, 249))
    block_size = int(rng.integers(6, 11))
    palette = PALETTES[int(rng.integers(len(PALETTES)))]
    silhouette = read_silhouette(src).rotate(rotation, Image.Resampling.NEAREST, expand=True)
    silhouette = silhouette.crop(silhouette.getbbox())
    silhouette.thumbnail((diameter, diameter), Image.Resampling.NEAREST)
    mask = np.asarray(silhouette, dtype=bool)
    if min(mask.shape) < 3 * block_size:
        raise ValueError(f"Silhouette is too thin for the stipple grid: {src.name}")

    angle = np.arange(FRAME_COUNT) * (2 * np.pi / FRAME_COUNT) + rng.uniform(0, 2 * np.pi)
    center_x = SIZE // 2 + int(rng.integers(-16, 17))
    center_y = SIZE // 2 + int(rng.integers(-24, 25))
    path_x = np.rint(center_x - mask.shape[1] / 2 + int(rng.integers(33, 36)) * np.cos(angle)).astype(int)
    path_y = np.rint(center_y - mask.shape[0] / 2 + int(rng.integers(24, 31)) * np.sin(angle)).astype(int)
    path = [(int(x), int(y)) for x, y in zip(path_x, path_y)]

    background = _texture(rng, (SIZE, SIZE), block_size, len(palette))
    object_texture = _texture(rng, mask.shape, block_size, len(palette))
    object_left = int(path_x.min())
    object_right = int(path_x.max()) + mask.shape[1]
    lanes = rng.permutation(("left", "right"))
    distractors = []
    for lane in lanes[:int(rng.integers(0, 3))]:
        width = int(rng.integers(34, 47))
        height = int(rng.integers(40, 61))
        y, x = np.ogrid[-1:1:complex(0, height), -1:1:complex(0, width)]
        patch_mask = x * x + y * y <= 1
        phase = rng.uniform(0, 2 * np.pi)
        # Keep each lane outside the full area swept by the moving object.
        if lane == "left":
            low, high = 12, object_left - DISTRACTOR_GAP - width
        else:
            low, high = object_right + DISTRACTOR_GAP, SIZE - 12 - width
        x_positions = np.rint(low + (high - low) * (1 + np.cos(angle + phase)) / 2).astype(int)
        y_positions = np.rint(center_y - height / 2 + 140 * np.sin(angle + phase)).astype(int)
        positions = [(int(x), int(y)) for x, y in zip(x_positions, y_positions)]
        texture = _texture(rng, patch_mask.shape, block_size, len(palette))
        distractors.append((patch_mask, texture, positions))

    cells = np.arange(0, SIZE, block_size)
    centers = np.minimum(cells + block_size // 2, SIZE - 1)
    indexed_palette = bytes(channel for color in palette for channel in color)
    frames = []
    for frame_index, position in enumerate(path):
        board = background.copy()
        for patch_mask, texture, positions in distractors:
            _paint(board, centers, positions[frame_index], patch_mask, texture, block_size)
        _paint(board, centers, position, mask, object_texture, block_size)
        pixels = board.repeat(block_size, axis=0).repeat(block_size, axis=1)[:SIZE, :SIZE]
        frame = Image.fromarray(pixels)
        frame.putpalette(indexed_palette)
        frames.append(frame)

    choices = {actual, *available_ids}
    if len(choices) < len(DEFAULT_OBJECTS):
        choices.update(DEFAULT_OBJECTS)
    alternatives = rng.choice(sorted(choices - {actual}), size=len(DEFAULT_OBJECTS) - 1, replace=False).tolist()
    mask_data = base64.b64encode(zlib.compress(np.packbits(mask).tobytes())).decode("ascii")
    return frames, {
        "actual_object": actual, "object_ids": sorted([actual, *alternatives]),
        "object_mask": {"size": list(silhouette.size), "data": mask_data, "encoding": "base64-zlib-packbits"},
        "rotation_deg": rotation, "scale_px": diameter, "motion_path": path,
        "distractor_paths": [positions for _, _, positions in distractors],
        "distractor_sizes": [[mask.shape[1], mask.shape[0]] for mask, _, _ in distractors],
        "blockSize": block_size, "palette": palette, "canvas": [SIZE, SIZE],
        "fps": FPS, "frame_count": FRAME_COUNT,
    }
