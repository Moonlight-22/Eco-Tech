import re
from pathlib import Path

import pandas as pd

from open_food_facts import lookup_barcode, search_food
from ml_predictor import predict_food
from ocr import (
    extract_food_query,
    extract_ingredients_from_ocr,
    extract_product_name_from_ocr,
    extract_recipe_title,
    is_trustworthy_food_name,
)
from recipe_ingredients import (
    CATEGORY_FOR_FOOD,
    INGREDIENT_ALIASES,
    RECIPE_PORTION_GRAMS,
)
from units import default_unit_for, is_liquid, normalize_quantity_input

CSV_REFERENCE_PATH = Path(__file__).resolve().parent / "data" / "food_reference_dataset.csv"
_csv_reference_cache = None


def _tokenize(name):
    return {word for word in re.findall(r"[a-z]{3,}", (name or "").lower())}


def _names_are_related(off_name, display_name):
    off_words = _tokenize(off_name)
    display_words = _tokenize(display_name)
    if not display_words:
        return False
    if off_words & display_words:
        return True
    lowered_off = (off_name or "").lower()
    return any(word in lowered_off for word in display_words)


def _csv_words(name):
    return set(re.findall(r"[a-z]{3,}", (name or "").lower()))


def _nutrition_row(food_name, category, calories, carbon, source):
    return {
        "food_name": food_name,
        "category": category,
        "calories_per_100g": int(calories),
        "carbon_footprint_kgCO2e": float(carbon),
        "source": source,
    }


def _from_csv_fuzzy(term):
    """Match CSV rows when a core food word appears in the name (e.g. Banana -> cooked Banana 10)."""
    term = (term or "").strip()
    if not term:
        return None

    df = _load_csv_reference()
    if df.empty:
        return None

    query_words = _csv_words(term)
    if not query_words:
        return None

    scored_indices = []
    for idx, row in df.iterrows():
        row_words = _csv_words(row["food_name"])
        overlap = query_words & row_words
        if overlap:
            scored_indices.append((len(overlap), idx))
            continue
        lowered = str(row["food_name"]).lower()
        if any(word in lowered for word in query_words):
            scored_indices.append((1, idx))

    if not scored_indices:
        return None

    best_score = max(score for score, _ in scored_indices)
    indices = [idx for score, idx in scored_indices if score == best_score]
    top = df.iloc[indices]

    category = top["category"].mode().iloc[0] if not top["category"].mode().empty else top.iloc[0]["category"]
    return _nutrition_row(
        term,
        category,
        int(round(float(top["calories_per_100g"].median()))),
        float(round(float(top["carbon_footprint_kgCO2e"].median()), 3)),
        "reference_csv",
    )


def _load_csv_reference():
    global _csv_reference_cache
    if _csv_reference_cache is None:
        if CSV_REFERENCE_PATH.exists():
            _csv_reference_cache = pd.read_csv(CSV_REFERENCE_PATH)
        else:
            _csv_reference_cache = pd.DataFrame()
    return _csv_reference_cache


def _from_csv_exact(term):
    if not term:
        return None

    df = _load_csv_reference()
    if df.empty:
        return None

    match = df[df["food_name"].str.lower() == term.lower()]
    if match.empty:
        return None

    row = match.iloc[0]
    return _nutrition_row(
        row["food_name"],
        row["category"],
        row["calories_per_100g"],
        row["carbon_footprint_kgCO2e"],
        "reference_csv",
    )


def _infer_category(name, fallback="Other"):
    lowered = (name or "").lower()
    if is_liquid("", name) or "juice" in lowered or "soda" in lowered or "cola" in lowered:
        return "Beverages"
    if "pancake" in lowered or "waffle" in lowered:
        return "Grains"
    if "milk" in lowered and "shake" not in lowered:
        return "Dairy"
    titled = (name or "").strip().title()
    return CATEGORY_FOR_FOOD.get(titled, fallback)


def _finalize_nutrition(nutrition, display_name):
    """Always keep the user's food name; fix category from input keywords."""
    display = (display_name or "").strip()
    if not display:
        return nutrition

    result = dict(nutrition)
    result["food_name"] = display
    result["category"] = _infer_category(display, result.get("category") or "Other")
    return result


def _try_open_food_facts(term, display):
    seen = set()
    queries = []
    for candidate in (display, term):
        candidate = (candidate or "").strip()
        key = candidate.lower()
        if not candidate or key in seen:
            continue
        seen.add(key)
        queries.append(candidate)

    for query in queries:
        if not is_valid_off_query(query):
            continue

        api_result = search_food(query)
        if not api_result:
            continue

        label = display or term
        if not _names_are_related(api_result["food_name"], label):
            continue

        return {
            "food_name": label,
            "category": _infer_category(label, api_result.get("category")),
            "calories_per_100g": api_result["calories_per_100g"],
            "carbon_footprint_kgCO2e": api_result["carbon_footprint_kgCO2e"],
            "source": "open_food_facts",
            "off_match": api_result["food_name"],
        }

    return None


def _lookup_nutrition(term, conn=None, display_name=None, allow_off=True):
    term = (term or "").strip()
    display = (display_name or term).strip()
    if not term:
        return None

    for candidate in (term, display):
        csv_hit = _from_csv_exact(candidate)
        if csv_hit:
            return csv_hit

        csv_fuzzy = _from_csv_fuzzy(candidate)
        if csv_fuzzy:
            return csv_fuzzy

    if allow_off:
        off = _try_open_food_facts(term, display)
        if off:
            return off

    return None


def lookup_nutrition_for_name(food_name, conn=None):
    """Public helper for manual inventory calorie lookup."""
    return _lookup_nutrition(food_name, conn, display_name=food_name, allow_off=True)


def is_valid_off_query(name):
    words = re.findall(r"[A-Za-z]{3,}", name or "")
    return len(words) >= 2 or (len(words) == 1 and len(words[0]) >= 4)


def _portion_grams_for(ingredient_name):
    for alias, canonical in INGREDIENT_ALIASES.items():
        if canonical == ingredient_name:
            if alias in RECIPE_PORTION_GRAMS:
                return RECIPE_PORTION_GRAMS[alias]
    return RECIPE_PORTION_GRAMS.get(ingredient_name.lower(), 100)


def _nutrition_for_ingredient(ingredient_name, conn):
    nutrition = _lookup_nutrition(ingredient_name, conn, display_name=ingredient_name, allow_off=True)
    if nutrition:
        return nutrition
    category = _infer_category(ingredient_name, CATEGORY_FOR_FOOD.get(ingredient_name, "Other"))
    return predict_food(ingredient_name, category)


def resolve_combined_recipe(ocr_text, conn):
    """Combine multiple OCR ingredients into one item with total calories/carbon."""
    ingredients = extract_ingredients_from_ocr(ocr_text)
    if len(ingredients) < 2:
        return None

    dish_name = extract_recipe_title(ocr_text) or "Combined recipe"
    breakdown = []
    total_calories = 0.0
    total_carbon = 0.0
    total_grams = 0.0

    for ingredient in ingredients:
        nutrition = _nutrition_for_ingredient(ingredient, conn)
        grams = _portion_grams_for(ingredient)
        factor = grams / 100.0
        cal = nutrition["calories_per_100g"] * factor
        carbon = nutrition["carbon_footprint_kgCO2e"] * factor
        breakdown.append({
            "name": ingredient,
            "grams": grams,
            "calories_per_100g": nutrition["calories_per_100g"],
            "carbon_per_100g": nutrition["carbon_footprint_kgCO2e"],
            "calories": round(cal, 1),
            "carbon": round(carbon, 3),
            "source": nutrition.get("source"),
        })
        total_calories += cal
        total_carbon += carbon
        total_grams += grams

    ingredient_list = ", ".join(item["name"] for item in breakdown)
    food_name = f"{dish_name} ({ingredient_list})"

    food_data = {
        "food_name": food_name,
        "category": "Recipe",
        "calories_per_100g": int(round(total_calories / max(total_grams, 1) * 100)),
        "carbon_footprint_kgCO2e": round(total_carbon / max(total_grams, 1) * 100, 3),
        "source": "ocr_recipe_combined",
        "ingredients_breakdown": breakdown,
        "calories_total": int(round(total_calories)),
        "carbon_total": round(total_carbon, 3),
    }
    return food_data


def resolve_ocr_upload(ocr_text, conn, quantity=100, unit=None, expiry_date=None):
    """Process OCR text: recipe combo or single product. Returns food_data, payload, method, details."""
    ocr_text = (ocr_text or "").strip()
    if not ocr_text:
        raise ValueError("No text could be read from the image.")

    combined = resolve_combined_recipe(ocr_text, conn)
    if combined:
        payload = {
            "food_name": combined["food_name"],
            "category": "Recipe",
            "quantity": 1,
            "unit": "serving",
            "quantity_grams": sum(item["grams"] for item in combined["ingredients_breakdown"]),
            "calories_total": combined["calories_total"],
            "carbon_total": combined["carbon_total"],
            "carbon_kg": combined["carbon_total"],
            "expiry_date": expiry_date,
            "status": "active",
            "source": combined["source"],
        }
        details = {
            "extracted_text": ocr_text,
            "ocr_query": combined["food_name"],
            "ingredients_breakdown": combined["ingredients_breakdown"],
            "combined_recipe": True,
        }
        return combined, payload, "ocr_recipe", details

    product_name = extract_product_name_from_ocr(ocr_text)
    if not product_name or not is_trustworthy_food_name(product_name, ocr_text):
        raise ValueError(
            "Could not read a clear food name from the image. "
            "Try a clearer photo of the product name or ingredient list."
        )

    nutrition = _lookup_nutrition(product_name, conn, display_name=product_name, allow_off=True)
    if not nutrition:
        raise ValueError(
            f"No nutrition data found for '{product_name}' in the local CSV or Open Food Facts."
        )

    nutrition = _finalize_nutrition(nutrition, product_name)
    nutrition["source"] = nutrition.get("source", "ocr_text")

    payload = build_inventory_payload(nutrition, quantity, unit, expiry_date)
    details = {
        "extracted_text": ocr_text,
        "ocr_query": product_name,
        "combined_recipe": False,
    }
    return nutrition, payload, "ocr", details


def resolve_food(query, conn=None, *, from_ocr=False, display_name=None):
    raw_query = (query or "").strip()
    if not raw_query:
        raise ValueError("Food name or OCR text is required")

    display = (display_name or raw_query).strip()

    if from_ocr:
        nutrition = _lookup_nutrition(display, conn, display_name=display, allow_off=True)
        if not nutrition:
            raise ValueError(
                f"No nutrition data found for '{display}' in the local CSV or Open Food Facts."
            )
        nutrition = _finalize_nutrition(nutrition, display)
        nutrition["source"] = nutrition.get("source", "ocr_text")
        return nutrition

    nutrition = _lookup_nutrition(raw_query, conn, display_name=display, allow_off=True)
    if not nutrition:
        raise ValueError(
            f"No nutrition data found for '{display}' in the local CSV or Open Food Facts."
        )

    return _finalize_nutrition(nutrition, display)


def resolve_barcode(code, conn=None, quantity=250, unit=None, expiry_date=None):
    """Decode barcode text → product name → local CSV then OFF nutrition search."""
    raw = re.sub(r"\D", "", str(code or "").strip())
    if len(raw) < 8:
        raise ValueError("Barcode looks invalid. Scan again or enter the code manually.")

    off_meta = lookup_barcode(raw)
    search_name = (off_meta or {}).get("product_name") or ""
    found_name = bool(search_name)

    if not search_name:
        search_name = f"Unknown product ({raw})"

    resolve_source = "barcode_unknown"
    food_data = None
    try:
        if found_name:
            food_data = resolve_food(search_name, conn, display_name=search_name)
            src = (food_data.get("source") or "").lower()
            if "csv" in src or src == "reference_csv":
                resolve_source = "barcode_local"
            else:
                resolve_source = "barcode_off"
    except ValueError:
        food_data = None

    if food_data:
        payload = build_inventory_payload(food_data, quantity, unit, expiry_date)
        payload["source"] = "barcode"
        payload["selected"] = True
        payload["barcode"] = raw
        payload["resolve_source"] = resolve_source
        payload["matched_from"] = search_name if found_name else raw
        return {
            "barcode": raw,
            "found": True,
            "resolve_source": resolve_source,
            "food_data": food_data,
            "item": payload,
        }

    # Unknown / unresolved — still return editable draft for checklist
    draft = {
        "food_name": search_name,
        "category": "Other",
        "quantity": quantity,
        "unit": unit or "g",
        "carbon_kg": 1.0,
        "expiry_date": expiry_date,
        "status": "active",
        "source": "barcode",
        "selected": True,
        "barcode": raw,
        "resolve_source": "barcode_unknown" if not found_name else "barcode_off",
        "matched_from": search_name if found_name else raw,
    }
    return {
        "barcode": raw,
        "found": found_name,
        "resolve_source": draft["resolve_source"],
        "food_data": None,
        "item": draft,
        "message": (
            None
            if found_name
            else "Product not found — edit the name before confirming."
        ),
    }


def build_inventory_payload(food_data, quantity=100, unit=None, expiry_date=None):
    if food_data.get("calories_total") is not None and food_data.get("carbon_total") is not None:
        return {
            "food_name": food_data["food_name"],
            "category": food_data.get("category", "Recipe"),
            "quantity": food_data.get("quantity", 1),
            "unit": food_data.get("unit", "serving"),
            "quantity_grams": food_data.get("quantity_grams", 100),
            "calories_total": int(food_data["calories_total"]),
            "carbon_total": float(food_data["carbon_total"]),
            "carbon_kg": float(food_data["carbon_total"]),
            "expiry_date": expiry_date,
            "status": "active",
            "source": food_data.get("source", "process_food"),
        }

    category = food_data["category"]
    food_name = food_data["food_name"]
    normalized = normalize_quantity_input(quantity, unit or default_unit_for(category, food_name), category, food_name)

    quantity_grams = normalized["quantity_grams"]
    calories_per_100g = int(food_data["calories_per_100g"])
    carbon_per_100g = float(food_data["carbon_footprint_kgCO2e"])
    factor = quantity_grams / 100.0

    return {
        "food_name": food_name,
        "category": category,
        "quantity": normalized["quantity"],
        "unit": normalized["unit"],
        "quantity_grams": quantity_grams,
        "calories_total": int(round(calories_per_100g * factor)),
        "carbon_total": round(carbon_per_100g * factor, 3),
        "carbon_kg": round(carbon_per_100g * factor, 3),
        "expiry_date": expiry_date,
        "status": "active",
        "source": food_data.get("source", "process_food"),
    }
