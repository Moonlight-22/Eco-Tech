import json
from pathlib import Path

import numpy as np
from PIL import Image, ImageEnhance, ImageOps

MODEL_PATH = Path(__file__).resolve().parent / "models" / "food_image_classifier.keras"
LABELS_PATH = Path(__file__).resolve().parent / "models" / "food_image_labels.json"
IMG_SIZE = (224, 224)

_model = None
_labels = None
_imagenet_model = None

# ImageNet label keywords -> EcoTech food class (order matters for first match)
IMAGENET_FOOD_KEYWORDS = {
    "Apple": ["granny_smith", "pomegranate", "apple"],
    "Banana": ["banana"],
    "Orange": ["orange"],
    "Pineapple": ["pineapple"],
    "Strawberry": ["strawberry"],
    "Grape": ["fig", "grape"],
    "Mango": ["fig"],  # weak; custom model preferred
    "Watermelon": ["cucumber"],  # weak visual cousin; custom preferred
    "Avocado": ["custard_apple", "fig"],
    "Tomato": ["tomato"],
    "Potato": ["mashed_potato", "potato"],
    "Carrot": ["cucumber"],
    "Cucumber": ["cucumber"],
    "Onion": ["head_cabbage"],
    "Cabbage": ["head_cabbage", "cabbage"],
    "Broccoli": ["broccoli"],
    "Mushroom": ["mushroom", "agaric"],
    "Lettuce": ["head_cabbage", "cabbage"],
    "Spinach": ["head_cabbage", "cabbage"],
    "Corn": ["ear", "corn"],
    "Bread": ["french_loaf", "bagel", "pretzel", "bakery"],
    "Pizza": ["pizza"],
    "Pasta": ["carbonara", "spaghetti", "ravioli", "lasagna", "macaroni"],
    "Noodles": ["carbonara", "consomme"],
    "Rice": ["fried_rice", "rice"],
    "Cheese": ["cheeseburger", "cheese"],
    "Milk": ["eggnog", "milk_can", "milk"],
    "Yogurt": ["ice_cream", "trifle"],
    "Butter": ["dough"],
    "Eggs": ["fried_egg", "omelette", "egg"],
    "Chicken": ["fried_chicken", "roast_chicken", "chicken_wing", "chicken"],
    "Beef": ["cheeseburger", "hotdog", "hamburger", "steak", "meat_loaf", "pot_roast"],
    "Burger": ["cheeseburger", "hamburger"],
    "Pork": ["hotdog", "ham"],
    "Duck": ["drake", "goose"],
    "Salmon": ["salmon"],
    "Shrimp": ["shrimp", "crayfish"],
    "Crab": ["king_crab", "crab"],
    "Squid": ["chambered_nautilus"],
    "Tuna": ["sturgeon"],
    "Fries": ["french_fries"],
    "Tofu": ["dough"],
    "Chocolate": ["chocolate_sauce", "ice_cream"],
    "Sausage": ["hotdog"],
    "Lamb": ["meat_loaf", "pot_roast"],
    "Papaya": ["fig"],
    "Coconut": ["coconut"],
    "Guava": ["fig"],
    "Salad": ["head_cabbage", "cabbage"],
}

CUSTOM_MIN_CONF = 0.62
CUSTOM_MIN_MARGIN = 0.18
IMAGENET_MIN_CONF = 0.12
IMAGENET_CONFLICT_MIN_CONF = 0.20
IMAGENET_GRAIN_MIN_CONF = 0.25

FOOD_FAMILY = {
    "Apple": "fruit", "Banana": "fruit", "Orange": "fruit",
    "Mango": "fruit", "Strawberry": "fruit", "Watermelon": "fruit", "Grape": "fruit",
    "Pineapple": "fruit", "Avocado": "fruit", "Papaya": "fruit", "Coconut": "fruit",
    "Guava": "fruit",
    "Tomato": "veg", "Potato": "veg", "Lettuce": "veg", "Broccoli": "veg",
    "Carrot": "veg", "Cucumber": "veg", "Onion": "veg", "Cabbage": "veg",
    "Mushroom": "veg", "Corn": "veg", "Spinach": "veg", "Salad": "veg",
    "Khayan Thi Hnut": "veg",
    "Bread": "grain", "Pasta": "grain", "Rice": "grain", "Noodles": "grain",
    "Pizza": "grain", "Burger": "grain", "Fries": "grain",
    "Htamin Kyaw": "grain", "Si Htamin": "grain", "Htawbat Htamin": "grain",
    "Cheese": "dairy", "Milk": "dairy", "Yogurt": "dairy", "Butter": "dairy",
    "Eggs": "meat", "Chicken": "meat", "Beef": "meat", "Pork": "meat", "Duck": "meat",
    "Lamb": "meat", "Sausage": "meat",
    "Chicken Curry": "meat", "Pork Curry": "meat", "Beef Curry": "meat",
    "Wet Thar Dote Htoe": "meat",
    "Salmon": "seafood", "Shrimp": "seafood", "Crab": "seafood", "Squid": "seafood",
    "Tuna": "seafood",
    "Fish Curry": "seafood", "Prawn Curry": "seafood", "Nga Shwe Chauk Kyaw": "seafood",
    "Bazun Hnut": "seafood", "Nga Baung Htoke": "seafood",
    "Tofu": "other", "Chocolate": "other", "Curry": "other",
    "Laphet Thokel": "other", "Mohinga": "other",
    "Ohn No Khao Swe": "other", "Kyar San": "other",
    "Nan Gyi Thoke": "other", "Shan Noodles": "other", "Kyay Oh": "other",
    "Samosa Thoke": "other", "Dan Bauk": "other", "Htamane": "other",
    "Shwe Yin Aye": "other", "Mont Lin Ma Yar": "other", "Palata": "other",
    "E Kya Kway": "other", "Nga Pi Yay": "other", "Pe Pyote": "other",
    "Htoe Mont": "other", "Mont Kywe The": "other", "Mont Lone Yay Paw": "other",
    "Sanwin Makin": "other", "Thagu Pyin": "other", "Khauk Swe Thoke": "other",
    "Htamin Thoke": "other", "Let Thoke Sone": "other", "Gyin Thoke": "other",
    "Pone Yay Gyi": "other", "Balachaung Kyaw": "other", "Mont Pyar Thalet": "other",
    "Mont Let Saung": "other", "Tofu Nway": "other", "Tofu Kyaw": "other",
    "Tofu Thoke": "other", "Mala Hin": "other", "Mee Shay": "other",
    "Kyar Zan Hin": "other", "Kyar Zan Thoke": "other", "Halawa": "other",
    "Kyauk Kyaw": "other",
}


def model_available():
    return MODEL_PATH.exists() and LABELS_PATH.exists()


def warm_models():
    """Load models once so first upload is faster."""
    _load_assets()
    try:
        _get_imagenet_model()
    except Exception:
        pass


def _load_assets():
    global _model, _labels
    if _model is not None and _labels is not None:
        return _model, _labels
    if not model_available():
        return None, None
    import tensorflow as tf  # noqa: F401

    _model = tf.keras.models.load_model(MODEL_PATH)
    _labels = json.loads(LABELS_PATH.read_text(encoding="utf-8"))
    return _model, _labels


def _get_imagenet_model():
    global _imagenet_model
    if _imagenet_model is None:
        from tensorflow.keras.applications.mobilenet_v2 import MobileNetV2
        _imagenet_model = MobileNetV2(weights="imagenet")
    return _imagenet_model


def _category_for(food_name, labels):
    for label in labels or []:
        if label["food_name"].lower() == food_name.lower():
            return label["category"]
    try:
        from food_constants import BASE_FOODS
        for name, category, *_rest in BASE_FOODS:
            if name.lower() == food_name.lower():
                return category
    except Exception:
        pass
    return "Other"


def _load_rgb(image_path):
    return Image.open(image_path).convert("RGB").resize(IMG_SIZE, Image.Resampling.BILINEAR)


def _to_mobilenet_batch(image):
    """ImageNet MobileNetV2 expects [-1, 1] (preprocess outside the model)."""
    from tensorflow.keras.applications.mobilenet_v2 import preprocess_input

    array = np.array(image, dtype=np.float32)
    return preprocess_input(np.expand_dims(array, axis=0))


def _to_custom_batch(image):
    """Custom Keras model already includes MobileNet preprocess_input in-graph."""
    array = np.array(image, dtype=np.float32)
    return np.expand_dims(array, axis=0)


def _tta_variants(image):
    variants = [image, ImageOps.mirror(image)]
    variants.append(ImageEnhance.Brightness(image).enhance(1.1))
    variants.append(ImageEnhance.Contrast(image).enhance(1.15))
    variants.append(ImageEnhance.Color(image).enhance(1.1))
    return variants


def _custom_scores(image_path):
    model, labels = _load_assets()
    if model is None or not labels:
        return {}, []

    image = _load_rgb(image_path)
    variants = _tta_variants(image)
    batches = np.concatenate([_to_custom_batch(v) for v in variants], axis=0)
    predictions = model.predict(batches, verbose=0)
    avg = predictions.mean(axis=0)
    # Skip custom model when catalog was resized but keras weights were not retrained yet.
    if len(avg) != len(labels):
        return {}, []

    scores = {}
    ranked = []
    for index, label in enumerate(labels):
        name = label["food_name"]
        conf = float(avg[index])
        scores[name] = conf
        ranked.append({
            "food_name": name,
            "category": label["category"],
            "confidence": round(conf, 3),
        })
    ranked.sort(key=lambda item: item["confidence"], reverse=True)
    return scores, ranked


def imagenet_food_hints(image_path, limit=15):
    try:
        from tensorflow.keras.applications.mobilenet_v2 import decode_predictions
    except ImportError:
        return []

    model = _get_imagenet_model()
    image = _load_rgb(image_path)
    # Average original + mirror for stabler ImageNet food hints
    batches = np.concatenate([
        _to_mobilenet_batch(image),
        _to_mobilenet_batch(ImageOps.mirror(image)),
    ], axis=0)
    predictions = model.predict(batches, verbose=0).mean(axis=0, keepdims=True)
    decoded = decode_predictions(predictions, top=limit)[0]

    score_map = {}
    label_map = {}
    for _id, label, score in decoded:
        normalized = label.lower().replace(" ", "_")
        for food_name, keywords in IMAGENET_FOOD_KEYWORDS.items():
            if any(keyword in normalized for keyword in keywords):
                score_map[food_name] = score_map.get(food_name, 0.0) + float(score)
                label_map.setdefault(food_name, label)
                break

    hints = [
        {
            "food_name": name,
            "confidence": round(conf, 3),
            "imagenet_label": label_map[name],
        }
        for name, conf in sorted(score_map.items(), key=lambda item: item[1], reverse=True)
    ]
    return hints


def classify_food_image(image_path, min_confidence=0.0):
    result = classify_food_image_hybrid(image_path)
    if not result:
        return None
    if result["confidence"] < min_confidence:
        return None
    return result


def _imagenet_usable(hint):
    """Require higher confidence for grain dishes; carbonara often false-matches salads."""
    if not hint:
        return False
    conf = hint["confidence"]
    family = FOOD_FAMILY.get(hint["food_name"])
    if family == "grain":
        return conf >= IMAGENET_GRAIN_MIN_CONF
    return conf >= IMAGENET_MIN_CONF


def classify_food_image_hybrid(image_path, custom_scores=None, imagenet_hints=None):
    """Blend custom food model with ImageNet hints; never let weak ImageNet override."""
    model, labels = _load_assets()
    if custom_scores is None:
        custom_scores, _ranked = _custom_scores(image_path) if model is not None else ({}, [])
    if imagenet_hints is None:
        imagenet_hints = imagenet_food_hints(image_path)

    if not custom_scores and not imagenet_hints:
        return None

    custom_ranked = sorted(custom_scores.items(), key=lambda item: item[1], reverse=True) if custom_scores else []
    custom_top = custom_ranked[0] if custom_ranked else (None, 0.0)
    custom_second = custom_ranked[1][1] if len(custom_ranked) > 1 else 0.0
    custom_name, custom_conf = custom_top
    custom_margin = custom_conf - custom_second
    custom_reliable = (
        custom_name is not None
        and custom_conf >= CUSTOM_MIN_CONF
        and custom_margin >= CUSTOM_MIN_MARGIN
    )

    imagenet_top = imagenet_hints[0] if imagenet_hints else None
    imagenet_strong = _imagenet_usable(imagenet_top)

    def result(name, confidence, source):
        return {
            "food_name": name,
            "category": _category_for(name, labels),
            "confidence": round(confidence, 3),
            "source": source,
            "custom_top": custom_name,
            "custom_confidence": round(custom_conf, 3) if custom_name else 0.0,
        }

    # 1) Agree
    if imagenet_strong and custom_name and imagenet_top["food_name"] == custom_name:
        return result(
            custom_name,
            min(0.98, 0.55 * custom_conf + 0.7 * imagenet_top["confidence"] + 0.2),
            "hybrid_agree",
        )

    # 2) Strong category-family conflict (e.g. clear fruit vs custom meat) → ImageNet
    if imagenet_top and custom_name:
        family_img = FOOD_FAMILY.get(imagenet_top["food_name"])
        family_custom = FOOD_FAMILY.get(custom_name)
        conflict = family_img and family_custom and family_img != family_custom
        conflict_floor = (
            IMAGENET_GRAIN_MIN_CONF if family_img == "grain" else IMAGENET_CONFLICT_MIN_CONF
        )
        if conflict and imagenet_top["confidence"] >= conflict_floor:
            return result(
                imagenet_top["food_name"],
                min(0.95, max(0.55, imagenet_top["confidence"] * 2.5)),
                "imagenet_conflict",
            )

    # 3) Reliable custom wins over weak / disagreeing ImageNet
    if custom_reliable:
        return result(custom_name, custom_conf, "image_classifier")

    # 4) Strong ImageNet when custom is unreliable
    if imagenet_strong:
        return result(
            imagenet_top["food_name"],
            min(0.95, max(0.5, imagenet_top["confidence"] * 2.2)),
            "imagenet",
        )

    # 5) Weak custom / weak ImageNet fallbacks
    if custom_name and custom_conf >= 0.25:
        return result(custom_name, custom_conf, "image_classifier_weak")

    if imagenet_top and imagenet_top["confidence"] >= 0.08:
        return result(
            imagenet_top["food_name"],
            max(0.4, imagenet_top["confidence"]),
            "imagenet_weak",
        )

    if custom_name:
        return result(custom_name, custom_conf, "image_classifier_weak")

    return None


def top_predictions(image_path, limit=3, ranked=None):
    if ranked is not None:
        return ranked[:limit]
    _scores, ranked = _custom_scores(image_path)
    return ranked[:limit]
