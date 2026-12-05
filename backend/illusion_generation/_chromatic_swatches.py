"""Three-color answer swatches for chromatic adaptation challenges."""

from itertools import combinations

import numpy as np
from colour import delta_E
from PIL import Image, ImageCms, ImageDraw, ImageEnhance


def _lab_colors(colors: list[tuple[int, int, int]]) -> np.ndarray:
    strip = Image.new("RGB", (len(colors), 1))
    strip.putdata(colors)
    lab = ImageCms.profileToProfile(strip, ImageCms.createProfile("sRGB"),
                                    ImageCms.createProfile("LAB"), outputMode="LAB")
    values = np.array([lab.getpixel((x, 0)) for x in range(len(colors))], dtype=float)
    values[:, 0] *= 100 / 255
    return values


def palette_distances(palettes: list[list[tuple[int, int, int]]]) -> np.ndarray:
    lab = _lab_colors([color for palette in palettes for color in palette]).reshape(-1, 3, 3)
    lab[:, :, 1:] -= 128
    return delta_E(lab[:, None], lab[None, :], method="CIE 2000").mean(axis=-1)


def _dominant_colors(source: Image.Image) -> list[tuple[int, int, int]]:
    sample = source.convert("RGB")
    sample.thumbnail((256, 256), Image.Resampling.NEAREST)
    clusters = sample.quantize(colors=16)
    centers = clusters.getpalette()
    labels = np.asarray(clusters)
    pixels = np.asarray(sample, dtype=np.int32)
    candidates = []
    populations = []
    for count, index in sorted(clusters.getcolors(), reverse=True):
        members = pixels[labels == index]
        center = centers[index * 3:index * 3 + 3]
        # Pick an original pixel near each cluster center instead of using a synthetic average.
        nearest = np.square(members - center).sum(axis=1).argmin()
        candidates.append(tuple(int(channel) for channel in members[nearest]))
        populations.append(count)

    # Start with the most common color, then balance coverage and perceptual distance.
    lab = _lab_colors(candidates)
    weights = (np.array(populations) / populations[0]) ** 0.35
    selected = [0]
    distances = np.linalg.norm(lab - lab[0], axis=1)
    for _ in range(min(3, len(candidates)) - 1):
        scores = distances * weights
        scores[selected] = -1
        index = int(scores.argmax())
        selected.append(index)
        distances = np.minimum(distances, np.linalg.norm(lab - lab[index], axis=1))

    colors = [candidates[index] for index in selected]
    colors.extend([colors[-1]] * (3 - len(colors)))
    return colors


def build_swatches(source: Image.Image, rng: np.random.Generator) -> dict:
    raw = _dominant_colors(source)
    original = Image.new("RGB", (3, 1))
    original.putdata(raw)
    positions = ((0, 0), (1, 0), (2, 0))
    desaturated = ImageEnhance.Color(original).enhance(0.35)
    dulled = [desaturated.getpixel(position) for position in positions]
    if palette_distances([raw, dulled])[0, 1] < 10:
        # Preserve the remaining chroma and adjust lightness only as much as needed.
        neutral = Image.new("RGB", original.size, "white" if _lab_colors(raw)[:, 0].mean() < 85 else "black")
        for amount in (0.12, 0.24, 0.38, 0.55):
            adjusted = Image.blend(desaturated, neutral, amount)
            dulled = [adjusted.getpixel(position) for position in positions]
            if palette_distances([raw, dulled])[0, 1] >= 10:
                break

    palettes = [raw, dulled]
    for tint in ((234, 103, 37), (38, 124, 234), (194, 43, 175), (50, 180, 72)):
        tinted = Image.blend(original, Image.new("RGB", original.size, tint), 0.65)
        palettes.append([tinted.getpixel(position) for position in positions])

    distances = palette_distances(palettes)
    # Select the pair whose closest match to another option is still far apart.
    first, second = max(combinations(range(2, len(palettes)), 2),
                        key=lambda pair: min(distances[0, pair[0]], distances[1, pair[0]],
                                             distances[0, pair[1]], distances[1, pair[1]],
                                             distances[pair]))
    variants = [("raw", raw), ("adapted", dulled),
                ("distractor", palettes[first]), ("distractor", palettes[second])]

    rng.shuffle(variants)
    return {letter: {"role": role, "rgb": palette}
            for letter, (role, palette) in zip("ABCD", variants)}


def draw_swatches(frame: Image.Image, swatches: dict, *, indexed: bool = False) -> Image.Image:
    width, height = frame.size
    white, ink = (255, 255, 255), (20, 20, 20)
    palettes = {letter: [tuple(color) for color in swatches[letter]["rgb"]] for letter in "ABCD"}
    if indexed:
        # Reserve exact GIF palette entries for the footer before quantizing the photo.
        footer_colors = list(dict.fromkeys([white, ink] + [
            color for colors in palettes.values() for color in colors
        ]))
        photo_colors = 256 - len(footer_colors)
        frame = frame.quantize(colors=photo_colors)
        palette = frame.getpalette()[:photo_colors * 3]
        palette += [0] * (photo_colors * 3 - len(palette))
        palette += [channel for color in footer_colors for channel in color]
        fills = {color: photo_colors + i for i, color in enumerate(footer_colors)}
        canvas = Image.new("P", (width, height + 80), fills[white])
        canvas.putpalette(palette)
        frame.putpalette(palette)
    else:
        fills = {color: color for colors in palettes.values() for color in colors}
        fills[ink] = ink
        canvas = Image.new("RGB", (width, height + 80), white)

    canvas.paste(frame, (0, 0))
    draw = ImageDraw.Draw(canvas)
    option_width = width // 4
    chip_width = (option_width - 40) // 3
    for i, (letter, colors) in enumerate(palettes.items()):
        center = i * option_width + option_width // 2
        draw.text((center, height + 16), letter, fill=fills[ink], anchor="mm")
        left = center - 3 * chip_width // 2
        for color in colors:
            draw.rectangle((left, height + 30, left + chip_width - 1, height + 65),
                           fill=fills[color], outline=fills[ink])
            left += chip_width
    return canvas
