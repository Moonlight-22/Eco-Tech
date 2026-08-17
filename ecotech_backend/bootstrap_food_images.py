"""Download sample food images into data/food_images/<FoodName>/ for local training.

Uses Wikimedia Commons search API (no tensorflow-datasets required).
Queries are built from food_constants.BASE_FOODS (classifier catalog classes).
"""

import json
import time
import urllib.parse
import urllib.request
from pathlib import Path

import pandas as pd

from food_constants import BASE_FOODS

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
IMAGE_DIR = DATA_DIR / "food_images"
MANIFEST_PATH = DATA_DIR / "food_image_manifest.csv"

# Optional better search phrases for Commons
QUERY_OVERRIDES = {
    "Laphet Thokel": "lahpet thoke tea leaf salad myanmar",
    "Mohinga": "mohinga myanmar fish soup",
    "Ohn No Khao Swe": "ohn no khao swe coconut noodle",
    "Kyar San": "kyar san myanmar snack",
    "Nan Gyi Thoke": "nan gyi thoke myanmar thick noodle salad",
    "Shan Noodles": "shan noodles myanmar",
    "Kyay Oh": "kyay oh myanmar noodle soup",
    "Samosa Thoke": "samosa salad myanmar",
    "Dan Bauk": "danbauk biryani myanmar",
    "Htamane": "htamane myanmar sticky rice",
    "Shwe Yin Aye": "shwe yin aye myanmar dessert",
    "Mont Lin Ma Yar": "mont lin mayar myanmar",
    "Palata": "palata paratha myanmar",
    "E Kya Kway": "e kya kway myanmar doughnut",
    "Nga Pi Yay": "ngapi yay myanmar fish paste",
    "Chicken Curry": "myanmar chicken curry",
    "Pork Curry": "myanmar pork curry",
    "Fish Curry": "myanmar fish curry",
    "Prawn Curry": "myanmar prawn curry",
    "Beef Curry": "myanmar beef curry",
    "Pe Pyote": "boiled peas myanmar pe byote",
    "Htoe Mont": "htoe mont myanmar snack",
    "Mont Kywe The": "mont kywe the myanmar",
    "Mont Lone Yay Paw": "mont lone yay paw myanmar",
    "Sanwin Makin": "sanwin makin myanmar semolina cake",
    "Thagu Pyin": "thagu pyin myanmar sago",
    "Khauk Swe Thoke": "khauk swe thoke myanmar noodle salad",
    "Htamin Thoke": "htamin thoke myanmar rice salad",
    "Let Thoke Sone": "let thoke sone myanmar",
    "Gyin Thoke": "gyin thoke ginger salad myanmar",
    "Khayan Thi Hnut": "stuffed eggplant myanmar",
    "Pone Yay Gyi": "pone ye gyi myanmar bean sauce",
    "Nga Shwe Chauk Kyaw": "dried fish fry myanmar",
    "Balachaung Kyaw": "balachaung myanmar",
    "Mont Pyar Thalet": "mont pyar thalet myanmar",
    "Mont Let Saung": "mont let saung myanmar dessert",
    "Tofu Nway": "tofu nway myanmar",
    "Tofu Kyaw": "fried tofu myanmar",
    "Tofu Thoke": "tofu salad myanmar",
    "Mala Hin": "mala hin myanmar",
    "Mee Shay": "mee shay myanmar noodles",
    "Kyar Zan Hin": "kyar zan hin vermicelli myanmar",
    "Kyar Zan Thoke": "kyar zan thoke vermicelli salad",
    "Htamin Kyaw": "fried rice myanmar htamin kyaw",
    "Bazun Hnut": "stuffed prawn myanmar",
    "Nga Baung Htoke": "nga baung htoke steamed fish myanmar",
    "Wet Thar Dote Htoe": "pork offal stew myanmar",
    "Si Htamin": "oil rice myanmar si htamin",
    "Htawbat Htamin": "butter rice myanmar",
    "Halawa": "halawa myanmar dessert",
    "Kyauk Kyaw": "kyauk kyaw myanmar jelly",
    "Fries": "french fries potato",
    "Burger": "hamburger burger food",
    "Curry": "curry dish bowl",
    "Salad": "green salad bowl",
    "Guava": "guava fruit",
}


def food_queries():
    rows = []
    for name, category, _cal, _carbon in BASE_FOODS:
        query = QUERY_OVERRIDES.get(name, f"{name.lower()} food")
        rows.append((name, category, query))
    return rows


def commons_image_urls(query, limit=25):
    params = urllib.parse.urlencode({
        "action": "query",
        "format": "json",
        "generator": "search",
        "gsrsearch": f"filetype:bitmap {query}",
        "gsrlimit": str(limit),
        "prop": "imageinfo",
        "iiprop": "url",
        "iiurlwidth": "400",
    })
    url = f"https://commons.wikimedia.org/w/api.php?{params}"
    request = urllib.request.Request(url, headers={"User-Agent": "EcoTech/1.0 (university-project)"})
    last_error = None
    for attempt in range(3):
        try:
            with urllib.request.urlopen(request, timeout=45) as response:
                payload = json.loads(response.read().decode("utf-8"))
            break
        except Exception as exc:
            last_error = exc
            time.sleep(1.5 * (attempt + 1))
    else:
        raise last_error

    pages = payload.get("query", {}).get("pages", {})
    urls = []
    for page in pages.values():
        imageinfo = page.get("imageinfo") or []
        if not imageinfo:
            continue
        thumb = imageinfo[0].get("thumburl") or imageinfo[0].get("url")
        if thumb:
            urls.append(thumb)
    return urls


def download_file(url, dest):
    request = urllib.request.Request(url, headers={"User-Agent": "EcoTech/1.0 (university-project)"})
    with urllib.request.urlopen(request, timeout=45) as response:
        dest.write_bytes(response.read())


def bootstrap(per_food=20, only_foods=None):
    IMAGE_DIR.mkdir(parents=True, exist_ok=True)
    manifest_rows = []
    only = {name.lower() for name in only_foods} if only_foods else None

    for food_name, category, query in food_queries():
        if only and food_name.lower() not in only:
            continue
        dest_dir = IMAGE_DIR / food_name
        dest_dir.mkdir(parents=True, exist_ok=True)
        existing = [
            path for path in dest_dir.iterdir()
            if path.suffix.lower() in {".jpg", ".jpeg", ".png"} and "_aug_" not in path.stem and "_synth_" not in path.stem
        ]
        if len(existing) >= per_food:
            print(f"Skip {food_name}: already has {len(existing)} real images")
            continue

        print(f"Downloading {food_name}...")
        try:
            urls = commons_image_urls(query, limit=per_food + 8)
        except Exception as exc:
            print(f"  search failed for {food_name}: {exc}")
            continue

        saved = 0
        for index, url in enumerate(urls):
            if saved >= per_food:
                break
            dest = dest_dir / f"{food_name.lower().replace(' ', '_')}_{index:03d}.jpg"
            if dest.exists():
                saved += 1
                continue
            try:
                download_file(url, dest)
                manifest_rows.append({
                    "image_path": f"food_images/{food_name}/{dest.name}",
                    "food_name": food_name,
                    "category": category,
                    "split": "train",
                })
                saved += 1
                time.sleep(0.25)
            except Exception as exc:
                print(f"  failed {url[:60]}... ({exc})")
        print(f"  saved {saved} images for {food_name}")

    if manifest_rows:
        if MANIFEST_PATH.exists():
            existing = pd.read_csv(MANIFEST_PATH)
            combined = pd.concat([existing, pd.DataFrame(manifest_rows)], ignore_index=True).drop_duplicates(subset=["image_path"])
        else:
            combined = pd.DataFrame(manifest_rows)
        combined.to_csv(MANIFEST_PATH, index=False)
        print(f"Manifest updated: {MANIFEST_PATH}")


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser()
    parser.add_argument("--per-food", type=int, default=20)
    parser.add_argument("--only", nargs="*", default=None, help="Optional food names, e.g. Apple Banana")
    args = parser.parse_args()
    bootstrap(per_food=args.per_food, only_foods=args.only)
