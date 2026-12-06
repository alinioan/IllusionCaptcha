from pathlib import Path
from PIL import Image


def load_challenge_images(challenge: dict, base_dir: Path, gif_frames: int = 4) -> list[Image.Image]:
    images = []
    for asset in challenge["assets"]:
        rel_path = asset["url"].lstrip("/")
        full_path = base_dir / rel_path
        if not full_path.exists():
            raise FileNotFoundError(f"Missing asset: {full_path}")

        with Image.open(full_path) as img:
            if getattr(img, "is_animated", False) and img.n_frames > 1:
                total = img.n_frames
                indices = [int(i * (total - 1) / (gif_frames - 1)) for i in range(gif_frames)]
                for idx in indices:
                    img.seek(idx)
                    images.append(img.convert("RGB").copy())
            else:
                images.append(img.convert("RGB").copy())
    return images