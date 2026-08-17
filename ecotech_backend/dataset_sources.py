"""External dataset paths and class maps for Eco Tech image classifier training.

Layouts under ecotech_backend/data/datasets/:
  food-101/images/<class_slug>/*.jpg
  fruits-360/Training/<FruitName>/*
  UECFOOD256/<id>/* + category.txt
"""

from __future__ import annotations

import re
import shutil
from pathlib import Path

DATASETS_DIR = Path(__file__).resolve().parent / "data" / "datasets"
ALLOWED_EXT = {".bmp", ".gif", ".jpeg", ".jpg", ".png", ".webp"}

# Food-101 slug -> Eco Tech food_name (expanded; nearly all useful classes mapped)
FOOD101_CLASS_MAP = {
    "apple_pie": "Apple",
    "baby_back_ribs": "Pork",
    "baklava": "Honey",
    "beef_carpaccio": "Beef",
    "beef_tartare": "Beef",
    "beet_salad": "Lettuce",
    "beignets": "Pancake",
    "bibimbap": "Rice",
    "bread_pudding": "Bread",
    "breakfast_burrito": "Eggs",
    "bruschetta": "Tomato",
    "caesar_salad": "Salad",
    "cannoli": "Cheese",
    "caprese_salad": "Salad",
    "carrot_cake": "Carrot",
    "ceviche": "Tuna",
    "cheese_plate": "Cheese",
    "cheesecake": "Cheese",
    "chicken_curry": "Curry",
    "chicken_quesadilla": "Chicken",
    "chicken_wings": "Chicken",
    "chocolate_cake": "Chocolate",
    "chocolate_mousse": "Chocolate",
    "churros": "Pancake",
    "clam_chowder": "Soup",
    "club_sandwich": "Sandwich",
    "crab_cakes": "Crab",
    "creme_brulee": "Eggs",
    "croque_madame": "Sandwich",
    "cup_cakes": "Chocolate",
    "deviled_eggs": "Eggs",
    "donuts": "Pancake",
    "dumplings": "Dumpling",
    "edamame": "Beans",
    "eggs_benedict": "Eggs",
    "escargots": "Soup",
    "falafel": "Beans",
    "filet_mignon": "Beef",
    "fish_and_chips": "Fries",
    "foie_gras": "Duck",
    "french_fries": "Fries",
    "french_onion_soup": "Soup",
    "french_toast": "Bread",
    "fried_calamari": "Squid",
    "fried_rice": "Rice",
    "frozen_yogurt": "Yogurt",
    "garlic_bread": "Garlic",
    "gnocchi": "Potato",
    "greek_salad": "Salad",
    "grilled_cheese_sandwich": "Sandwich",
    "grilled_salmon": "Salmon",
    "guacamole": "Avocado",
    "gyoza": "Dumpling",
    "hamburger": "Burger",
    "hot_and_sour_soup": "Soup",
    "hot_dog": "Sausage",
    "huevos_rancheros": "Eggs",
    "hummus": "Beans",
    "ice_cream": "Ice Cream",
    "lasagna": "Pasta",
    "lobster_bisque": "Lobster",
    "lobster_roll_sandwich": "Lobster",
    "macaroni_and_cheese": "Pasta",
    "macarons": "Almond",
    "miso_soup": "Soup",
    "mussels": "Squid",
    "nachos": "Corn",
    "omelette": "Eggs",
    "onion_rings": "Onion",
    "oysters": "Shrimp",
    "pad_thai": "Noodles",
    "paella": "Rice",
    "pancakes": "Pancake",
    "panna_cotta": "Milk",
    "peking_duck": "Duck",
    "pho": "Noodles",
    "pizza": "Pizza",
    "pork_chop": "Pork",
    "poutine": "Potato",
    "prime_rib": "Beef",
    "pulled_pork_sandwich": "Pork",
    "ramen": "Noodles",
    "ravioli": "Pasta",
    "red_velvet_cake": "Chocolate",
    "risotto": "Rice",
    "samosa": "Potato",
    "sashimi": "Tuna",
    "scallops": "Squid",
    "seaweed_salad": "Lettuce",
    "shrimp_and_grits": "Shrimp",
    "spaghetti_bolognese": "Pasta",
    "spaghetti_carbonara": "Pasta",
    "spring_rolls": "Dumpling",
    "steak": "Beef",
    "strawberry_shortcake": "Strawberry",
    "sushi": "Rice",
    "tacos": "Corn",
    "takoyaki": "Octopus",
    "tiramisu": "Chocolate",
    "tuna_tartare": "Tuna",
    "waffles": "Pancake",
}

# Fruits-360 folder keyword -> Eco Tech food (longer keywords first)
FRUITS360_KEYWORD_MAP = [
    ("dragon fruit", "Dragon Fruit"),
    ("sweet potato", "Sweet Potato"),
    ("pomegranate", "Pomegranate"),
    ("blackberry", "Blackberry"),
    ("raspberry", "Raspberry"),
    ("cauliflower", "Cauliflower"),
    ("watermelon", "Watermelon"),
    ("pineapple", "Pineapple"),
    ("strawberry", "Strawberry"),
    ("blueberry", "Blueberry"),
    ("avocado", "Avocado"),
    ("cucumber", "Cucumber"),
    ("cabbage", "Cabbage"),
    ("mushroom", "Mushroom"),
    ("eggplant", "Eggplant"),
    ("pumpkin", "Pumpkin"),
    ("zucchini", "Zucchini"),
    ("beetroot", "Beetroot"),
    ("celery", "Celery"),
    ("pepper", "Pepper"),
    ("spinach", "Spinach"),
    ("ginger", "Ginger"),
    ("garlic", "Garlic"),
    ("radish", "Radish"),
    ("tomato", "Tomato"),
    ("potato", "Potato"),
    ("carrot", "Carrot"),
    ("onion", "Onion"),
    ("lettuce", "Lettuce"),
    ("banana", "Banana"),
    ("orange", "Orange"),
    ("lemon", "Lemon"),
    ("apple", "Apple"),
    ("mango", "Mango"),
    ("grape", "Grape"),
    ("peach", "Peach"),
    ("cherry", "Cherry"),
    ("papaya", "Papaya"),
    ("coconut", "Coconut"),
    ("kiwi", "Kiwi"),
    ("pear", "Pear"),
    ("plum", "Plum"),
    ("melon", "Melon"),
    ("guava", "Guava"),
    ("lychee", "Lychee"),
    ("chili", "Chili"),
    ("okra", "Okra"),
    ("corn", "Corn"),
    ("pea", "Peas"),
    ("walnut", "Walnut"),
    ("cashew", "Cashew"),
]

# UECFOOD-256 category keywords -> Eco Tech food (order matters)
UECFOOD_KEYWORD_MAP = [
    ("fried rice", "Rice"),
    ("rice", "Rice"),
    ("sushi", "Rice"),
    ("spaghetti", "Pasta"),
    ("pasta", "Pasta"),
    ("ramen", "Noodles"),
    ("udon", "Noodles"),
    ("soba", "Noodles"),
    ("noodle", "Noodles"),
    ("pizza", "Pizza"),
    ("pancake", "Pancake"),
    ("sandwich", "Sandwich"),
    ("bread", "Bread"),
    ("toast", "Bread"),
    ("soup", "Soup"),
    ("omelet", "Eggs"),
    ("omelette", "Eggs"),
    ("egg", "Eggs"),
    ("chicken", "Chicken"),
    ("turkey", "Turkey"),
    ("duck", "Duck"),
    ("lamb", "Lamb"),
    ("beef", "Beef"),
    ("steak", "Beef"),
    ("hamburger", "Beef"),
    ("sausage", "Sausage"),
    ("pork", "Pork"),
    ("bacon", "Pork"),
    ("salmon", "Salmon"),
    ("mackerel", "Mackerel"),
    ("tuna", "Tuna"),
    ("sashimi", "Tuna"),
    ("shrimp", "Shrimp"),
    ("prawn", "Shrimp"),
    ("tempura", "Shrimp"),
    ("crab", "Crab"),
    ("squid", "Squid"),
    ("octopus", "Squid"),
    ("salad", "Lettuce"),
    ("lettuce", "Lettuce"),
    ("spinach", "Spinach"),
    ("cabbage", "Cabbage"),
    ("tomato", "Tomato"),
    ("potato", "Potato"),
    ("carrot", "Carrot"),
    ("onion", "Onion"),
    ("garlic", "Garlic"),
    ("ginger", "Ginger"),
    ("mushroom", "Mushroom"),
    ("broccoli", "Broccoli"),
    ("cucumber", "Cucumber"),
    ("eggplant", "Eggplant"),
    ("pumpkin", "Pumpkin"),
    ("pepper", "Pepper"),
    ("radish", "Radish"),
    ("corn", "Corn"),
    ("pea", "Peas"),
    ("bean", "Beans"),
    ("tofu", "Tofu"),
    ("cheese", "Cheese"),
    ("yogurt", "Yogurt"),
    ("butter", "Butter"),
    ("ice cream", "Ice Cream"),
    ("milk", "Milk"),
    ("apple", "Apple"),
    ("banana", "Banana"),
    ("orange", "Orange"),
    ("mango", "Mango"),
    ("strawberry", "Strawberry"),
    ("blueberry", "Blueberry"),
    ("watermelon", "Watermelon"),
    ("grape", "Grape"),
    ("pineapple", "Pineapple"),
    ("pear", "Pear"),
    ("peach", "Peach"),
    ("cherry", "Cherry"),
    ("papaya", "Papaya"),
    ("coconut", "Coconut"),
    ("kiwi", "Kiwi"),
    ("plum", "Plum"),
    ("melon", "Melon"),
    ("lemon", "Lemon"),
    ("avocado", "Avocado"),
    ("peanut", "Peanut"),
    ("almond", "Almond"),
    ("chocolate", "Chocolate"),
    ("honey", "Honey"),
    ("lobster", "Lobster"),
    ("octopus", "Octopus"),
    ("sardine", "Sardine"),
    ("dumpling", "Dumpling"),
    ("burger", "Burger"),
    ("fries", "Fries"),
    ("curry", "Curry"),
    ("salad", "Salad"),
    ("bacon", "Bacon"),
    ("ham", "Ham"),
    ("walnut", "Walnut"),
    ("cashew", "Cashew"),
    ("cauliflower", "Cauliflower"),
    ("celery", "Celery"),
    ("zucchini", "Zucchini"),
    ("sweet potato", "Sweet Potato"),
    ("beetroot", "Beetroot"),
    ("okra", "Okra"),
    ("chili", "Chili"),
    ("raspberry", "Raspberry"),
    ("blackberry", "Blackberry"),
    ("pomegranate", "Pomegranate"),
    ("guava", "Guava"),
    ("lychee", "Lychee"),
    ("dragon fruit", "Dragon Fruit"),
    ("mohinga", "Mohinga"),
]


def list_images(folder: Path):
    if not folder.exists():
        return []
    return sorted(
        p for p in folder.rglob("*")
        if p.is_file() and p.suffix.lower() in ALLOWED_EXT
    )


def resolve_food101_root():
    candidates = [
        DATASETS_DIR / "food-101" / "images",
        DATASETS_DIR / "food101" / "images",
        DATASETS_DIR / "Food-101" / "images",
        DATASETS_DIR / "food-101",
    ]
    for path in candidates:
        if path.exists() and any(path.iterdir()):
            if (path / "images").is_dir():
                return path / "images"
            return path
    return None


def resolve_fruits360_root():
    candidates = [
        DATASETS_DIR / "fruits-360" / "Training",
        DATASETS_DIR / "Fruits-360" / "Training",
        DATASETS_DIR / "fruits360" / "Training",
        DATASETS_DIR / "fruits-360",
        DATASETS_DIR / "Fruits-360",
    ]
    for path in candidates:
        if not path.exists():
            continue
        if path.name.lower() == "training":
            return path
        training = path / "Training"
        if training.is_dir():
            return training
        if any(p.is_dir() for p in path.iterdir()):
            return path
    return None


def resolve_uecfood_root():
    candidates = [
        DATASETS_DIR / "UECFOOD256",
        DATASETS_DIR / "UECFOOD-256",
        DATASETS_DIR / "uecfood256",
        DATASETS_DIR / "UEC-Food256",
    ]
    for path in candidates:
        if path.exists() and any(path.iterdir()):
            return path
    return None


def map_fruits360_folder(folder_name: str):
    low = folder_name.lower()
    for keyword, food in FRUITS360_KEYWORD_MAP:
        if keyword in low:
            return food
    return None


def load_uecfood_categories(root: Path):
    mapping = {}
    cat_file = root / "category.txt"
    if not cat_file.exists():
        for alt in root.glob("**/category.txt"):
            cat_file = alt
            break
    if cat_file.exists():
        for line in cat_file.read_text(encoding="utf-8", errors="ignore").splitlines():
            line = line.strip()
            if not line or line.lower().startswith("id"):
                continue
            parts = re.split(r"[\t\s]+", line, maxsplit=1)
            if len(parts) == 2 and parts[0].isdigit():
                mapping[parts[0]] = parts[1].strip()
    return mapping


def map_uecfood_name(category_name: str):
    low = (category_name or "").lower()
    for keyword, food in UECFOOD_KEYWORD_MAP:
        if keyword in low:
            return food
    return None


def _copy_all(images, dest_dir: Path, prefix: str, max_per_class: int | None):
    dest_dir.mkdir(parents=True, exist_ok=True)
    saved = 0
    for index, src in enumerate(images):
        if max_per_class is not None and saved >= max_per_class:
            break
        dest = dest_dir / f"{prefix}_{index:05d}{src.suffix.lower()}"
        if not dest.exists():
            shutil.copy2(src, dest)
        saved += 1
    return saved


def import_food101_local(staging: Path, max_per_class: int | None):
    root = resolve_food101_root()
    if root is None:
        return 0, {}
    counts = {}
    total = 0
    for class_dir in sorted(p for p in root.iterdir() if p.is_dir()):
        food = FOOD101_CLASS_MAP.get(class_dir.name)
        if not food:
            continue
        images = list_images(class_dir)
        if not images:
            continue
        already = counts.get(food, 0)
        remaining = None if max_per_class is None else max(0, max_per_class - already)
        if remaining == 0:
            continue
        n = _copy_all(images, staging / food, f"food101_{class_dir.name}", remaining)
        counts[food] = already + n
        total += n
    return total, counts


def import_food101_tfds(staging: Path, max_per_class: int | None):
    import tensorflow as tf
    import tensorflow_datasets as tfds

    staging.mkdir(parents=True, exist_ok=True)
    counts = {}
    saved = 0
    builder = tfds.builder("food101")
    builder.download_and_prepare()
    label_names = builder.info.features["label"].names

    for split_name in ("train", "validation"):
        dataset = builder.as_dataset(split=split_name, shuffle_files=False)
        for example in tfds.as_numpy(dataset):
            slug = label_names[int(example["label"])]
            food = FOOD101_CLASS_MAP.get(slug)
            if not food:
                continue
            if max_per_class is not None and counts.get(food, 0) >= max_per_class:
                continue
            image = example["image"]
            tensor = tf.constant(image)
            if tensor.shape[-1] == 1:
                tensor = tf.image.grayscale_to_rgb(tensor)
            dest_dir = staging / food
            dest_dir.mkdir(parents=True, exist_ok=True)
            idx = counts.get(food, 0)
            dest = dest_dir / f"food101_tfds_{slug}_{split_name}_{idx:05d}.jpg"
            tf.keras.utils.save_img(dest, tensor)
            counts[food] = idx + 1
            saved += 1
    return saved, counts


def import_fruits360(staging: Path, max_per_class: int | None):
    root = resolve_fruits360_root()
    if root is None:
        return 0, {}
    counts = {}
    total = 0
    for class_dir in sorted(p for p in root.iterdir() if p.is_dir()):
        food = map_fruits360_folder(class_dir.name)
        if not food:
            continue
        images = list_images(class_dir)
        if not images:
            continue
        already = counts.get(food, 0)
        remaining = None if max_per_class is None else max(0, max_per_class - already)
        if remaining == 0:
            continue
        safe = re.sub(r"[^A-Za-z0-9]+", "_", class_dir.name)
        n = _copy_all(images, staging / food, f"fruits360_{safe}", remaining)
        counts[food] = already + n
        total += n
    return total, counts


def import_uecfood256(staging: Path, max_per_class: int | None):
    root = resolve_uecfood_root()
    if root is None:
        return 0, {}
    categories = load_uecfood_categories(root)
    counts = {}
    total = 0
    for class_dir in sorted(p for p in root.iterdir() if p.is_dir() and p.name.isdigit()):
        cat_name = categories.get(class_dir.name, class_dir.name)
        food = map_uecfood_name(cat_name)
        if not food:
            continue
        images = list_images(class_dir)
        if not images:
            continue
        already = counts.get(food, 0)
        remaining = None if max_per_class is None else max(0, max_per_class - already)
        if remaining == 0:
            continue
        n = _copy_all(images, staging / food, f"uec_{class_dir.name}", remaining)
        counts[food] = already + n
        total += n
    return total, counts


def dataset_status():
    return {
        "food101_local": str(resolve_food101_root()) if resolve_food101_root() else None,
        "fruits360": str(resolve_fruits360_root()) if resolve_fruits360_root() else None,
        "uecfood256": str(resolve_uecfood_root()) if resolve_uecfood_root() else None,
        "datasets_dir": str(DATASETS_DIR),
        "mapped_food101_classes": len(FOOD101_CLASS_MAP),
        "mapped_fruits360_keywords": len(FRUITS360_KEYWORD_MAP),
        "mapped_uec_keywords": len(UECFOOD_KEYWORD_MAP),
    }
