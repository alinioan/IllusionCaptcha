"""Sorceress comparison stimuli with matched controls and seeded presentation order."""

from pathlib import Path
from unittest.mock import Mock, patch

import cv2
import numpy as np
import pygame
from PIL import Image, ImageDraw, ImageFont
from sorceress import sorceress as sc


def _ordered_roles(rng: np.random.Generator, roles: list[str], prefix: str, q: float) -> dict:
    rng.shuffle(roles)
    return {"panel_order": roles, "correct_option": f"{prefix}_{roles.index('illusion') + 1}",
            "answer_space": {"chance_baseline": q}}


def panel_grid(size: tuple[int, int], labels: list[str]) -> tuple[Image.Image, list[tuple[int, int]]]:
    width, height = size
    gap, header = 20, 42
    stride = height + header + gap
    canvas = Image.new("RGB", (2 * width + 3 * gap, 2 * stride + gap), (231, 234, 237))
    origins = [(gap + (index % 2) * (width + gap), gap + header + (index // 2) * stride)
               for index in range(len(labels))]
    if len(labels) == 3:
        origins[-1] = ((canvas.width - width) // 2, origins[-1][1])
    try:
        font = ImageFont.truetype("DejaVuSans-Bold.ttf", 22)
    except OSError:
        font = ImageFont.load_default()
    draw = ImageDraw.Draw(canvas)
    for label, (x, y) in zip(labels, origins):
        draw.text((x + width // 2, y - header // 2), label,
                  font=font, anchor="mm", fill=(29, 34, 43))
    return canvas, origins


def _panels(size: tuple[int, int], args: dict) -> Image.Image:
    canvas, origins = panel_grid(size, ["1", "2", "3"])
    args["panel_origins"] = origins
    args["panel_size"] = list(size)
    return canvas


def blackhole(rng: np.random.Generator, work: Path) -> tuple[Image.Image, dict]:
    size = 640
    dark = int(rng.integers(0, 11))
    radius = int(rng.integers(7, 10))
    frequency = int(rng.integers(3, 5))
    settings = {"dimensions": (size, size), "circle_size": radius, "circle_color": (dark,) * 3,
                "shape": "circle", "frequency": frequency, "kill": False}
    output = work / "blackhole"
    sc.blackhole(outputname=str(output), **settings)
    with Image.open(output.with_suffix(".png")) as image:
        target = np.asarray(image.convert("L"))
    clean = work / "blackhole_gradient"
    sc.blackhole(outputname=str(clean), **{**settings, "shape": None, "kill": True})
    with Image.open(clean.with_suffix(".png")) as image:
        gradient = np.asarray(image.convert("L"))

    # Sorceress's dots are darker than every pixel of its undotted gradient.
    lattice = target == dark
    brightness = np.clip((gradient.astype(float) - dark) / (255 - dark), 0, 1)
    reverse = 1 - np.clip(brightness / 0.84, 0, 1) + np.clip((brightness - 0.84) / 0.16, 0, 1)
    flat = np.where(brightness < 0.2, dark, 255).astype(np.uint8)
    reversed_gradient = np.rint(dark + (255 - dark) * reverse).astype(np.uint8)
    layers = {"illusion": target, "flat_dark": np.where(lattice, dark, flat),
              "reversed_gradient": np.where(lattice, dark, reversed_gradient)}
    args = _ordered_roles(rng, list(layers), "panel", 0.25)
    canvas = _panels((size, size), args)
    for role, origin in zip(args["panel_order"], args["panel_origins"]):
        canvas.paste(Image.fromarray(layers[role]).convert("RGB"), origin)
    return canvas, {**args, "lattice_spacing": radius * frequency, "lattice_phase": [0, 0],
                    "dot_radius": radius, "dark": dark, "library_args": settings}


def cafewall(rng: np.random.Generator, work: Path) -> tuple[Image.Image, dict]:
    size, row_height, margin = 1200, 80, 36
    mortar_width, normal_mortar = 5, 128
    row_count = int(rng.integers(12, 16))
    height = row_count * row_height
    source_period = 200
    brick_period = int(rng.choice((176, 188, 200, 212, 224)))
    twin = bool(rng.integers(4) == 0)
    dark = int(rng.choice((0, 8, 16)))
    light = int(rng.choice((190, 200, 210) if twin else (240, 248, 255)))
    mortar = 255 if twin else int(rng.choice((116, normal_mortar, 140)))
    row = int(rng.integers(1, row_count - 1))
    mirror = bool(rng.integers(2))
    phase = int(rng.integers(source_period))
    settings = {"dimension": size, "resize": False, "brickcolor": (light,) * 3, "bgcolor": (dark,) * 3}
    output = work / "cafewall"
    sc.cafeWall(str(output), **settings)
    # Sample the repeating source horizontally to vary brick width equally across rows.
    source_columns = (np.arange(size) * source_period // brick_period - phase) % source_period
    with Image.open(output.with_suffix(".png")) as image:
        pixels = np.asarray(image.convert("L"))[:height, source_columns]
    if mortar != normal_mortar:
        pixels[pixels == normal_mortar] = mortar
    if mirror:
        pixels = pixels[:, ::-1]

    marker_rgb = (200, 0, 0)
    canvas = Image.new("RGB", (size + 2 * margin, height), "white")
    canvas.paste(Image.fromarray(pixels), (margin, 0))
    mortar_centres = list(range(0, height, row_height))
    highlighted_lines = [row, row + 1]
    draw = ImageDraw.Draw(canvas)
    for line in highlighted_lines:
        y = mortar_centres[line]
        for x in (margin // 2, canvas.width - 1 - margin // 2):
            draw.ellipse((x - 7, y - 7, x + 7, y + 7), fill=marker_rgb)

    # Sorceress shifts every odd row right relative to its neighbors.
    narrower_left = bool(row % 2) != mirror
    correct = "same" if twin else ("left" if narrower_left else "right")
    return canvas, {"correct_option": correct, "twin": twin, "highlighted_row": row,
                    "highlighted_lines": highlighted_lines, "mirror_x": mirror, "phase_x": phase,
                    "row_count": row_count, "brick_period": brick_period, "marker_rgb": marker_rgb,
                    "field_margin": margin, "mortar_centres": mortar_centres, "mortar_width": mortar_width,
                    "dark": dark, "light": light, "mortar": mortar, "library_args": settings,
                    "answer_space": {"chance_baseline": 1 / 3}}


def enigma(rng: np.random.Generator, work: Path) -> tuple[Image.Image, dict]:
    size = 512
    center = size // 2
    background = (22, 24, 28)
    ring_color = ((112, 77, 188), (29, 139, 127), (170, 72, 131))[int(rng.integers(3))]
    settings = {"dimension": size, "linecolors": (243, 244, 243), "bgcolor": background,
                "circle1": ring_color, "circle2": ring_color, "centercircle": background, "gif": False}
    roles = ["illusion", "spokes_only", "rings_only"]
    args = _ordered_roles(rng, roles, "panel", 0.125)
    canvas = _panels((size, size), args)
    for role, origin in zip(roles, args["panel_origins"]):
        output = work / role
        if role == "spokes_only":
            with patch.object(cv2, "circle"):
                sc.enigma(outputname=str(output), **settings)
        elif role == "rings_only":
            with patch.object(cv2, "line"):
                sc.enigma(outputname=str(output), **settings)
        else:
            sc.enigma(outputname=str(output), **settings)
        with Image.open(output.with_suffix(".png")) as image:
            panel = image.convert("RGB")
        # Use the same centre mask and fixation marker even when the rings are suppressed.
        draw = ImageDraw.Draw(panel)
        draw.ellipse((center - 46, center - 46, center + 46, center + 46), fill=background)
        draw.ellipse((center - 4, center - 4, center + 4, center + 4), fill=(244, 88, 85))
        canvas.paste(panel, origin)
    return canvas, {**args, "ring_color": ring_color, "library_args": settings}


def footsteps(rng: np.random.Generator, _work: Path) -> tuple[list[Image.Image], dict]:
    width, height = 504, 288
    speed = int(rng.choice((4, 6)))
    strip = int(rng.integers(12, 18))
    length = int(rng.integers(56, 73))
    bar_height = int(rng.integers(20, 27))
    y_yellow = int(rng.integers(72, 91))
    y_blue = int(rng.integers(184, 203))
    bars = ((y_yellow, (255, 255, 0)), (y_blue, (0, 0, 255)))
    plain = {"plain_dark": (79, 101, 114), "plain_light": (164, 169, 178)}
    fixation = (229, 44, 49)
    colors = [(255, 255, 255), (0, 0, 0), (231, 234, 237), (29, 34, 43),
              fixation, *plain.values(), *(color for _, color in bars)]
    palette = Image.new("P", (1, 1))
    palette.putpalette(bytes(channel for color in colors for channel in color))
    indices = {color: index for index, color in enumerate(colors)}

    args = _ordered_roles(rng, ["illusion", *plain], "loop", 0.25)
    template = _panels((width, height), args).quantize(palette=palette, dither=Image.Dither.NONE)
    surface = pygame.Surface((width, height))
    frames = []
    frame_count = width // speed

    def capture() -> None:
        if len(frames) == frame_count:
            return
        x = (len(frames) + 1) * speed
        frame = template.copy()
        source = Image.frombytes("RGB", (width, height), pygame.image.tobytes(surface, "RGB"))
        for role, origin in zip(args["panel_order"], args["panel_origins"]):
            if role == "illusion":
                panel = source.quantize(palette=palette, dither=Image.Dither.NONE)
            else:
                panel = Image.new("P", (width, height), indices[plain[role]])
                panel.putpalette(palette.getpalette())

            draw = ImageDraw.Draw(panel)
            for y, color in bars:
                if role != "illusion" and x < width:
                    draw.rectangle((x, y, x + length - 1, y + bar_height - 1), fill=indices[color])
                wrapped = x + length - width
                if wrapped > 0:
                    draw.rectangle((0, y, wrapped - 1, y + bar_height - 1), fill=indices[color])
            draw.rectangle((width // 2 - 5, height // 2 - 5, width // 2 + 5, height // 2 + 5),
                           fill=indices[fixation])
            frame.paste(panel, origin)
        frames.append(frame)

    def events() -> list:
        return [pygame.event.Event(pygame.QUIT)] if len(frames) == frame_count else []

    settings = {"speed": speed, "canvas_width": width, "canvas_height": height, "strip_width": strip,
                "block_width": length, "block_height": bar_height, "y_yellow": y_yellow, "y_blue": y_blue}
    with (
        patch.multiple(pygame, init=Mock(), quit=Mock()),
        patch.multiple(pygame.display, set_mode=Mock(return_value=surface), set_caption=Mock(), flip=capture),
        patch.object(pygame.event, "get", events),
        patch.object(pygame.time, "wait"),
        patch.object(pygame.mouse, "get_pressed", return_value=(False, False, False)),
    ):
        sc.footsteps(**settings)

    phase = int(rng.integers(frame_count))
    return frames[phase:] + frames[:phase], {**args, **settings, "initial_x": (phase + 1) * speed % width,
                                            "frame_duration_ms": 30, "bar_colors": [color for _, color in bars],
                                            "plain_backgrounds": plain, "library_args": settings}
