"""Generate synthetic training images per food class for offline CNN training.

Only fills classes that have fewer than --min-real images.
Replace with real photos in data/food_images/<FoodName>/ for better accuracy.
"""

import argparse
import random
from pathlib import Path

from PIL import Image, ImageDraw

from food_constants import BASE_FOODS

BASE_DIR = Path(__file__).resolve().parent
IMAGE_DIR = BASE_DIR / "data" / "food_images"
ALLOWED = {".jpg", ".jpeg", ".png", ".webp"}

PALETTES = {
    "Apple": [(220, 40, 40), (180, 20, 20), (255, 120, 120)],
    "Banana": [(255, 220, 60), (240, 190, 30), (255, 245, 150)],
    "Orange": [(255, 140, 40), (240, 110, 20), (255, 180, 90)],
    "Mango": [(255, 190, 50), (230, 150, 30), (255, 220, 100)],
    "Strawberry": [(220, 30, 60), (180, 20, 40), (255, 90, 120)],
    "Watermelon": [(40, 160, 70), (220, 50, 70), (250, 250, 250)],
    "Grape": [(120, 50, 150), (90, 30, 120), (160, 90, 190)],
    "Pineapple": [(240, 200, 60), (80, 160, 50), (255, 230, 120)],
    "Pear": [(180, 210, 80), (150, 180, 50), (220, 230, 120)],
    "Lemon": [(255, 240, 80), (245, 220, 40), (255, 250, 150)],
    "Avocado": [(90, 140, 50), (60, 100, 40), (200, 210, 120)],
    "Tomato": [(230, 70, 50), (200, 50, 35), (255, 120, 90)],
    "Potato": [(210, 180, 120), (185, 150, 90), (230, 200, 150)],
    "Lettuce": [(120, 190, 90), (90, 160, 70), (160, 220, 130)],
    "Broccoli": [(50, 120, 50), (70, 150, 70), (40, 90, 40)],
    "Carrot": [(240, 120, 30), (220, 90, 20), (255, 160, 70)],
    "Cucumber": [(80, 150, 70), (60, 120, 50), (140, 190, 120)],
    "Onion": [(200, 160, 200), (170, 130, 170), (230, 200, 220)],
    "Cabbage": [(140, 190, 120), (100, 160, 90), (180, 220, 160)],
    "Mushroom": [(200, 180, 150), (160, 140, 110), (230, 210, 180)],
    "Beans": [(70, 150, 60), (50, 120, 40), (120, 190, 90)],
    "Corn": [(245, 210, 50), (230, 180, 30), (255, 235, 120)],
    "Chicken": [(240, 210, 170), (220, 180, 140), (255, 235, 200)],
    "Beef": [(140, 60, 50), (110, 40, 35), (180, 90, 80)],
    "Pork": [(220, 170, 150), (200, 140, 120), (240, 200, 180)],
    "Duck": [(150, 90, 60), (120, 70, 40), (190, 130, 90)],
    "Eggs": [(250, 240, 210), (235, 220, 180), (255, 250, 230)],
    "Tofu": [(245, 245, 235), (230, 230, 215), (255, 255, 250)],
    "Milk": [(245, 245, 250), (220, 230, 245), (255, 255, 255)],
    "Cheese": [(255, 210, 80), (245, 190, 60), (255, 230, 140)],
    "Yogurt": [(250, 250, 245), (240, 245, 250), (255, 255, 255)],
    "Butter": [(255, 230, 120), (245, 210, 90), (255, 245, 170)],
    "Rice": [(250, 245, 220), (235, 225, 190), (255, 252, 240)],
    "Bread": [(210, 160, 90), (190, 140, 70), (230, 185, 120)],
    "Pasta": [(245, 220, 150), (230, 200, 120), (255, 235, 180)],
    "Noodles": [(235, 200, 130), (220, 170, 100), (250, 230, 170)],
    "Pizza": [(220, 80, 50), (240, 200, 80), (210, 160, 90)],
    "Oats": [(210, 180, 120), (190, 150, 90), (230, 200, 150)],
    "Salmon": [(255, 150, 120), (240, 120, 90), (255, 180, 150)],
    "Shrimp": [(255, 170, 150), (245, 140, 120), (255, 200, 180)],
    "Crab": [(220, 70, 50), (190, 50, 40), (255, 120, 90)],
    "Squid": [(220, 200, 210), (180, 160, 170), (245, 230, 235)],
    "Laphet Thokel": [(40, 70, 35), (70, 50, 30), (180, 160, 80)],
}


def _count_images(folder: Path):
    if not folder.exists():
        return 0
    return sum(1 for p in folder.iterdir() if p.suffix.lower() in ALLOWED)


def _draw_food_scene(draw, food_name, palette, seed):
    random.seed(seed)
    width, height = 224, 224
    for _ in range(10):
        color = random.choice(palette)
        x0 = random.randint(0, width // 2)
        y0 = random.randint(0, height // 2)
        x1 = random.randint(x0 + 20, width)
        y1 = random.randint(y0 + 20, height)
        shape = random.choice(["ellipse", "rect"])
        if shape == "ellipse":
            draw.ellipse((x0, y0, x1, y1), fill=color)
        else:
            draw.rectangle((x0, y0, x1, y1), fill=color)
    label = food_name[:12]
    draw.rectangle((8, 8, 8 + max(40, len(label) * 8), 28), fill=(0, 0, 0))
    draw.text((12, 10), label, fill=(255, 255, 255))


def generate(per_class=30, min_existing=15, only_missing=True):
    IMAGE_DIR.mkdir(parents=True, exist_ok=True)
    foods = [name for name, *_rest in BASE_FOODS]
    created = []
    for food_name in foods:
        dest_dir = IMAGE_DIR / food_name
        dest_dir.mkdir(parents=True, exist_ok=True)
        existing = _count_images(dest_dir)
        if only_missing and existing >= min_existing:
            print(f"Skip {food_name}: already has {existing} images")
            continue
        need = per_class if existing == 0 else max(0, per_class - existing)
        if need == 0:
            continue
        palette = PALETTES.get(food_name, [(120, 120, 120), (160, 160, 160), (90, 90, 90)])
        start = existing
        for index in range(need):
            image = Image.new("RGB", (224, 224), palette[0])
            draw = ImageDraw.Draw(image)
            _draw_food_scene(draw, food_name, palette, seed=f"{food_name}-synth-{start + index}")
            image.save(dest_dir / f"{food_name.lower()}_synth_{start + index:03d}.jpg", quality=90)
        created.append((food_name, need))
        print(f"Generated {need} synthetic images for {food_name}")
    print(f"Done. Updated {len(created)} classes.")
    return created


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--per-class", type=int, default=30)
    parser.add_argument("--min-existing", type=int, default=15)
    parser.add_argument("--force-all", action="store_true", help="Also regenerate classes that already have images")
    args = parser.parse_args()
    generate(per_class=args.per_class, min_existing=args.min_existing, only_missing=not args.force_all)
