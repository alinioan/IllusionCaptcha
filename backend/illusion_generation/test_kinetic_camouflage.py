import base64
import tempfile
import unittest
import zlib
from pathlib import Path

import numpy as np
from PIL import Image, ImageSequence

from backend.illusion_generation._kinetic_camouflage import DEFAULT_OBJECTS
from backend.illusion_generation._sorceress_asset_generation import build_manifest, generate_asset


class KineticCamouflageTests(unittest.TestCase):
    def test_batch_uses_all_masks_and_encodes_three_second_clips(self):
        with tempfile.TemporaryDirectory() as work:
            out = Path(work)
            manifest = build_manifest({"KineticCamouflage": 8}, b"kinetic-test", "test", out)
            picks = []
            distractors_seen = 0
            for entry in manifest["challenges"]:
                generation = entry["generation"]
                args = generation["renderer"]["args"]
                actual = generation["answer_space"]["actual_object"]
                picks.append(actual)
                self.assertEqual(entry["media_type"], "animated")
                self.assertEqual(entry["input_type"], "radio_plus_slider")
                options = [option["id"] for option in entry["input_config"]["options"]]
                self.assertEqual(len(options), 8)
                self.assertEqual(set(options), {*DEFAULT_OBJECTS, "none"})
                self.assertEqual(options, generation["answer_space"]["option_order"])
                self.assertEqual(options.count(actual), 1)
                self.assertIn("none", options)
                self.assertEqual(entry["evaluation"]["pass_rules"],
                                 {"option_eq": actual, "slider_gte": 2, "slider_lte": 10})

                mask_data = args["object_mask"]
                width, height = mask_data["size"]
                packed = zlib.decompress(base64.b64decode(mask_data["data"]))
                mask = np.unpackbits(np.frombuffer(packed, dtype=np.uint8), count=width * height)
                self.assertGreater(mask.sum(), 0)
                self.assertLess(mask.sum(), mask.size)
                self.assertGreaterEqual(max(width, height), 218)

                motion = np.asarray(args["motion_path"])
                leftmost = motion[:, 0].min()
                rightmost = motion[:, 0].max() + width
                for path, (patch_width, _) in zip(args["distractor_paths"], args["distractor_sizes"], strict=True):
                    x = np.asarray(path)[:, 0]
                    self.assertTrue((x + patch_width <= leftmost - 36).all() or (x >= rightmost + 36).all())
                    distractors_seen += 1

                asset = out / Path(entry["assets"][0]["url"]).name
                with Image.open(asset) as image:
                    self.assertEqual((image.format, image.size, image.n_frames), ("GIF", (544, 544), 45))
                    self.assertEqual(image.info["loop"], 0)
                    self.assertEqual(sum(frame.info["duration"] for frame in ImageSequence.Iterator(image)), 3000)
                    image.seek(0)
                    pixels = np.asarray(image.convert("RGB"))
                block_size = args["blockSize"]
                palette = set(args["palette"])
                self.assertLessEqual({tuple(color) for color in pixels[::block_size, ::block_size].reshape(-1, 3)},
                                     palette)
                cells = pixels[::block_size, ::block_size]
                np.testing.assert_array_equal(
                    pixels, cells.repeat(block_size, axis=0).repeat(block_size, axis=1)[:544, :544]
                )
            self.assertEqual(set(picks[:7]), set(DEFAULT_OBJECTS))
            self.assertNotEqual(picks[6], picks[7])
            self.assertGreater(distractors_seen, 0)

    def test_seed_reproduces_bytes_and_manifest_metadata(self):
        with tempfile.TemporaryDirectory() as work:
            first_dir = Path(work, "first")
            second_dir = Path(work, "second")
            first = generate_asset("KineticCamouflage", b"kinetic-test", "test", 4, first_dir)
            second = generate_asset("KineticCamouflage", b"kinetic-test", "test", 4, second_dir)
            name = Path(first.assets[0]["url"]).name
            self.assertEqual(first, second)
            self.assertEqual((first_dir / name).read_bytes(), (second_dir / name).read_bytes())
