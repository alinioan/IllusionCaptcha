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


def _panels(size: tuple[int, int], noun: str, args: dict) -> Image.Image:
    canvas, origins = panel_grid(size, [f"{noun} {index}" for index in range(1, 4)])
    args["panel_origins"] = origins
    args["panel_size"] = list(size)
    return canvas


def blackhole(rng: np.random.Generator, work: Path) -> tuple[Image.Image, dict]:
    size = 512
    native_size = 1024
    spacing = int(rng.integers(30, 40))
    dot_radius = int(rng.integers(5, 8))
    phase = [int(value) for value in rng.integers(0, spacing, size=2)]
    dark = int(rng.integers(12, 27))
    settings = {"dimensions": (native_size, native_size), "circle_size": int(rng.integers(8, 12)),
                "circle_color": (dark,) * 3, "shape": None, "kill": True}
    output = work / "blackhole"
    sc.blackhole(outputname=str(output), **settings)
    with Image.open(output.with_suffix(".png")) as image:
        gradient = np.asarray(image.convert("L").resize((size, size), Image.Resampling.LANCZOS))
    brightness = np.clip((gradient.astype(float) - dark) / (255 - dark), 0, 1)
    # Derive both controls from the same gradient and return the inverted rim to white.
    reverse = 1 - np.clip(brightness / 0.84, 0, 1) + np.clip((brightness - 0.84) / 0.16, 0, 1)
    layers = {"illusion": gradient, "flat_dark": np.where(brightness < 0.5, dark, 255).astype(np.uint8),
              "reversed_gradient": np.rint(dark + (255 - dark) * reverse).astype(np.uint8)}
    args = _ordered_roles(rng, list(layers), "panel", 0.25)
    canvas = _panels((size, size), "Panel", args)
    lattice = Image.new("L", (size, size))
    draw = ImageDraw.Draw(lattice)
    for y in range(phase[1] - spacing, size + dot_radius, spacing):
        for x in range(phase[0] - spacing, size + dot_radius, spacing):
            draw.ellipse((x - dot_radius, y - dot_radius, x + dot_radius, y + dot_radius), fill=255)
    for role, origin in zip(args["panel_order"], args["panel_origins"]):
        panel = Image.fromarray(layers[role]).convert("RGB")
        panel.paste((dark,) * 3, mask=lattice)
        canvas.paste(panel, origin)
    return canvas, {**args, "lattice_spacing": spacing, "lattice_phase": phase,
                    "dot_radius": dot_radius, "dark": dark, "library_args": settings}


def cafewall(rng: np.random.Generator, work: Path) -> tuple[Image.Image, dict]:
    width, height = 960, 640
    row_height, mortar_width, normal_mortar = 80, 5, 128
    dark, light = int(rng.integers(23, 38)), int(rng.integers(191, 212))
    twin = bool(rng.integers(4) == 0)
    mortar = int(rng.integers(248, 256)) if twin else normal_mortar
    row = int(rng.integers(1, 7))
    mirror = bool(rng.integers(2))
    crop_x = int(rng.integers(0, 161))
    settings = {"dimension": 1120, "resize": False, "brickcolor": (light,) * 3, "bgcolor": (dark,) * 3}
    output = work / "cafewall"
    sc.cafeWall(str(output), **settings)
    crop = (crop_x, 0, crop_x + width, height)
    with Image.open(output.with_suffix(".png")) as image:
        pixels = np.array(image.crop(crop).convert("L"))
    pixels[pixels == normal_mortar] = mortar
    if mirror:
        pixels = pixels[:, ::-1]

    # Sorceress shifts every odd row right relative to its neighbors.
    narrower_left = bool(row % 2) != mirror
    correct = "same" if twin else ("left" if narrower_left else "right")
    marker_margin = 42
    canvas = Image.new("RGB", (width + marker_margin, height), (31, 37, 49))
    canvas.paste(Image.fromarray(pixels).convert("RGB"), (marker_margin, 0))
    draw = ImageDraw.Draw(canvas)
    for line in (row, row + 1):
        y = line * row_height
        draw.polygon(((10, y - 9), (10, y + 9), (32, y)), fill=(247, 185, 75))
    return canvas, {"correct_option": correct, "twin": twin, "highlighted_row": row,
                    "highlighted_lines": [row, row + 1], "mirror_x": mirror, "crop": list(crop),
                    "row_height": row_height, "mortar_width": mortar_width, "dark": dark, "light": light,
                    "mortar": mortar, "marker_margin": marker_margin, "library_args": settings,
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
    canvas = _panels((size, size), "Panel", args)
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
    template = _panels((width, height), "Loop", args).quantize(palette=palette, dither=Image.Dither.NONE)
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
