"""Section 6 asset generators built around Sorceress v1.8.8."""

from __future__ import annotations

import hashlib
import hmac
import json
import logging
import os
import shutil
import sys
from dataclasses import dataclass
from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import Iterable, Iterator
from unittest.mock import Mock, patch

import cv2
import matplotlib
import numpy as np
import pygame
from PIL import Image, ImageDraw, ImageFont

if __package__:
    from ._challenge_spec import evaluation, presentation
    from ._chromatic_swatches import build_swatches, draw_swatches, palette_distances
else:
    from _challenge_spec import evaluation, presentation
    from _chromatic_swatches import build_swatches, draw_swatches, palette_distances

matplotlib.use("Agg")
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("MPLBACKEND", "Agg")

from sorceress import sorceress as sc


CATEGORIES = (
    "Blackhole", "CafeWall", "Chromatic", "DakinPexc", "Dotill",
    "Enigma", "Eyecolour", "Footsteps", "Grids2", "Whiteill", "CCOB",
)
SOURCE_CATEGORIES = ("Chromatic", "Eyecolour", "CCOB")

CATEGORY_NAMES = {
    "DakinPex": "DakinPexc",
}


class MissingSourceImage(RuntimeError):
    """Raised when a source-backed category has no usable licensed source image."""


class InvalidAsset(RuntimeError):
    """Raised when the rendered stimulus fails its generation checks."""


@dataclass(frozen=True)
class GeneratedAsset:
    category: str
    assets: tuple[dict, ...]
    generation: dict
    evaluation: dict
    presentation: dict


def derive_seed(secret: bytes, session_id: str, index: int, category: str) -> int:
    message = f"{session_id}|{index}|{category}".encode("utf-8")
    return int.from_bytes(hmac.new(secret, message, hashlib.sha256).digest()[:8], "big")


def _opaque_id(seed: int, session_id: str, index: int, category: str) -> str:
    return hashlib.sha256(f"{seed}|{session_id}|{index}|{category}".encode()).hexdigest()[:24]


def _rgb(rng: np.random.Generator, lo: int, hi: int) -> tuple[int, int, int]:
    return tuple(int(v) for v in rng.integers(lo, hi + 1, size=3))


def _save_png(image: Image.Image, path: Path) -> None:
    clean = image.copy()
    clean.info.clear()
    clean.save(path, "PNG", optimize=False, compress_level=9)


def _save_gif(frames: list[Image.Image], path: Path, duration_ms: int = 33) -> None:
    frames[0].save(path, save_all=True, append_images=frames[1:], duration=duration_ms,
                   loop=0, disposal=2)


def _mirror_rotate(image: Image.Image, rng: np.random.Generator) -> tuple[Image.Image, dict]:
    mirror = bool(rng.integers(0, 2))
    rotation = int(rng.choice((0, 90, 180, 270)))
    if mirror:
        image = image.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
    if rotation:
        image = image.rotate(rotation, expand=True)
    return image, {"mirror_x": mirror, "rotate_deg": rotation}


def _source_root(source_dir: str | Path | None) -> Path:
    if source_dir is not None:
        source_path = Path(source_dir).expanduser()
        if not source_path.is_absolute():
            source_path = Path(__file__).resolve().parent / source_path
        return source_path.resolve()
    configured = os.environ.get("ILLUSION_IMAGE_DIR")
    if configured:
        return Path(configured).expanduser().resolve()
    return (Path(__file__).resolve().parent / "source_images").resolve()


def _usable_sources(category: str, source_dir: str | Path | None) -> list[tuple[Path, dict]]:
    folder = CATEGORY_NAMES.get(category, category).lower()
    root = _source_root(source_dir)
    category_dir = root / folder
    if category == "Eyecolour" and not category_dir.is_dir():
        legacy_dir = root / "eyecolor"
        if legacy_dir.is_dir():
            category_dir = legacy_dir
    if not category_dir.is_dir():
        return []

    usable = []
    extensions = {".png", ".jpg", ".jpeg"}
    minimum_size = 480 if category == "Chromatic" else 400
    for path in sorted(category_dir.iterdir()):
        if path.suffix.lower() not in extensions:
            continue
        sidecar = path.with_suffix(".json") if category == "Eyecolour" else None
        if sidecar is not None and not sidecar.is_file():
            continue
        try:
            with Image.open(path) as image:
                if image.width < minimum_size or image.height < minimum_size:
                    continue
                image.verify()
        except Exception:
            continue
        usable.append((path, {"folder": folder, "file": path.name,
                              "sidecar": sidecar.name if sidecar else None}))
    return usable


def choose_source_image(category: str, rng: np.random.Generator,
                        source_dir: str | Path | None = None,
                        no_repeat_last: int = 50) -> tuple[Path, dict] | None:
    """Choose a single source. The legacy no_repeat_last argument is retained for callers."""
    usable = _usable_sources(category, source_dir)
    if not usable:
        return None
    return usable[int(rng.integers(len(usable)))]


def _cycle_sources(category: str, rng: np.random.Generator,
                   source_dir: str | Path | None) -> Iterator[tuple[Path, dict]]:
    usable = _usable_sources(category, source_dir)
    previous = None
    while usable:
        order = rng.permutation(len(usable))
        if len(order) > 1 and order[0] == previous:
            swap = int(rng.integers(1, len(order)))
            order[0], order[swap] = order[swap], order[0]
        for index in order:
            yield usable[index]
        previous = order[-1]


def _copy_source(src: Path, work: Path, resize_to: tuple[int, int] | None = None) -> Path:
    with Image.open(src) as image:
        image = image.convert("RGB")
        if resize_to:
            image = image.resize(resize_to, Image.Resampling.LANCZOS)
        target = work / f"source{src.suffix.lower()}"
        image.save(target, format="JPEG" if target.suffix == ".jpg" else "PNG")
    return target


def _dakin_panel(rng: np.random.Generator, work: Path, panel_index: int,
                 bg_color: int, control: bool) -> tuple[Image.Image, dict]:
    name = f"dakin_{panel_index}"
    black = _rgb(rng, 0, 40)
    white = _rgb(rng, 215, 256)
    dimension = int(rng.choice((320, 480)))
    sc.dakinPex(name, dimension=dimension, black=black, white=white, bg_color=bg_color)
    panel = work / f"{name}.png"
    image = Image.open(panel).convert("RGB")
    left = (8, 8, 68, 68)
    right = (88, 8, 148, 68)
    delta = int(rng.integers(10, 21)) if control else 0
    if control:
        image.paste((bg_color + delta,) * 3, left)
    if image.crop(left).getextrema() != ((bg_color + delta,) * 2,) * 3 or (
        image.crop(right).getextrema() != ((bg_color,) * 2,) * 3
    ):
        raise InvalidAsset("Dakin target pixels do not match the panel's gray values")
    draw = ImageDraw.Draw(image)
    draw.text((10, 81), "Left", fill="black", stroke_width=1, stroke_fill="white")
    draw.text((90, 81), "Right", fill="black", stroke_width=1, stroke_fill="white")
    image = image.resize((320, 320), Image.Resampling.NEAREST)
    return image, {"dimension": dimension, "bg_color": bg_color,
                   "black": black, "white": white, "control": control,
                   "target_delta": delta}


def _ccob_profile(rng: np.random.Generator) -> tuple[Image.Image, dict]:
    w, h = int(rng.integers(480, 721)), int(rng.integers(240, 421))
    l0 = int(rng.integers(90, 171))
    amplitude = int(rng.integers(12, 41))
    decay = int(rng.integers(12, 41))
    edge = w // 2 + int(rng.integers(-w // 10, w // 10 + 1))
    polarity = int(rng.integers(0, 2))
    sign = -1 if polarity else 1
    x = np.arange(w, dtype=np.float32)
    left = x < edge
    profile = np.empty(w, dtype=np.float32)
    profile[left] = l0 - sign * amplitude * np.exp(-(edge - x[left]) / decay)
    profile[~left] = l0 + sign * amplitude * np.exp(-(x[~left] - edge) / decay)
    profile = np.clip(np.rint(profile), 0, 255).astype(np.uint8)
    rgb = np.repeat(profile[:, None, None], h, axis=1)
    rgb = np.repeat(rgb, 3, axis=2).transpose(1, 0, 2)
    image = Image.fromarray(rgb, "RGB")
    predicted = "right" if sign > 0 else "left"
    params = {"canvas": [w, h], "L0": l0, "A": amplitude, "w": decay,
              "x_e": edge, "polarity": "dark_left_bright_right" if polarity else "bright_left_dark_right",
              "predicted_brighter_side": predicted}
    return image, params


def _render_footsteps(rng: np.random.Generator) -> tuple[Image.Image, list[Image.Image], dict]:
    speed = int(rng.integers(1, 4))
    canvas_width = speed * int(rng.integers((440 + speed - 1) // speed, 560 // speed + 1))
    canvas_height = int(rng.integers(360, 441))
    strip_width = int(rng.integers(8, 17))
    block_width = int(rng.integers(36, 57))
    block_height = int(rng.integers(16, 25))
    y_yellow = int(rng.integers(50, canvas_height // 3))
    y_blue = int(rng.integers(canvas_height * 2 // 3, canvas_height - block_height - 20))

    surface = pygame.Surface((canvas_width, canvas_height))
    frames: list[Image.Image] = []

    def capture_flip():
        rgb = pygame.image.tobytes(surface, "RGB")
        frame = Image.frombytes("RGB", surface.get_size(), rgb)
        draw = ImageDraw.Draw(frame)
        draw.rectangle((canvas_width // 2 - 5, canvas_height // 2 - 5,
                        canvas_width // 2 + 5, canvas_height // 2 + 5), fill=(220, 30, 30))
        frames.append(frame)

    frame_limit = int(rng.integers(150, 241))

    def events():
        if len(frames) >= frame_limit:
            return [pygame.event.Event(pygame.QUIT)]
        return []

    pygame.init()
    with patch.multiple(pygame, quit=Mock()), patch.multiple(
        pygame.display, set_mode=Mock(return_value=surface), set_caption=Mock(), flip=capture_flip
    ), patch.object(pygame.event, "get", events), patch.object(pygame.time, "wait", return_value=None), patch.object(pygame.mouse, "get_pressed", return_value=(False, False, False)):
        sc.footsteps(speed=speed, strip_width=strip_width, block_width=block_width,
                     block_height=block_height, y_yellow=y_yellow, y_blue=y_blue,
                     canvas_height=canvas_height, canvas_width=canvas_width)

    if not frames:
        raise RuntimeError("Sorceress Footsteps produced no captured frames")
    params = {"speed": speed, "strip_width": strip_width, "block_width": block_width,
              "block_height": block_height, "y_yellow": y_yellow, "y_blue": y_blue,
              "canvas_height": canvas_height, "canvas_width": canvas_width,
              "expected_option": ["stepping_stuttering", "oscillating_back_forth"]}
    return frames[0], frames, params


def _render_category(
    category: str, rng: np.random.Generator, work: Path, source_choice: tuple[Path, dict] | None,
) -> tuple[Image.Image | list[Image.Image], dict, str]:
    if category == "Blackhole":
        dimensions = (int(rng.integers(600, 901)), int(rng.integers(600, 901)))
        args = {"outputname": "blackhole", "dimensions": dimensions,
                "circle_size": int(rng.integers(7, 15)), "frequency": int(rng.integers(3, 6)),
                "shape": str(rng.choice(("circle", "rectangle"))),
                "circle_color": _rgb(rng, 0, 36)}
        sc.blackhole(**args)
        image = Image.open(work / "blackhole.png").convert("RGB")
        image, transforms = _mirror_rotate(image, rng)
        args.update(transforms)
        args["expected_option"] = ["expanding_outward", "contracting_inward"]
        return image, args, "PNG"

    if category == "CafeWall":
        dimension = int(rng.integers(800, 1201))
        brick = _rgb(rng, 200, 256)
        bgcolor = _rgb(rng, 0, 71)
        sc.cafeWall("cafeWall", dimension=dimension, resize=False,
                    brickcolor=brick, bgcolor=bgcolor)
        image = Image.open(work / "cafeWall.png").convert("RGB")
        side = int(rng.integers(600, 801)); left = int(rng.integers(0, dimension - side + 1)); top = int(rng.integers(0, dimension - side + 1))
        image = image.crop((left, top, left + side, top + side)).resize((800, 800), Image.Resampling.NEAREST)
        image, transforms = _mirror_rotate(image, rng)
        args = {"dimension": dimension, "brickcolor": brick, "bgcolor": bgcolor,
                "crop": [left, top, side, side], "apparent_tilt_pattern": "alternating_wedge",
                **transforms}
        return image, args, "PNG"

    if source_choice is not None:
        src, source_meta = source_choice

    if category == "Chromatic":
        copied = _copy_source(src, work, (640, 640))
        settings = {"method": "CMCCAT2000", "Gifduration": 7, "XYZ_w": (110, 75, 35),
                    "XYZ_wr": (200, 120, 75), "L_A": 2000}
        sc.chromatic(str(copied), circle=True, gif=True, **settings)
        with Image.open(src) as source:
            swatches = build_swatches(source, rng)

        frames = []
        for filename in ("adapted_img.png", "grayscale_img.png"):
            with Image.open(work / "chromatic" / filename) as frame:
                frames.append(draw_swatches(frame.convert("RGB"), swatches, indexed=True))
        args = {**settings, "source_image": source_meta,
                "answer_space": {"swatch_roles": swatches}}
        return frames, args, "GIF"

    if category == "DakinPexc":
        control_positions = {int(rng.integers(4))} if rng.integers(0, 2) else set()
        panels = []
        panel_args = []
        for i in range(4):
            bg = int(rng.integers(90, 171))
            panel, meta = _dakin_panel(rng, work, i, bg, i in control_positions)
            panels.append(panel)
            panel_args.append({"panel": i + 1, **meta})
        grid = Image.new("RGB", (720, 720), (248, 248, 246))
        positions = [(30, 30), (370, 30), (30, 370), (370, 370)]
        order = list(range(4)); rng.shuffle(order)
        try:
            font = ImageFont.truetype("DejaVuSans-Bold.ttf", 18)
        except OSError:
            font = ImageFont.load_default()
        draw = ImageDraw.Draw(grid)
        for destination, source_index in zip(positions, order):
            grid.paste(panels[source_index], destination)
            label_x = destination[0] + 12
            label_y = destination[1] - 22
            label = f"Panel {source_index + 1}"
            draw.text((label_x + 2, label_y + 2), label, font=font, fill=(0, 0, 0))
            draw.text((label_x, label_y), label, font=font, fill=(255, 255, 255))
        illusion = [i + 1 for i in range(4) if i not in control_positions]
        control = [i + 1 for i in sorted(control_positions)]
        args = {"panel_positions": order, "illusion_panels": illusion,
                "control_panels": sorted(control), "panels": panel_args}
        return grid, args, "PNG"

    if category == "Dotill":
        h = int(rng.integers(600, 901)); w = int(rng.integers(600, 901))
        hfreq = int(rng.integers(8, 15)); wfreq = int(rng.integers(8, 15))
        dot = _rgb(rng, 215, 256)
        line = tuple(max(0, int(v * .25)) for v in dot)
        args = {"dimension": [h, w], "hlinefreq": hfreq, "wlinefreq": wfreq, "dotcolor": dot,
                "dotradius": int(rng.integers(3, 7)), "horizontalcolor": line, "verticalcolor": line,
                "horizontalthickness": int(rng.integers(3, 6)), "verticalthickness": int(rng.integers(3, 6))}
        sc.dotill(**args)
        image = Image.open(work / "BGRoutput.png").convert("RGB")
        draw = ImageDraw.Draw(image)
        intersections = [(col, row) for col in range(1, hfreq) for row in range(1, wfreq)]
        rng.shuffle(intersections)
        zones = []
        for number, (col, row) in enumerate(intersections[:9], 1):
            x = int(col * w / hfreq); y = int(row * h / wfreq)
            zones.append({"number": number, "x": x, "y": y})
            draw.text((x + 8, y - 13), str(number), fill="white", stroke_width=1, stroke_fill="black")
        args["zone_positions"] = zones
        return image, args, "PNG"

    if category == "Enigma":
        dimension = int(rng.integers(512, 641)); hue = int(rng.integers(0, 361))
        hsv = np.zeros((1, 1, 3), dtype=np.uint8); hsv[0, 0] = (hue // 2, int(rng.integers(153, 256)), 255)
        bgr = cv2.cvtColor(hsv, cv2.COLOR_HSV2BGR)[0, 0].tolist()
        bg = _rgb(rng, 0, 20); line = _rgb(rng, 220, 256)
        sc.enigma(dimension=dimension, linecolors=line, bgcolor=bg,
                  circle1=tuple(bgr), circle2=tuple(bgr), centercircle=_rgb(rng, 0, 256),
                  outputname="enigma", gif=False)
        image = Image.open(work / "enigma.png").convert("RGB")
        x, y = image.width // 2, image.height // 2
        ImageDraw.Draw(image).ellipse((x - 3, y - 3, x + 3, y + 3), fill="red")
        image, transforms = _mirror_rotate(image, rng)
        args = {"dimension": dimension, "linecolors": line, "bgcolor": bg,
                "circle1": tuple(bgr), "circle2": tuple(bgr), "expected_option": ["shimmering_rotation", "pulsing_in_out"],
                **transforms}
        return image, args, "PNG"

    if category == "Eyecolour":
        copied = _copy_source(src, work)
        sidecar = src.with_suffix(".json")
        roi = json.loads(sidecar.read_text())["iris"]
        alpha = float(rng.uniform(.65, .90)); beta = float(rng.uniform(.20, .40)); M = int(rng.integers(15, 36))
        luminance = float(rng.uniform(.6, 1.0)); saturation = float(rng.uniform(.6, 1.0))
        colors_by_hue = rng.choice(("blue_cyan", "green_hazel", "red_amber"))
        bgr = {"blue_cyan": (20, 80, 255), "green_hazel": (160, 25, 205), "red_amber": (255, 140, 20)}[colors_by_hue]
        with patch.object(cv2, "selectROI", return_value=(roi["x"], roi["y"], roi["w"], roi["h"])):
            sc.eyecolour(str(copied), alpha=alpha, beta=beta, M=M,
                         luminance=min(luminance, 1.0), saturation=min(saturation, 1.0), colors=bgr)
        image = Image.open(work / f"{copied.stem}.png").convert("RGB")
        box = (roi["x"], roi["y"], roi["x"] + roi["w"], roi["y"] + roi["h"])
        if not (0 <= box[0] < box[2] <= image.width and 0 <= box[1] < box[3] <= image.height):
            raise InvalidAsset("Eyecolour iris lies outside the image")
        iris = image.crop(box)
        if (np.ptp(np.asarray(iris), axis=2) <= 3).mean() < 0.95:
            image.paste(iris.convert("L").convert("RGB"), box)
        image, transforms = _mirror_rotate(image, rng)
        args = {"alpha": alpha, "beta": beta, "M": M, "luminance": luminance,
                "saturation": saturation, "colors": bgr, "source_image": source_meta,
                "iris_roi": roi, "induced_option": colors_by_hue, **transforms}
        return image, args, "PNG"

    if category == "Footsteps":
        _, frames, args = _render_footsteps(rng)
        return frames, args, "GIF"

    if category == "Grids2":
        line_width = int(rng.integers(3, 8)); line_color = _rgb(rng, 90, 171); fill = int(rng.integers(220, 256))
        sc.grids2(dimensions=(340, 640), line_width=line_width,
                  line_color=line_color, fill_color=(fill, fill, fill))
        image = Image.open(work / "grids2340x640.png").convert("RGB")
        draw = ImageDraw.Draw(image)
        fx = int(rng.integers(image.width * 2 // 10, image.width * 8 // 10 + 1))
        fy = int(rng.integers(image.height * 2 // 10, image.height * 8 // 10 + 1))
        draw.line((fx - 12, fy, fx + 12, fy), fill=(255, 30, 30), width=2)
        draw.line((fx, fy - 12, fx, fy + 12), fill=(255, 30, 30), width=2)
        image, transforms = _mirror_rotate(image, rng)
        args = {"line_width": line_width, "line_color": line_color, "fill_color": fill,
                "fixation_xy": [fx, fy], **transforms}
        return image, args, "PNG"

    if category == "Whiteill":
        dimension = int(rng.integers(600, 801)); gray = int(rng.integers(90, 171))
        sc.whiteill(dimension=dimension, version2=True, bgrec1=(gray, gray, gray), outputname="whiteill")
        image = Image.open(work / "whiteillvers1.png").convert("RGB")
        draw = ImageDraw.Draw(image)
        if rng.integers(0, 2):
            labels = ("B", "A")
            a_dark = False
        else:
            labels = ("A", "B")
            a_dark = True
        draw.text((85, 70), labels[0], fill=(255, 255, 255), stroke_width=1, stroke_fill=(0, 0, 0))
        draw.text((405, 70), labels[1], fill=(255, 255, 255), stroke_width=1, stroke_fill=(0, 0, 0))
        predicted = "-" if a_dark else "+"
        if any(image.getpixel(point) != (gray,) * 3 for point in ((160, 200), (480, 180))):
            raise InvalidAsset("Whiteill target bars do not share the specified gray")
        args = {"dimension": dimension, "bgrec1": gray, "bar_a_on_dark": a_dark,
                "illusion_predicted_side": predicted}
        return image, args, "PNG"

    if category == "CCOB":
        image, args = _ccob_profile(rng)
        args["source_image"] = source_meta
        return image, args, "PNG"

    raise ValueError(f"unknown category: {category}")


def _validate_media(category: str, args: dict, path: Path) -> None:
    if category == "Footsteps" and args["canvas_width"] % args["speed"]:
        raise InvalidAsset("Footsteps canvas width must be a multiple of the speed")
    if category == "CafeWall" and not min(args["brickcolor"]) > 128 > max(args["bgcolor"]):
        raise InvalidAsset("CafeWall mortar must be between the light and dark tiles")
    with Image.open(path) as image:
        expected_format = "GIF" if path.suffix == ".gif" else "PNG"
        if image.format != expected_format or image.getexif() or "comment" in image.info:
            raise InvalidAsset("Unexpected media format or metadata")
        if expected_format == "GIF" and (image.n_frames < 2 or image.info.get("loop") != 0):
            raise InvalidAsset("Animated media must have multiple frames and loop")
        if category == "Chromatic":
            roles = args["answer_space"]["swatch_roles"]
            distances = palette_distances([roles[letter]["rgb"] for letter in "ABCD"])
            if (distances[np.triu_indices(4, 1)] < 10).any():
                raise InvalidAsset("Chromatic palettes must have a mean CIEDE2000 distance of at least 10")
            for index in range(image.n_frames):
                image.seek(index)
                frame = image.convert("RGB")
                for column, letter in enumerate("ABCD"):
                    for chip, color in enumerate(roles[letter]["rgb"]):
                        x = column * 160 + chip * 40 + 40
                        if frame.getpixel((x, frame.height - 35)) != tuple(color):
                            raise InvalidAsset("Rendered Chromatic palettes differ from the manifest")
        else:
            for index in range(image.n_frames):
                image.seek(index)
                image.load()


def generate_asset(category: str, secret: bytes, session_id: str, index: int,
                   out_dir: str | Path, source_dir: str | Path | None = None, *,
                   source_choices: Iterator[tuple[Path, dict]] | None = None) -> GeneratedAsset:
    category = category if category in CATEGORIES else CATEGORY_NAMES.get(category, category)
    seed = derive_seed(secret, session_id, index, category)
    rng = np.random.default_rng(seed)
    out_dir = Path(out_dir).resolve()
    out_dir.mkdir(parents=True, exist_ok=True)
    source_choice = None
    if category in SOURCE_CATEGORIES:
        if source_choices is None:
            source_choice = choose_source_image(category, rng, source_dir)
        else:
            source_choice = next(source_choices, None)
        if source_choice is None:
            raise MissingSourceImage(f"{category} source folder has no usable images")

    for attempt in range(1, 4):
        try:
            with TemporaryDirectory() as workdir:
                work = Path(workdir)
                old_cwd = Path.cwd()
                os.chdir(work)
                try:
                    rendered, args, media_type = _render_category(category, rng, work, source_choice)
                finally:
                    os.chdir(old_cwd)

                asset_id = _opaque_id(seed, session_id, index, category)
                path = work / f"{asset_id}.{media_type.lower()}"
                if media_type == "GIF":
                    duration_ms = args["Gifduration"] * 1000 if category == "Chromatic" else 33
                    _save_gif(rendered, path, duration_ms)
                else:
                    _save_png(rendered, path)
                outputs = [(path, None)]
                if category == "Chromatic":
                    reference_id = _opaque_id(seed, session_id, index, f"{category}:reference")
                    reference = work / f"{reference_id}.png"
                    _save_png(rendered[-1].convert("RGB"), reference)
                    outputs.append((reference, "Swatch reference"))
                for output, _ in outputs:
                    _validate_media(category, args, output)

                rules = evaluation(category, args)
                ui = presentation(category, args, rng)
                assets = []
                for output, label in outputs:
                    shutil.copyfile(output, out_dir / output.name)
                    assets.append({"id": f"img_{len(assets) + 1}", "url": f"/assets/{output.name}", "label": label})
            break
        except InvalidAsset as exc:
            logging.getLogger(__name__).warning("%s validation attempt %s failed: %s", category, attempt, exc)
            if attempt == 3:
                raise

    answer_space = dict(args.get("answer_space", {}))
    if "options" in ui["input_config"]:
        answer_space["option_order"] = [option["id"] for option in ui["input_config"]["options"]]
    answer_space.update({key: args[key] for key in ("panel_positions", "illusion_panels", "control_panels",
                                                   "zone_positions", "fixation_xy", "expected_option",
                                                   "apparent_tilt_pattern", "induced_option",
                                                   "predicted_brighter_side", "illusion_predicted_side")
                         if key in args})
    generation = {"seed_ref": f"hmac:{session_id}:{index}",
                  "transforms": {k: v for k, v in args.items() if k in ("mirror_x", "rotate_deg", "crop")},
                  "answer_space": answer_space,
                  "validation": {"passed": True, "attempts": attempt}}
    if category == "CCOB":
        generation["renderer"] = {"function": "cornsweet_profile", "args": args}
    else:
        functions = {"CafeWall": "cafeWall", "DakinPexc": "dakinPex"}
        generation["sorceress"] = {"version": "1.8.8", "function": functions.get(category, category.lower()),
                                   "args": args}
    if source_choice is not None:
        generation["source_image"] = source_choice[1]
    return GeneratedAsset(category, tuple(assets), generation, rules, ui)


def build_manifest(category_count: dict[str, int] | None, secret: bytes, session_id: str,
                   out_dir: str | Path, source_dir: str | Path | None = None,
                   allow_missing_sources: bool = False) -> dict:
    category_count = category_count or {category: 1 for category in CATEGORIES}
    entries = []
    index = 0
    failures = []
    for category, count in category_count.items():
        public_category = CATEGORY_NAMES.get(category, category)
        source_choices = None
        if count > 1 and public_category in SOURCE_CATEGORIES:
            source_seed = derive_seed(secret, session_id, 0, f"{public_category}:sources")
            source_choices = _cycle_sources(public_category, np.random.default_rng(source_seed), source_dir)
        for _ in range(count):
            try:
                generated = generate_asset(public_category, secret, session_id, index,
                                           out_dir, source_dir, source_choices=source_choices)
            except MissingSourceImage as exc:
                if allow_missing_sources:
                    failures.append({"category": public_category, "error": str(exc)})
                else:
                    raise
                index += 1
                continue
            challenge_id = _opaque_id(derive_seed(secret, session_id, index, f"{public_category}:challenge"),
                                      session_id, index, public_category)
            entries.append({"challenge_id": challenge_id,
                            "category": public_category,
                            "media_type": "animated" if generated.assets[0]["url"].endswith((".gif", ".mp4")) else "single_image",
                            "assets": list(generated.assets),
                            **generated.presentation,
                            "generation": generated.generation,
                            "evaluation": generated.evaluation})
            index += 1
    result = {"session_id": session_id, "challenges": entries}
    if failures:
        result["generation_failures"] = failures
    return result
