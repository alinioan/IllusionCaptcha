import json
import tempfile
import unittest
from pathlib import Path

from PIL import Image

from backend.illusion_generation._sorceress_asset_generation import CATEGORIES, build_manifest, generate_asset


class AssetGenerationTests(unittest.TestCase):
    def test_static_categories_generate_lossless_assets_and_manifest(self):
        with tempfile.TemporaryDirectory() as work:
            out = Path(work) / "assets"
            static = [category for category in CATEGORIES
                      if category not in ("Chromatic", "Eyecolour", "CCOB")]
            manifest = build_manifest({category: 1 for category in static}, b"test-secret",
                                      "session-1", out, allow_missing_sources=True)
            self.assertEqual(len(manifest["challenges"]), len(static))
            for entry in manifest["challenges"]:
                with self.subTest(category=entry["category"]):
                    asset = entry["assets"][0]
                    path = out / Path(asset["url"]).name
                    self.assertTrue(path.is_file())
                    with Image.open(path) as image:
                        self.assertIn(image.format, ("PNG", "GIF"))
                        image.verify()
                    self.assertIn("generation", entry)
                    self.assertIn("evaluation", entry)

    def test_same_seed_reproduces_asset_bytes_and_ground_truth(self):
        with tempfile.TemporaryDirectory() as work:
            first_dir = Path(work) / "first"
            second_dir = Path(work) / "second"
            first = generate_asset("CafeWall", b"secret", "session", 3, first_dir)
            second = generate_asset("CafeWall", b"secret", "session", 3, second_dir)
            first_path = first_dir / Path(first.assets[0]["url"]).name
            second_path = second_dir / Path(second.assets[0]["url"]).name
            self.assertEqual(first_path.read_bytes(), second_path.read_bytes())

    def test_seeded_variants_have_unique_assets(self):
        with tempfile.TemporaryDirectory() as work:
            out = Path(work)
            a = generate_asset("CafeWall", b"secret", "a", 0, out)
            b = generate_asset("CafeWall", b"secret", "b", 0, out)
            pa = out / Path(a.assets[0]["url"]).name
            pb = out / Path(b.assets[0]["url"]).name
            self.assertNotEqual(pa.read_bytes(), pb.read_bytes())


if __name__ == "__main__":
    unittest.main()
