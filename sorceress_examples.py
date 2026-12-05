#!/usr/bin/env python3
"""Render one example per entry in the Sorceress 1.8.8 API reference."""

import argparse
import os
from pathlib import Path
from shutil import copyfile
from tempfile import TemporaryDirectory
from unittest.mock import Mock, patch

import cv2
import matplotlib
import numpy as np
import pygame
from PIL import Image, ImageDraw
from sorceress import sorceress as sc


def make_inputs():
    """Draw a color scene and an eye with a known iris position."""
    scene = Image.new("RGB", (480, 480), "#56b9ed")
    draw = ImageDraw.Draw(scene)
    draw.ellipse((304, 48, 405, 149), fill="#ffdb58")
    draw.polygon([(0, 318), (126, 128), (250, 319)], fill="#7967aa")
    draw.polygon([(131, 322), (326, 180), (480, 299), (480, 380)], fill="#ac7793")
    draw.rectangle((0, 310, 480, 480), fill="#5a9a54")
    draw.polygon([(254, 310), (275, 310), (355, 480), (117, 480)], fill="#f3c58a")
    scene.save("scene.png")

    eye = Image.new("RGB", scene.size, "#c18e78")
    draw = ImageDraw.Draw(eye)
    draw.polygon([(45, 205), (82, 166), (131, 148), (182, 146), (237, 159),
                  (292, 192), (248, 224), (192, 247), (127, 249), (78, 234)],
                 fill="#f3e7dd", outline="#442b27", width=5)
    draw.ellipse((121, 152, 205, 236), fill="#829e9d", outline="#415044", width=4)
    draw.ellipse((145, 176, 181, 212), fill="#282521")
    draw.ellipse((145, 177, 155, 187), fill="white")
    draw.arc((47, 112, 286, 224), 203, 325, fill="#59392e", width=11)
    eye.save("eye.png")

    # A subtle step gives ccob a controlled lightness edge to filter.
    edge = Image.new("L", scene.size, 116)
    ImageDraw.Draw(edge).rectangle((240, 0, 480, 480), fill=140)
    edge.save("edge.png")


def chromatic():
    sc.chromatic("scene.png")
    with Image.open("chromatic/adapted_img.png") as color, Image.open(
        "chromatic/grayscale_img.png"
    ) as gray:
        # GIF durations in Pillow are milliseconds.
        color.save("chromatic.gif", save_all=True, append_images=[gray.convert("RGB")],
                   duration=[7000, 2500], loop=0)


def eyecolour():
    with patch.object(cv2, "selectROI", return_value=(127, 158, 72, 72)):
        sc.eyecolour("eye.png")


def ccob():
    with patch.object(sc.plt, "show"):
        sc.ccob("edge.png", plttitle="ccob.png")
    sc.plt.close()


def realtimegrid():
    frame = cv2.imread("scene.png")
    camera = Mock()
    camera.read.return_value = (True, frame)
    controls = {"vertical": 48, "horizontal": 48, "Wthickness": 1, "Hthickness": 1}
    frames = {}
    # Run the webcam effect on one sample frame.
    with patch.multiple(
        cv2, VideoCapture=Mock(return_value=camera), namedWindow=Mock(),
        resizeWindow=Mock(), createTrackbar=Mock(),
        getTrackbarPos=lambda name, window: controls[name],
        imshow=frames.__setitem__, waitKey=lambda delay: 27, destroyAllWindows=Mock(),
    ):
        sc.realtimegrid()
    cv2.imwrite("realtimegrid.png", frames["cam"])


def footsteps():
    surface = pygame.Surface((484, 210))
    frames = []

    def capture_frame():
        rgb = pygame.image.tobytes(surface, "RGB")
        frames.append(Image.frombytes("RGB", surface.get_size(), rgb))

    def events():
        return [pygame.event.Event(pygame.QUIT)] if len(frames) == 120 else []

    # Capture the API's animation on an offscreen Pygame surface.
    with patch.multiple(pygame, init=Mock(), quit=Mock()), patch.multiple(
        pygame.display, set_mode=Mock(return_value=surface), set_caption=Mock(),
        flip=capture_frame,
    ), patch.object(pygame.event, "get", events), patch.object(
        pygame.time, "wait"
    ), patch.object(pygame.mouse, "get_pressed", return_value=(False, False, False)):
        sc.footsteps(speed=4, canvas_height=210, y_yellow=65, y_blue=125)
    frames[0].save("footsteps.gif", save_all=True, append_images=frames[1:120],
                   duration=30, loop=0)


# Sorceress multiplies these background colors by a uint8 array. Passing
# uint8 colors keeps the resulting arrays compatible with OpenCV drawing.
WHITE = np.full(3, 255, dtype=np.uint8)
GRAY = np.full(3, 128, dtype=np.uint8)

# Map API names to renderers and the files to keep from each run.
EXAMPLES = {
    "chromatic": (chromatic, "chromatic.gif"),
    "dotill": (lambda: sc.dotill((640, 640), dotcolor=(255, 255, 255),
                                horizontalcolor=(112,) * 3, verticalcolor=(112,) * 3,
                                dotradius=7, horizontalthickness=10, verticalthickness=10),
               "BGRoutput.png"),
    "realtimegrid": (realtimegrid, "realtimegrid.png"),
    "dolboeuf": (lambda: sc.dolboeuf("dolboeuf", bg_color=WHITE), "dolboeuf.png"),
    "kanizsa": (lambda: sc.kanizsa("kanizsa", circleColor=(20, 20, 20)), "kanizsa.png"),
    "dakinPex": (lambda: sc.dakinPex("dakinPex", bg_color=GRAY), "dakinPex.png"),
    "bruno": (lambda: sc.bruno("bruno"), "bruno.png"),
    "ccob": (ccob, "ccob.png"),
    "ponzol": (lambda: sc.ponzol("ponzol", bgcolor=WHITE), "ponzol.png"),
    "eyecolour": (eyecolour, "eye.png"),
    "tAki2001": (lambda: sc.tAki2001("tAki2001"), "tAki2001.png"),
    "addlines": (lambda: sc.addlines("scene.png", frequency=12), "scenever7.png"),
    "cafeWall": (lambda: sc.cafeWall("cafeWall"), "cafeWall.png"),
    "ebbinghaus": (lambda: sc.ebbinghaus("ebbinghaus", randcirclecolors=False), "ebbinghaus.png"),
    "whiteill": (lambda: sc.whiteill(outputname="whiteill"), "whiteill.png"),
    "enigma": (lambda: sc.enigma(outputname="enigma", gif=False), "enigma.png"),
    "blackhole": (lambda: sc.blackhole(outputname="blackhole"), "blackhole.png"),
    "colorgrids": (lambda: sc.colorgrids("scene.png", style="grids", width=1), "scenegridillusion.png"),
    "munker": (sc.munker, "munker1200x1200.png"),
    "munker2": (sc.munker2, "munker2900x900.png"),
    "pareidolia": (sc.pareidolia, "pareidolia700x700.png"),
    "grids2": (sc.grids2, "grids2340x640.png"),
    "spirals": (lambda: sc.spirals((512, 512)), "spirals.png"),
    "negate_image": (lambda: sc.negate_image("scene.png", "subtract", "bgr", 3), "scene_neg.png"),
    "footsteps": (footsteps, "footsteps.gif"),
}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("names", nargs="*", metavar="ILLUSION",
                        help="API names to render (default: all)")
    parser.add_argument("--out", type=Path, default=Path("sorceress_gallery"))
    args = parser.parse_args()
    for name in args.names:
        if name not in EXAMPLES:
            parser.error(f"unknown illusion {name!r}. Choose from {', '.join(EXAMPLES)}")

    matplotlib.use("Agg")
    output = args.out.resolve()
    output.mkdir(parents=True, exist_ok=True)
    cwd = Path.cwd()
    with TemporaryDirectory() as workdir:
        os.chdir(workdir)
        try:
            make_inputs()
            for name in dict.fromkeys(args.names or EXAMPLES):
                render, filename = EXAMPLES[name]
                render()
                path = output / (name + Path(filename).suffix)
                copyfile(filename, path)
                print(path)
        finally:
            os.chdir(cwd)


if __name__ == "__main__":
    main()
