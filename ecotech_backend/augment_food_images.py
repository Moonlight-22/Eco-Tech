"""Expand sparse food image folders with PIL augmentations for better CNN training."""

import random
from pathlib import Path

from PIL import Image, ImageEnhance, ImageOps

BASE_DIR = Path(__file__).resolve().parent
IMAGE_DIR = BASE_DIR / "data" / "food_images"
ALLOWED = {".bmp", ".gif", ".jpeg", ".jpg", ".png"}
TARGET_PER_CLASS = 40


def _augment_image(image):
    if random.random() > 0.5:
        image = ImageOps.mirror(image)
    angle = random.uniform(-18, 18)
    image = image.rotate(angle, resample=Image.BICUBIC, expand=False)
    if random.random() > 0.4:
        scale = random.uniform(0.82, 1.0)
        w, h = image.size
        nw, nh = int(w * scale), int(h * scale)
        cropped = image.resize((nw, nh), Image.BICUBIC)
        canvas = Image.new("RGB", (w, h), (20, 20, 20))
        canvas.paste(cropped, ((w - nw) // 2, (h - nh) // 2))
        image = canvas
    image = ImageEnhance.Brightness(image).enhance(random.uniform(0.85, 1.15))
    image = ImageEnhance.Contrast(image).enhance(random.uniform(0.85, 1.15))
    image = ImageEnhance.Color(image).enhance(random.uniform(0.9, 1.1))
    return image


def expand_sparse_classes(target_per_class=TARGET_PER_CLASS, only_foods=None):
    if not IMAGE_DIR.exists():
        return

    allowed = set(only_foods) if only_foods else None

    for class_dir in sorted(IMAGE_DIR.iterdir()):
        if not class_dir.is_dir():
            continue
        if allowed is not None and class_dir.name not in allowed:
            continue
        sources = [
            path for path in class_dir.iterdir()
            if path.suffix.lower() in ALLOWED and "_aug_" not in path.stem
        ]
        if not sources:
            continue
        existing = [path for path in class_dir.iterdir() if path.suffix.lower() in ALLOWED]
        if len(existing) >= target_per_class:
            continue

        print(f"Augmenting {class_dir.name}: {len(existing)} -> {target_per_class}")
        index = 0
        failures = 0
        while len([p for p in class_dir.iterdir() if p.suffix.lower() in ALLOWED]) < target_per_class:
            src = sources[index % len(sources)]
            try:
                image = Image.open(src).convert("RGB").resize((224, 224))
            except OSError:
                index += 1
                failures += 1
                if failures > len(sources) * 80:
                    break
                continue
            aug = _augment_image(image)
            safe_stem = "".join(ch if ch.isalnum() or ch in "-_" else "_" for ch in src.stem)[:40]
            dest = class_dir / f"{safe_stem}_aug_{index:04d}.jpg"
            try:
                aug.save(dest, format="JPEG", quality=90)
            except OSError as exc:
                print(f"  skip save {dest.name}: {exc}")
                failures += 1
                if failures > len(sources) * 80:
                    break
            index += 1
            if index > target_per_class * 8:
                break


if __name__ == "__main__":
    from food_constants import all_food_names

    expand_sparse_classes(target_per_class=80, only_foods=all_food_names())
