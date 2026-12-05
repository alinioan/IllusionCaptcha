"""Section 6 asset generators built around Sorceress v1.8.8."""

from __future__ import annotations

import hashlib
import hmac
import logging
import os
import shutil
from dataclasses import dataclass
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import Iterator

import cv2
import matplotlib
import numpy as np
from PIL import Image, ImageDraw, ImageOps

matplotlib.use("Agg")
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("MPLBACKEND", "Agg")

if __package__:
    from . import _comparison_challenges as comparisons
    from . import _kinetic_camouflage as kinetic
    from ._challenge_spec import evaluation, presentation
    from ._chromatic_swatches import build_swatches, draw_swatches, palette_distances
else:
    import _comparison_challenges as comparisons
    import _kinetic_camouflage as kinetic
    from _challenge_spec import evaluation, presentation
    from _chromatic_swatches import build_swatches, draw_swatches, palette_distances

from sorceress import sorceress as sc


CATEGORIES = (
    "Blackhole", "CafeWall", "Chromatic", "DakinPexc", "Dotill",
    "Enigma", "Footsteps", "Grids2", "Whiteill", "CCOB", "KineticCamouflage",
)
SOURCE_CATEGORIES = ("Chromatic", "CCOB", "KineticCamouflage")
COMPARISON_CATEGORIES = {
    "Blackhole": (comparisons.blackhole, "PNG"),
    "CafeWall": (comparisons.cafewall, "PNG"),
    "Enigma": (comparisons.enigma, "PNG"),
    "Footsteps": (comparisons.footsteps, "GIF"),
}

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


def _save_gif(frames: list[Image.Image], path: Path, duration_ms: int | list[int] = 33,
              disposal: int = 2) -> None:
    frames[0].save(path, save_all=True, append_images=frames[1:], duration=duration_ms,
                   loop=0, disposal=disposal)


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
    if not category_dir.is_dir():
        return []

    usable = []
    extensions = {".png", ".jpg", ".jpeg"}
    minimum_size = 480 if category == "Chromatic" else 400
    for path in sorted(category_dir.iterdir()):
        if path.suffix.lower() not in extensions:
            continue
        try:
            with Image.open(path) as image:
                if image.width < minimum_size or image.height < minimum_size:
                    continue
                image.verify()
            if category == "KineticCamouflage":
                kinetic.object_id(path)
                kinetic.read_silhouette(path)
        except Exception:
            continue
        usable.append((path, {"folder": folder, "file": path.name, "sidecar": None}))
    if category == "KineticCamouflage":
        ids = sorted({kinetic.object_id(path) for path, _ in usable})
        for _, meta in usable:
            meta["object_ids"] = ids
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
    if image.size != (480, 480):
        image = image.resize((480, 480), Image.Resampling.NEAREST)
    return image, {"dimension": dimension, "bg_color": bg_color,
                   "black": black, "white": white, "control": control,
                   "target_delta": delta}


def _render_ccob(src: Path, rng: np.random.Generator) -> tuple[Image.Image, dict]:
    width, height = 720, 440
    plateau = int(rng.integers(112, 145))
    amplitude = int(rng.integers(34, 47))
    decay = int(rng.integers(32, 54))
    edge = width // 2 + int(rng.integers(-36, 37))
    polarity = 1 if rng.integers(0, 2) else -1
    plateau_width = width // 8
    texture_amplitude = 14

    with Image.open(src) as source:
        source.draft("RGB", (1024, 1024))
        photo = ImageOps.fit(ImageOps.exif_transpose(source), (width, height),
                             Image.Resampling.LANCZOS).convert("L")
    luminance = np.asarray(photo, dtype=np.float64)
    # Center each column so the photo texture cannot bias the left/right luminance.
    texture = luminance - luminance.mean(axis=0)
    texture *= texture_amplitude / max(1.0, np.abs(texture).max())

    x = np.arange(width)
    distance = np.abs(x - edge + 0.5) - 0.5
    tail = np.exp(-3.0)
    ramp = np.maximum(0, (np.exp(-distance / decay) - tail) / (1 - tail))
    profile = plateau + polarity * amplitude * np.where(x < edge, -ramp, ramp)

    # Fade out the texture at the central edge and in both flat outer plateaus.
    outer_distance = np.minimum(x, width - 1 - x) - plateau_width + 1
    texture_weight = np.clip(outer_distance / 36, 0, 1) * np.clip((distance - 10) / 42, 0, 1)
    pixels = np.rint(profile + texture * texture_weight).astype(np.uint8)
    return Image.fromarray(pixels), {
        "canvas": [width, height], "plateau_gray": plateau, "plateau_width": plateau_width,
        "edge_x": edge, "amplitude": amplitude, "decay": decay, "polarity": polarity,
        "texture_amplitude": texture_amplitude,
        "predicted_brighter_side": "right" if polarity > 0 else "left",
    }


def _render_category(
    category: str, rng: np.random.Generator, work: Path, source_choice: tuple[Path, dict] | None,
) -> tuple[Image.Image | list[Image.Image], dict, str]:
    if category in COMPARISON_CATEGORIES:
        renderer, media_type = COMPARISON_CATEGORIES[category]
        rendered, args = renderer(rng, work)
        return rendered, args, media_type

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
        order = list(range(4))
        rng.shuffle(order)
        grid, positions = comparisons.panel_grid((480, 480), [f"Panel {index + 1}" for index in order])
        for destination, source_index in zip(positions, order):
            grid.paste(panels[source_index], destination)
        illusion = [i + 1 for i in range(4) if i not in control_positions]
        control = [i + 1 for i in sorted(control_positions)]
        args = {"panel_positions": order, "illusion_panels": illusion,
                "control_panels": sorted(control), "panels": panel_args,
                "panel_size": [480, 480], "panel_origins": positions}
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
        image, args = _render_ccob(src, rng)
        args["source_image"] = source_meta
        return image, args, "PNG"

    if category == "KineticCamouflage":
        try:
            frames, args = kinetic.render(src, rng, source_meta["object_ids"])
        except ValueError as exc:
            raise InvalidAsset(str(exc)) from exc
        args["source_image"] = source_meta
        return frames, args, "GIF"

    raise ValueError(f"unknown category: {category}")


def _validate_media(category: str, args: dict, path: Path) -> None:
    if category == "Footsteps" and args["canvas_width"] % args["speed"]:
        raise InvalidAsset("Footsteps canvas width must be a multiple of the speed")
    if category == "CafeWall":
        dark, mortar, light = args["dark_rgb"], args["mortar"], args["light_rgb"]
        if not (max(dark) < min(light) and max(light) < mortar if args["twin"]
                else max(dark) < mortar < min(light)):
            raise InvalidAsset("CafeWall mortar luminance does not match the recorded variant")
    with Image.open(path) as image:
        expected_format = "GIF" if path.suffix == ".gif" else "PNG"
        if image.format != expected_format or image.getexif() or "comment" in image.info:
            raise InvalidAsset("Unexpected media format or metadata")
        if expected_format == "GIF" and (image.n_frames < 2 or image.info.get("loop") != 0):
            raise InvalidAsset("Animated media must have multiple frames and loop")
        if category == "KineticCamouflage":
            if image.size != (kinetic.SIZE, kinetic.SIZE) or image.n_frames != kinetic.FRAME_COUNT:
                raise InvalidAsset(f"KineticCamouflage must have {kinetic.FRAME_COUNT} frames at {kinetic.SIZE} by {kinetic.SIZE}")
            positions = np.asarray(args["motion_path"])
            speed = np.linalg.norm(np.roll(positions, -1, axis=0) - positions, axis=1)
            if np.any((speed < 2) | (speed > 6)):
                raise InvalidAsset("KineticCamouflage movement is outside 2–6 pixels per frame")
            object_width, _ = args["object_mask"]["size"]
            for path, (width, height) in zip(args["distractor_paths"], args["distractor_sizes"], strict=True):
                x, y = np.asarray(path).T
                gap = np.maximum(positions[:, 0] - x - width, x - positions[:, 0] - object_width)
                if np.any(gap < kinetic.DISTRACTOR_GAP) or np.any(
                    (x < 0) | (y < 0) | (x + width > kinetic.SIZE) | (y + height > kinetic.SIZE)
                ):
                    raise InvalidAsset("KineticCamouflage distractor left its lane or came too close to the object")
            palette = set(args["palette"])
            block_size = args["blockSize"]
            for index, duration in enumerate(kinetic.frame_durations()):
                image.seek(index)
                if image.info.get("duration") != duration:
                    raise InvalidAsset("KineticCamouflage frame duration changed in encoding")
                grid = np.asarray(image.convert("RGB"))[::block_size, ::block_size]
                if not {tuple(color) for color in grid.reshape(-1, 3)} <= palette:
                    raise InvalidAsset("KineticCamouflage uses colors outside the shared palette")
        elif category == "CafeWall":
            pixels = np.asarray(image)
            width = args["mortar_width"]
            highlight = args["highlight_rgb"]
            if args["twin"] and comparisons.relative_luminance(highlight) <= comparisons.relative_luminance(args["light_rgb"]):
                raise InvalidAsset("CafeWall tinted twin mortar must be brighter than the light bricks")
            for line, centre in enumerate(args["mortar_centres"][1:-1], 1):
                top = centre - width // 2
                color = highlight if line in args["highlighted_lines"] else (args["mortar"],) * 3
                if not (pixels[top:top + width] == color).all():
                    raise InvalidAsset("CafeWall mortar must remain horizontal and match its recorded color")
        elif category == "Footsteps":
            if image.n_frames != args["canvas_width"] // args["speed"]:
                raise InvalidAsset("Footsteps loops must contain one complete pass of the bars")
            for index in range(image.n_frames):
                image.seek(index)
                if image.info.get("duration") != args["frame_duration_ms"]:
                    raise InvalidAsset("Footsteps frame timing changed in encoding")
        elif category == "CCOB":
            pixels = np.asarray(image.convert("L"))
            width = args["plateau_width"]
            gray = args["plateau_gray"]
            if not ((pixels[:, :width] == gray).all() and (pixels[:, -width:] == gray).all()):
                raise InvalidAsset("CCOB outer plateaus must share the same pixel value")
            edge = args["edge_x"]
            delta = args["polarity"] * args["amplitude"]
            if not ((pixels[:, edge - 1] == gray - delta).all() and (pixels[:, edge] == gray + delta).all()):
                raise InvalidAsset("CCOB edge direction does not match the recorded polarity")
        elif category == "Chromatic":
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
                if category == "KineticCamouflage":
                    _save_gif(rendered, path, kinetic.frame_durations(), disposal=1)
                elif media_type == "GIF":
                    duration_ms = args["Gifduration"] * 1000 if category == "Chromatic" else args["frame_duration_ms"]
                    _save_gif(rendered, path, duration_ms, disposal=1 if category == "Footsteps" else 2)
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
                                                   "apparent_tilt_pattern", "predicted_brighter_side",
                                                   "illusion_predicted_side", "actual_object",
                                                   "correct_option", "panel_order")
                         if key in args})
    generation = {"seed_ref": f"hmac:{session_id}:{index}",
                  "transforms": {k: v for k, v in args.items() if k in ("mirror_x", "rotate_deg", "crop")},
                  "answer_space": answer_space,
                  "validation": {"passed": True, "attempts": attempt}}
    if category == "CCOB":
        generation["renderer"] = {"function": "cornsweet_profile", "args": args}
    elif category == "KineticCamouflage":
        generation["renderer"] = {"function": "kinetic_camouflage", "args": args}
    elif category in COMPARISON_CATEGORIES:
        renderer, _ = COMPARISON_CATEGORIES[category]
        generation["renderer"] = {"function": renderer.__name__, "args": args}
        function = "cafeWall" if category == "CafeWall" else renderer.__name__
        generation["sorceress"] = {"version": "1.8.8", "function": function, "args": args["library_args"]}
    else:
        functions = {"DakinPexc": "dakinPex"}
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
