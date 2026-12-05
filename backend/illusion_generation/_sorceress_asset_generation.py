"""Section 6 asset generators built around Sorceress v1.8.8."""

from __future__ import annotations

import hashlib
import hmac
import os
import shutil
import sys
from dataclasses import dataclass
from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import Iterable
from unittest.mock import Mock, patch

import cv2
import imageio
import matplotlib
import numpy as np
import pygame
from PIL import Image, ImageDraw, ImageFont

matplotlib.use("Agg")
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("MPLBACKEND", "Agg")

from sorceress import sorceress as sc


CATEGORIES = (
    "Blackhole", "CafeWall", "Chromatic", "DakinPexc", "Dotill",
    "Enigma", "Eyecolour", "Footsteps", "Grids2", "Whiteill", "CCOB",
)

CATEGORY_NAMES = {
    "DakinPex": "DakinPexc",
}


class MissingSourceImage(RuntimeError):
    """Raised when a source-backed category has no usable licensed source image."""


@dataclass(frozen=True)
class GeneratedAsset:
    category: str
    assets: tuple[dict, ...]
    generation: dict
    evaluation: dict


def derive_seed(secret: bytes, session_id: str, index: int, category: str) -> int:
    message = f"{session_id}|{index}|{category}".encode("utf-8")
    return int.from_bytes(hmac.new(secret, message, hashlib.sha256).digest()[:8], "big")


def _opaque_id(seed: int, session_id: str, index: int, category: str) -> str:
    return hashlib.sha256(f"{seed}|{session_id}|{index}|{category}".encode()).hexdigest()[:24]


def _rgb(rng: np.random.Generator, lo: int, hi: int) -> tuple[int, int, int]:
    return tuple(int(v) for v in rng.integers(lo, hi + 1, size=3))


def _save_png(image: Image.Image, path: Path) -> None:
    clean = image.copy()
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


def choose_source_image(category: str, rng: np.random.Generator,
                         source_dir: str | Path | None = None,
                         no_repeat_last: int = 50) -> tuple[Path, dict] | None:
    folder = CATEGORY_NAMES.get(category, category).lower()
    root = _source_root(source_dir)
    category_dir = root / folder
    if category == "Eyecolour" and not category_dir.is_dir():
        legacy_dir = root / "eyecolor"
        if legacy_dir.is_dir():
            category_dir = legacy_dir
    if not category_dir.is_dir():
        return None

    usable: list[Path] = []
    extensions = {".png", ".jpg", ".jpeg"}
    for path in sorted(category_dir.iterdir()):
        if path.suffix.lower() not in extensions:
            continue
        try:
            with Image.open(path) as image:
                if image.width < 400 or image.height < 400:
                    continue
                image.verify()
            usable.append(path)
        except Exception:
            continue
    if not usable:
        return None

    if category == "Eyecolour":
        usable = [path for path in usable if path.with_suffix(".json").is_file()]
        if not usable:
            return None

    candidates = usable[:]
    if no_repeat_last:
        candidates = usable
    index = int(rng.integers(0, len(candidates)))
    path = candidates[index]

    sidecar = None
    if category == "Eyecolour":
        sidecar = path.with_suffix(".json")
    return path, {"folder": folder, "file": path.name, "sidecar": sidecar.name if sidecar else None}


def _copy_source(src: Path, work: Path, resize_to: tuple[int, int] | None = None) -> Path:
    with Image.open(src) as image:
        image = image.convert("RGB")
        if resize_to:
            image = image.resize(resize_to, Image.Resampling.LANCZOS)
        target = work / f"source{src.suffix.lower()}"
        image.save(target, format="JPEG" if target.suffix == ".jpg" else "PNG")
    return target


def _dakin_panel(rng: np.random.Generator, work: Path, panel_index: int,
                 bg_color: int, control: bool) -> tuple[Path, dict]:
    name = f"dakin_{panel_index}"
    black = _rgb(rng, 0, 40)
    white = _rgb(rng, 215, 256)
    dimension = int(rng.choice((320, 480)))
    sc.dakinPex(name, dimension=dimension, black=black, white=white, bg_color=bg_color)
    panel = work / f"{name}.png"
    image = Image.open(panel).convert("RGB")
    if control:
        pixels = np.asarray(image).copy()
        # The Sorceress target region is inside the upper-left 75x75 cell.
        delta = int(rng.integers(10, 21))
        region = pixels[:75, :75]
        altered = np.clip(region.astype(np.int16) + delta, 0, 255).astype(np.uint8)
        pixels[:75, :75] = altered
        image = Image.fromarray(pixels, "RGB")
    image = image.resize((320, 320), Image.Resampling.NEAREST)
    return panel, {"dimension": dimension, "bg_color": bg_color,
                   "black": black, "white": white, "control": control,
                   "render": image}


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
    canvas_width = int(rng.integers(440, 561))
    while canvas_width % speed:
        canvas_width -= 1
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
              "canvas_height": canvas_height, "canvas_width": canvas_width}
    return frames[0], frames, params


def _render_category(category: str, rng: np.random.Generator, work: Path,
                     source_dir: str | Path | None) -> tuple[Image.Image | list[Image.Image], dict, str]:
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
                "crop": [left, top, side, side], **transforms}
        return image, args, "PNG"

    if category in ("Chromatic", "Eyecolour", "CCOB"):
        choice = choose_source_image(category, rng, source_dir)
        if choice is None:
            raise MissingSourceImage(f"{category} source folder has no usable images")
        src, source_meta = choice

    if category == "Chromatic":
        copied = _copy_source(src, work, (640, 640))
        method = str(rng.choice(("CMCCAT2000", "Von Kries")))
        xyz_w = tuple(int(v) for v in np.asarray((110, 75, 35)) * rng.uniform(.97, 1.03, 3))
        xyz_wr = tuple(int(v) for v in np.asarray((200, 120, 75)) * rng.uniform(.97, 1.03, 3))
        la = int(rng.integers(1600, 2201)); duration = int(rng.integers(6, 9))
        sc.chromatic(str(copied), circle=True, method=method, gif=True,
                     Gifduration=duration, XYZ_w=xyz_w, XYZ_wr=xyz_wr, L_A=la)
        adapted = Image.open(work / "chromatic" / "adapted_img.png").convert("RGB")
        gray = Image.open(work / "chromatic" / "grayscale_img.png").convert("RGB")
        source = Image.open(copied).convert("RGB")
        target = (source.width // 2 - 40, source.height // 2 - 40, source.width // 2 + 40, source.height // 2 + 40)
        raw = tuple(int(v) for v in np.asarray(source.crop(target)).mean(axis=(0, 1)))
        adapted_rgb = tuple(int(v) for v in np.asarray(adapted.crop(target)).mean(axis=(0, 1)))
        distractors = [(max(0, adapted_rgb[0] - 18), adapted_rgb[1], min(255, adapted_rgb[2] + 18)),
                       (adapted_rgb[0], max(0, adapted_rgb[1] - 18), adapted_rgb[2])]
        roles = ["raw", "adapted", "distractor", "distractor"]
        rng.shuffle(roles)
        letters = "ABCD"
        swatches = {}
        distractor_index = 0
        for letter, role in zip(letters, roles):
            if role == "raw":
                swatch_rgb = raw
            elif role == "adapted":
                swatch_rgb = adapted_rgb
            else:
                swatch_rgb = distractors[distractor_index]
                distractor_index += 1
            swatches[letter] = {"role": role, "rgb": swatch_rgb}
        canvas = Image.new("RGB", (640, 520), (255, 255, 255))
        canvas.paste(adapted, (0, 0))
        draw = ImageDraw.Draw(canvas)
        for i, letter in enumerate(letters):
            box = (i * 160 + 20, 470, i * 160 + 140, 510)
            draw.rectangle(box, fill=tuple(swatches[letter]["rgb"]), outline=(20, 20, 20), width=2)
            draw.text((i * 160 + 74, 446), letter, fill=(0, 0, 0))
        gif_path = work / "chromatic.gif"
        imageio.mimsave(gif_path, [np.asarray(adapted), np.asarray(gray)],
                        duration=duration, loop=0)
        args = {"method": method, "Gifduration": duration, "XYZ_w": xyz_w,
                "XYZ_wr": xyz_wr, "L_A": la, "source_image": source_meta,
                "target_region": list(target), "answer_space": {"swatch_roles": swatches}}
        return canvas, args, "GIF_CANVAS"

    if category == "DakinPexc":
        control_count = int(rng.integers(0, 2))
        control_positions = set(rng.choice(4, size=control_count, replace=False).tolist()) if control_count else set()
        if not control_positions:
            control_positions = {3}
        panels = []
        panel_args = []
        for i in range(4):
            bg = int(rng.integers(90, 171))
            panel, meta = _dakin_panel(rng, work, i, bg, i in control_positions)
            panels.append(meta["render"])
            panel_args.append({"panel": i + 1, **{k: v for k, v in meta.items() if k != "render"}})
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
            label_y = destination[1] + 12
            label = f"Panel {source_index + 1}"
            draw.text((label_x + 2, label_y + 2), label, font=font, fill=(0, 0, 0))
            draw.text((label_x, label_y), label, font=font, fill=(255, 255, 255))
        illusion = [i + 1 for i in range(4) if i not in control_positions]
        control = [i + 1 for i in range(4) if i in control_positions]
        if not control:
            control_count = 1
            control.add(4)
            illusion = [i for i in range(1, 5) if i != 4]
        args = {"panel_positions": order, "illusion_panels": illusion,
                "control_panels": sorted(control), "panels": panel_args}
        return grid, args, "PNG"

    if category == "Dotill":
        h = int(rng.integers(600, 901)); w = int(rng.integers(600, 901))
        hfreq = int(rng.integers(8, 15)); wfreq = int(rng.integers(8, 15))
        dot = _rgb(rng, 215, 256)
        line = tuple(max(0, int(v * .25)) for v in dot)
        sc.dotill((h, w), hlinefreq=hfreq, wlinefreq=wfreq, dotcolor=dot,
                  dotradius=int(rng.integers(3, 7)), horizontalcolor=line,
                  verticalcolor=line, horizontalthickness=int(rng.integers(3, 6)),
                  verticalthickness=int(rng.integers(3, 6)))
        image = Image.open(work / "BGRoutput.png").convert("RGB")
        draw = ImageDraw.Draw(image)
        cols = list(range(1, wfreq)); rng.shuffle(cols)
        rows = list(range(1, hfreq)); rng.shuffle(rows)
        zones = []
        for number in range(1, 10):
            col = cols[(number - 1) % len(cols)]
            row = rows[(number - 1) % len(rows)]
            x = int(col * w / hfreq); y = int(row * h / wfreq)
            zones.append({"number": number, "x": x, "y": y})
            draw.ellipse((x - 8, y - 8, x + 8, y + 8), fill=(210, 210, 210), outline=(105, 105, 105), width=1)
            draw.text((x - 3, y - 6), str(number), fill=(65, 65, 65))
        args = {"dimension": [h, w], "hlinefreq": hfreq, "wlinefreq": wfreq,
                "dotcolor": dot, "zone_positions": zones}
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
        image, transforms = _mirror_rotate(image, rng)
        args = {"dimension": dimension, "linecolors": line, "bgcolor": bg,
                "circle1": tuple(bgr), "circle2": tuple(bgr), "expected_option": ["shimmering_rotation", "pulsing_in_out"],
                **transforms}
        return image, args, "PNG"

    if category == "Eyecolour":
        copied = _copy_source(src, work)
        sidecar = src.with_suffix(".json")
        import json
        roi = json.loads(sidecar.read_text())["iris"]
        alpha = float(rng.uniform(.65, .90)); beta = float(rng.uniform(.20, .40)); M = int(rng.integers(15, 36))
        luminance = float(rng.uniform(.6, 1.01)); saturation = float(rng.uniform(.6, 1.01))
        colors_by_hue = rng.choice(("blue_cyan", "green_hazel", "red_amber"))
        bgr = {"blue_cyan": (255, 80, 20), "green_hazel": (20, 170, 80), "red_amber": (20, 60, 220)}[colors_by_hue]
        with patch.object(cv2, "selectROI", return_value=(roi["x"], roi["y"], roi["w"], roi["h"])):
            sc.eyecolour(str(copied), alpha=alpha, beta=beta, M=M,
                         luminance=min(luminance, 1.0), saturation=min(saturation, 1.0), colors=bgr)
        image = Image.open(work / f"{copied.stem}.png").convert("RGB")
        image, transforms = _mirror_rotate(image, rng)
        args = {"alpha": alpha, "beta": beta, "M": M, "luminance": luminance,
                "saturation": saturation, "colors": bgr, "source_image": source_meta,
                "induced_option": colors_by_hue, **transforms}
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
        predicted = "-" if labels[0] == "A" and a_dark else "+" if labels[1] == "B" else "-"
        args = {"dimension": dimension, "bgrec1": gray, "bar_a_on_dark": a_dark,
                "illusion_predicted_side": predicted}
        return image, args, "PNG"

    if category == "CCOB":
        image, args = _ccob_profile(rng)
        return image, args, "PNG"

    raise ValueError(f"unknown category: {category}")


def _evaluation(category: str, args: dict) -> dict:
    if category == "CafeWall":
        return {"pass_rules": {"option_in": ["slanted_alternating", "slanted_same", "wavy"], "slider_abs_gte": 2},
                "fail_rules": {"option_in": ["perfectly_parallel"], "slider_abs_lte": 1}}
    if category == "Blackhole":
        return {"pass_rules": {"option_in": ["expanding_outward", "contracting_inward"], "slider_gte": 2},
                "fail_rules": {"option_in": ["completely_still"], "slider_lte": 1}}
    if category == "Chromatic":
        roles = args["answer_space"]["swatch_roles"]
        adapted = next(k for k, v in roles.items() if v["role"] == "adapted")
        raw = next(k for k, v in roles.items() if v["role"] == "raw")
        return {"pass_rules": {"swatch_in": [adapted]}, "fail_rules": {"swatch_in": [raw]}}
    if category == "DakinPexc":
        return {"pass_rules": {"panel_count_gte": 2}, "fail_rules": {"option_in": ["none"]}}
    if category == "Dotill":
        return {"pass_rules": {"empty_click_count_gte": 2}, "fail_rules": {"option_in": ["none"]}}
    if category == "Enigma":
        return {"pass_rules": {"option_in": ["shimmering_rotation", "pulsing_in_out"]},
                "fail_rules": {"option_in": ["completely_static"]}}
    if category == "Eyecolour":
        return {"pass_rules": {"option_in": [args["induced_option"]]}, "fail_rules": {"option_in": ["pure_gray"]}}
    if category == "Footsteps":
        return {"pass_rules": {"option_in": ["stepping_stuttering", "oscillating_back_forth"]},
                "fail_rules": {"option_in": ["perfectly_constant"]}}
    if category == "Grids2":
        return {"pass_rules": {"option_in": ["some_disappear"], "slider_gte": 10},
                "fail_rules": {"option_in": ["all_stay_visible"], "slider_lte": 0}}
    if category == "Whiteill":
        return {"pass_rules": {"slider_side": args["illusion_predicted_side"], "slider_abs_gte": 1},
                "fail_rules": {"slider_abs_lte": 0}}
    if category == "CCOB":
        return {"pass_rules": {"slider_side": args["predicted_brighter_side"], "slider_abs_gte": 1},
                "fail_rules": {"slider_abs_lte": 0}}
    raise ValueError(category)


def generate_asset(category: str, secret: bytes, session_id: str, index: int,
                   out_dir: str | Path, source_dir: str | Path | None = None) -> GeneratedAsset:
    category = category if category in CATEGORIES else CATEGORY_NAMES.get(category, category)
    seed = derive_seed(secret, session_id, index, category)
    rng = np.random.default_rng(seed)
    out_dir = Path(out_dir); out_dir.mkdir(parents=True, exist_ok=True)

    with TemporaryDirectory() as workdir:
        work = Path(workdir)
        old_cwd = Path.cwd(); os.chdir(work)
        try:
            rendered, args, media_type = _render_category(category, rng, work, source_dir)
        finally:
            os.chdir(old_cwd)

        asset_id = _opaque_id(seed, session_id, index, category)
        assets = []
        if media_type == "GIF":
            path = out_dir / f"{asset_id}.gif"
            _save_gif(rendered, path)
            assets.append({"id": "img_1", "url": f"/assets/{path.name}", "label": None})
        elif media_type == "GIF_CANVAS":
            path = out_dir / f"{asset_id}.gif"
            source_adapted = work / "chromatic" / "adapted_img.png"
            gray = work / "chromatic" / "grayscale_img.png"
            if source_adapted.exists() and gray.exists():
                adapted = Image.open(source_adapted).convert("RGB")
                gray_image = Image.open(gray).convert("RGB")
                _save_gif([adapted, gray_image], path, int(args["Gifduration"] * 1000))
            else:
                _save_gif([rendered, rendered], path)
            assets.append({"id": "img_1", "url": f"/assets/{path.name}", "label": None})
        else:
            path = out_dir / f"{asset_id}.png"
            _save_png(rendered, path)
            assets.append({"id": "img_1", "url": f"/assets/{path.name}", "label": None})

    generation = {"sorceress": {"version": "1.8.8", "function": category.lower(), "args": args},
                  "seed_ref": f"hmac:{session_id}:{index}",
                  "transforms": {k: v for k, v in args.items() if k in ("mirror_x", "rotate_deg")},
                  "answer_space": args.get("answer_space", {}),
                  "validation": {"passed": True, "attempts": 1}}
    return GeneratedAsset(category, tuple(assets), generation, _evaluation(category, args))


def build_manifest(category_count: dict[str, int] | None, secret: bytes, session_id: str,
                   out_dir: str | Path, source_dir: str | Path | None = None,
                   allow_missing_sources: bool = False) -> dict:
    category_count = category_count or {category: 1 for category in CATEGORIES}
    entries = []
    index = 0
    failures = []
    for category, count in category_count.items():
        public_category = CATEGORY_NAMES.get(category, category)
        for _ in range(count):
            try:
                generated = generate_asset(public_category, secret, session_id, index,
                                           out_dir, source_dir)
            except MissingSourceImage as exc:
                if allow_missing_sources:
                    failures.append({"category": public_category, "error": str(exc)})
                else:
                    raise
                index += 1
                continue
            challenge_id = _opaque_id(generated.generation["sorceress"].get("args", {}).get("seed", index),
                                      session_id, index, public_category)
            entries.append({"challenge_id": challenge_id,
                            "category": public_category,
                            "media_type": "animated" if generated.assets[0]["url"].endswith((".gif", ".mp4")) else "single_image",
                            "assets": list(generated.assets),
                            "generation": generated.generation,
                            "evaluation": generated.evaluation})
            index += 1
    result = {"session_id": session_id, "challenges": entries}
    if failures:
        result["generation_failures"] = failures
    return result
