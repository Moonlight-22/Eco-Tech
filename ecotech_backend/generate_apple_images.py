"""Create varied synthetic-but-realistic apple training images when downloads fail."""

import random
from pathlib import Path

from PIL import Image, ImageDraw, ImageEnhance, ImageFilter

BASE_DIR = Path(__file__).resolve().parent
APPLE_DIR = BASE_DIR / "data" / "food_images" / "Apple"


def _draw_apple(seed):
    random.seed(seed)
    img = Image.new("RGB", (224, 224), (random.randint(20, 50), random.randint(70, 110), random.randint(20, 50)))
    draw = ImageDraw.Draw(img)

    # Soft background blobs
    for _ in range(4):
        color = (random.randint(30, 70), random.randint(80, 130), random.randint(30, 70))
        x0 = random.randint(-20, 160)
        y0 = random.randint(-20, 160)
        draw.ellipse((x0, y0, x0 + random.randint(60, 140), y0 + random.randint(60, 140)), fill=color)

    # Apple body (red / green / yellow variants)
    variant = random.choice(["red", "green", "yellow"])
    if variant == "red":
        body = (random.randint(170, 220), random.randint(20, 55), random.randint(20, 50))
        highlight = (255, random.randint(90, 140), random.randint(90, 130))
    elif variant == "green":
        body = (random.randint(60, 110), random.randint(140, 190), random.randint(40, 80))
        highlight = (random.randint(140, 190), 230, random.randint(110, 150))
    else:
        body = (random.randint(210, 240), random.randint(170, 210), random.randint(40, 80))
        highlight = (255, 240, random.randint(120, 170))

    cx, cy = random.randint(100, 124), random.randint(105, 125)
    rx, ry = random.randint(55, 70), random.randint(58, 72)
    draw.ellipse((cx - rx, cy - ry, cx + rx, cy + ry), fill=body)
    draw.ellipse((cx - rx // 2, cy - ry // 2, cx + rx // 5, cy + ry // 5), fill=highlight)

    # Stem + leaf
    stem = (90, 55, 25)
    draw.rectangle((cx - 3, cy - ry - 18, cx + 3, cy - ry + 4), fill=stem)
    leaf = (random.randint(40, 90), random.randint(140, 190), random.randint(40, 80))
    draw.ellipse((cx + 2, cy - ry - 22, cx + 28, cy - ry - 4), fill=leaf)

    img = ImageEnhance.Contrast(img).enhance(random.uniform(0.95, 1.2))
    img = ImageEnhance.Color(img).enhance(random.uniform(0.95, 1.2))
    if random.random() > 0.5:
        img = img.filter(ImageFilter.SMOOTH)
    return img


def generate_apples(count=30):
    APPLE_DIR.mkdir(parents=True, exist_ok=True)
    # Keep original real photos; add generated variety
    existing = {p.name for p in APPLE_DIR.glob("*.jpg")}
    saved = 0
    index = 0
    while saved < count:
        name = f"apple_synth_{index:03d}.jpg"
        index += 1
        if name in existing:
            continue
        _draw_apple(f"apple-{index}-{random.random()}").save(APPLE_DIR / name, quality=92)
        saved += 1
    print(f"Generated {saved} synthetic apple images in {APPLE_DIR}")


if __name__ == "__main__":
    generate_apples(30)
