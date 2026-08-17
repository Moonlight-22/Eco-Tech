"""Hybrid OCR + CNN image query resolution (accuracy + performance tuned)."""

import re
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from image_classifier import (
    classify_food_image_hybrid,
    imagenet_food_hints,
    model_available,
)
from ocr import (
    extract_ingredients_from_ocr,
    extract_product_name_from_ocr,
    is_ocr_noise,
    is_trustworthy_food_name,
)

from food_constants import BASE_FOODS, all_food_names

FOOD_NAMES = all_food_names() + ["Laphet Thoke"]


def _base_details(ocr_text):
    return {
        "extracted_text": ocr_text,
        "ocr_query": "",
        "vision": None,
        "vision_top": [],
        "vision_available": model_available(),
        "combined_recipe": False,
    }


def _filename_food_hint(filename_hint):
    if not filename_hint:
        return None
    stem = Path(str(filename_hint)).stem.lower()
    # Strip uuid prefix like "abc123_apple"
    if "_" in stem:
        stem = stem.split("_", 1)[-1]
    tokens = set(re.findall(r"[a-z]{3,}", stem))
    # Prefer longer names first (e.g. Laphet Thoke before generic matches)
    for food in sorted(FOOD_NAMES, key=len, reverse=True):
        low = food.lower()
        parts = [p for p in re.findall(r"[a-z]{3,}", low)]
        if low in tokens or low in stem or stem.startswith(low) or stem.endswith(low):
            return "Laphet Thoke" if "laphet" in low else food
        if parts and all(p in tokens or p in stem for p in parts):
            return "Laphet Thoke" if "laphet" in low else food
    if "laphet" in stem or "lahpet" in stem:
        return "Laphet Thoke"
    return None


def _color_food_hint(image_path):
    try:
        import numpy as np
        from PIL import Image

        image = Image.open(image_path).convert("RGB").resize((96, 96))
        pixels = np.array(image, dtype=np.float32)
        red = pixels[:, :, 0]
        green = pixels[:, :, 1]
        blue = pixels[:, :, 2]

        red_mask = (red > 95) & (red > green + 18) & (red > blue + 18)
        yellow_mask = (red > 120) & (green > 90) & (blue < 90) & (red > blue + 20)
        green_mask = (green > 95) & (green > red + 12) & (green > blue + 8)
        white_mask = (red > 180) & (green > 180) & (blue > 180)

        red_ratio = float(red_mask.mean())
        yellow_ratio = float(yellow_mask.mean())
        green_ratio = float(green_mask.mean())
        white_ratio = float(white_mask.mean())

        if red_ratio > 0.12 and red_ratio >= yellow_ratio:
            return "Apple"
        if yellow_ratio > 0.15:
            return "Banana"
        if green_ratio > 0.18:
            return "Lettuce"
        if white_ratio > 0.35 and yellow_ratio < 0.08:
            return "Milk"
    except OSError:
        return None
    return None


def _category_for_hint(food_name):
    for name, category, *_rest in BASE_FOODS:
        if name.lower() == food_name.lower():
            return category
    if "laphet" in (food_name or "").lower():
        return "Other"
    return "Other"


def _apply_hints(vision, image_path, filename_hint):
    filename_match = _filename_food_hint(filename_hint)
    color_match = _color_food_hint(image_path)

    if not vision:
        hint_name = filename_match or color_match
        if not hint_name:
            return None
        return {
            "food_name": hint_name,
            "category": _category_for_hint(hint_name),
            "confidence": 0.62,
            "source": "image_hint",
        }

    source = (vision.get("source") or "").lower()
    conf = float(vision.get("confidence") or 0)

    # Strong ImageNet / hybrid agreement — only boost with matching filename
    if source in ("imagenet", "hybrid_agree", "imagenet_weak"):
        if filename_match and filename_match.lower() == vision["food_name"].lower():
            return {**vision, "confidence": min(0.97, conf + 0.15)}
        if filename_match and conf < 0.4:
            return {
                "food_name": filename_match,
                "category": _category_for_hint(filename_match),
                "confidence": 0.72,
                "source": "filename_hint",
            }
        return vision

    # Weak custom model — allow filename / color corrections
    if filename_match:
        if filename_match.lower() == vision["food_name"].lower():
            return {**vision, "confidence": min(0.97, conf + 0.2)}
        if conf < 0.75:
            return {
                "food_name": filename_match,
                "category": _category_for_hint(filename_match),
                "confidence": max(conf, 0.7),
                "source": "filename_hint",
            }

    if color_match:
        if color_match.lower() == vision["food_name"].lower():
            return {**vision, "confidence": min(0.95, conf + 0.12)}
        if conf < 0.5:
            return {
                "food_name": color_match,
                "category": _category_for_hint(color_match),
                "confidence": max(conf, 0.58),
                "source": "color_hint",
            }
    return vision


def _vision_result(image_path, details, filename_hint=""):
    # Run custom CNN + ImageNet once (shared), then merge
    custom_scores, ranked = ({}, [])
    imagenet_hints = []

    def run_custom():
        nonlocal custom_scores, ranked
        if model_available():
            from image_classifier import _custom_scores
            custom_scores, ranked = _custom_scores(image_path)

    def run_imagenet():
        nonlocal imagenet_hints
        imagenet_hints = imagenet_food_hints(image_path)

    with ThreadPoolExecutor(max_workers=2) as pool:
        futures = [pool.submit(run_custom), pool.submit(run_imagenet)]
        for future in futures:
            future.result()

    details["vision_top"] = ranked[:3]
    details["imagenet_hints"] = imagenet_hints

    vision = classify_food_image_hybrid(
        image_path,
        custom_scores=custom_scores,
        imagenet_hints=imagenet_hints,
    )
    vision = _apply_hints(vision, image_path, filename_hint)
    details["vision"] = vision
    details["vision_available"] = model_available() or bool(imagenet_hints)
    return vision, details


def resolve_query_from_image(image_path, ocr_text="", filename_hint="", detection_mode="auto"):
    """Resolve food name from image.

    detection_mode:
      - ocr: use OCR only
      - classifier: use image classifier only
      - auto: OCR first, then classifier fallback
    """
    mode = (detection_mode or "auto").strip().lower()
    if mode in ("image_classifier", "cnn", "vision"):
        mode = "classifier"
    if mode not in ("ocr", "classifier", "auto"):
        mode = "auto"

    ocr_text = (ocr_text or "").strip()
    noisy_ocr = is_ocr_noise(ocr_text)
    product_name = ""

    if mode in ("ocr", "auto") and ocr_text and not noisy_ocr:
        ingredients = extract_ingredients_from_ocr(ocr_text)
        if len(ingredients) >= 2:
            product_name = ", ".join(ingredients)
            details = _base_details(ocr_text)
            details.update({
                "ocr_query": product_name,
                "ingredients": ingredients,
                "detection_method": "ocr_recipe",
                "search_query": product_name,
                "combined_recipe": True,
                "detection_mode": mode,
            })
            return product_name, "ocr_recipe", details

        product_name = extract_product_name_from_ocr(ocr_text)
        if product_name and is_trustworthy_food_name(product_name, ocr_text):
            details = _base_details(ocr_text)
            details.update({
                "ocr_query": product_name,
                "detection_method": "ocr",
                "search_query": product_name,
                "detection_mode": mode,
            })
            return product_name, "ocr", details

    if mode == "ocr":
        details = _base_details(ocr_text)
        details.update({
            "ocr_query": product_name or "",
            "ocr_noisy": noisy_ocr,
            "detection_method": "ocr",
            "search_query": product_name or "",
            "detection_mode": mode,
        })
        return product_name or "", "ocr", details

    # classifier or auto fallback
    details = _base_details(ocr_text if mode == "auto" else "")
    details["ocr_query"] = product_name or ""
    details["ocr_noisy"] = noisy_ocr
    details["detection_mode"] = mode
    vision, details = _vision_result(image_path, details, filename_hint)

    if vision:
        food_name = vision["food_name"]
        details.update({
            "detection_method": "image_classification",
            "search_query": food_name,
        })
        return food_name, "image_classification", details

    details["detection_method"] = "image_classification" if mode == "classifier" else "ocr"
    details["search_query"] = product_name or ""
    return "", details["detection_method"], details
