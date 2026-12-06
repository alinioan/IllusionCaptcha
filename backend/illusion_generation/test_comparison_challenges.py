import tempfile
import unittest
from pathlib import Path

import numpy as np
from PIL import Image, ImageSequence

from backend.illusion_generation import _comparison_challenges as comparisons
from backend.illusion_generation._sorceress_asset_generation import build_manifest


class ComparisonChallengeTests(unittest.TestCase):
    def test_blackhole_preserves_the_native_sorceress_target_and_dot_lattice(self):
        with tempfile.TemporaryDirectory() as work:
            path = Path(work)
            canvas, args = comparisons.blackhole(np.random.default_rng(42), path)
            with Image.open(path / "blackhole.png") as image:
                target = np.asarray(image.convert("L"))
            lattice = target == args["dark"]
            self.assertTrue(lattice.any())
            width, height = args["panel_size"]
            for role, (x, y) in zip(args["panel_order"], args["panel_origins"]):
                panel = np.asarray(canvas.crop((x, y, x + width, y + height)).convert("L"))
                if role == "illusion":
                    np.testing.assert_array_equal(panel, target)
                else:
                    self.assertTrue((panel[lattice] == args["dark"]).all())
                    self.assertFalse(np.array_equal(panel[~lattice], target[~lattice]))

    def test_manifest_binds_correct_choice_to_the_display_order(self):
        categories = {"Blackhole": 1, "Enigma": 1, "Footsteps": 1}
        with tempfile.TemporaryDirectory() as work:
            out = Path(work)
            manifest = build_manifest(categories, b"comparison-test", "comparison", out)
            for entry in manifest["challenges"]:
                category = entry["category"]
                space = entry["generation"]["answer_space"]
                order = space["panel_order"]
                prefix = "loop" if category == "Footsteps" else "panel"
                correct = f"{prefix}_{order.index('illusion') + 1}"
                self.assertEqual(len(set(order)), 3)
                self.assertEqual(space["correct_option"], correct)
                self.assertEqual(space["chance_baseline"], 0.125 if category == "Enigma" else 0.25)
                self.assertEqual(entry["generation"]["sorceress"]["function"], category.lower())
                args = entry["generation"]["renderer"]["args"]
                self.assertGreaterEqual(args["panel_size"][0], 500)
                self.assertEqual(len({y for _, y in args["panel_origins"]}), 2)
                rules = entry["evaluation"]["pass_rules"]
                if category == "Enigma":
                    self.assertEqual(entry["input_type"], "multi_select")
                    self.assertEqual(rules["field_in"], {"field": "selections", "value": [[correct]]})
                else:
                    self.assertEqual(entry["input_type"], "single_select")
                    self.assertEqual(rules, {"option_eq": correct})

                if category == "Footsteps":
                    width = args["canvas_width"]
                    path = out / Path(entry["assets"][0]["url"]).name
                    with Image.open(path) as gif:
                        self.assertEqual(gif.n_frames, width // args["speed"])
                        for offset, frame in enumerate(ImageSequence.Iterator(gif)):
                            self.assertEqual(frame.info["duration"], 30)
                            pixels = np.asarray(frame.convert("RGB"))
                            for y, color in zip((args["y_yellow"], args["y_blue"]), args["bar_colors"]):
                                expected = (np.arange(width) - args["initial_x"] - offset * args["speed"]) % width
                                expected = expected < args["block_width"]
                                for x, top in args["panel_origins"]:
                                    row = pixels[top + y, x:x + width]
                                    np.testing.assert_array_equal((row == color).all(axis=1), expected)

    def test_cafewall_renders_both_mirror_directions_and_bright_mortar_twins(self):
        rng = np.random.default_rng(42)
        outcomes = set()
        phases = set()
        brick_periods = set()
        row_counts = set()
        gray_mortars = set()
        twins = 0
        reference_path = Path(__file__).resolve().parents[2] / "sorceress_gallery" / "cafeWall.png"
        with Image.open(reference_path) as reference_image:
            reference = np.asarray(reference_image.convert("L"))
        with tempfile.TemporaryDirectory() as work:
            for _ in range(24):
                image, args = comparisons.cafewall(rng, Path(work))
                pixels = np.asarray(image)
                margin = args["field_margin"]
                height = args["row_count"] * 80
                self.assertEqual(image.mode, "RGB")
                self.assertEqual(image.size, (1200 + 2 * margin, height))
                self.assertEqual(args["mortar_centres"], list(range(0, height, 80)))
                self.assertEqual(args["mortar_width"], 5)
                phases.add(args["phase_x"])
                brick_periods.add(args["brick_period"])
                row_counts.add(args["row_count"])
                columns = (np.arange(1200) * 200 // args["brick_period"] - args["phase_x"]) % 200
                field = reference[:height, columns]
                palette = np.zeros(256, dtype=np.uint8)
                palette[[0, 128, 255]] = [args["dark"], args["mortar"], args["light"]]
                field = palette[field]
                if args["mirror_x"]:
                    field = field[:, ::-1]
                row = args["highlighted_row"]
                expected = "left" if bool(row % 2) != args["mirror_x"] else "right"
                if args["twin"]:
                    twins += 1
                    self.assertGreater(args["mortar"], args["light"])
                    expected = "same"
                else:
                    gray_mortars.add(args["mortar"])
                    self.assertLess(args["mortar"], args["light"])
                np.testing.assert_array_equal(pixels[:, margin:-margin], np.repeat(field[:, :, None], 3, axis=2))
                self.assertEqual(args["highlighted_lines"], [row, row + 1])
                for x in (margin // 2, image.width - 1 - margin // 2):
                    for line, centre in enumerate(args["mortar_centres"]):
                        marker = (200, 0, 0) if line in args["highlighted_lines"] else (255,) * 3
                        np.testing.assert_array_equal(pixels[centre, x], marker)
                self.assertEqual(args["correct_option"], expected)
                outcomes.add(expected)
        self.assertEqual(outcomes, {"left", "right", "same"})
        self.assertTrue(2 <= twins <= 12)
        self.assertGreater(len(phases), 1)
        self.assertGreater(len(brick_periods), 1)
        self.assertGreater(len(row_counts), 1)
        self.assertGreater(len(gray_mortars), 1)
