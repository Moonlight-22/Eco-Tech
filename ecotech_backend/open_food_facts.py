import re

import requests

OFF_SEARCH_URL = "https://world.openfoodfacts.org/cgi/search.pl"
OFF_V2_URL = "https://world.openfoodfacts.org/api/v2/search"
OFF_PRODUCT_URL = "https://world.openfoodfacts.org/api/v2/product/{code}.json"
USER_AGENT = "EcoTech/1.0 (university-project; contact@ecotech.local)"


def lookup_barcode(code):
    """Return product name (and brand) for a barcode, or None if not found."""
    code = re.sub(r"\D", "", str(code or "").strip())
    if len(code) < 8:
        return None

    url = OFF_PRODUCT_URL.format(code=code)
    try:
        response = requests.get(url, headers=_headers(), timeout=10)
        if response.status_code != 200:
            return None
        data = response.json() or {}
    except requests.RequestException:
        return None

    if data.get("status") != 1:
        return None

    product = data.get("product") or {}
    name = (product.get("product_name") or product.get("product_name_en") or "").strip()
    brand = (product.get("brands") or "").split(",")[0].strip()
    if not name and brand:
        name = brand
    if not name:
        return None

    if brand and brand.lower() not in name.lower():
        display = f"{brand} {name}".strip()
    else:
        display = name

    return {
        "barcode": code,
        "product_name": display,
        "brand": brand or None,
        "source": "open_food_facts_barcode",
    }


def search_food(query):
    query = (query or "").strip()
    if not query:
        return None

    search_term = " ".join(query.split()[:4])

    result = _search_v1(search_term, search_term) or _search_v2(search_term, search_term)
    return result


def _headers():
    return {"User-Agent": USER_AGENT}


def _search_v1(query, original_query):
    params = {
        "search_terms": query,
        "search_simple": 1,
        "action": "process",
        "json": 1,
        "page_size": 5,
        "fields": "product_name,categories_tags,energy-kcal_100g,co2_total_100g",
    }

    try:
        response = requests.get(OFF_SEARCH_URL, params=params, headers=_headers(), timeout=10)
        if response.status_code != 200:
            return None
        products = response.json().get("products") or []
    except requests.RequestException:
        return None

    return _pick_product(products, original_query)


def _search_v2(query, original_query):
    params = {
        "search_terms": query,
        "page_size": 5,
        "fields": "product_name,categories_tags,nutriments",
    }

    try:
        response = requests.get(OFF_V2_URL, params=params, headers=_headers(), timeout=10)
        if response.status_code != 200:
            return None
        products = response.json().get("products") or []
    except requests.RequestException:
        return None

    normalized = []
    for product in products:
        nutriments = product.get("nutriments") or {}
        normalized.append({
            "product_name": product.get("product_name"),
            "categories_tags": product.get("categories_tags") or [],
            "energy-kcal_100g": nutriments.get("energy-kcal_100g"),
            "co2_total_100g": nutriments.get("co2_total_100g"),
        })
    return _pick_product(normalized, original_query)


def _name_match_score(product_name, query):
    product_words = {word for word in re.findall(r"[a-z]{3,}", (product_name or "").lower())}
    query_words = {word for word in re.findall(r"[a-z]{3,}", (query or "").lower())}
    if not query_words:
        return 0
    overlap = len(product_words & query_words)
    if overlap:
        return overlap
    lowered = (product_name or "").lower()
    return 1 if any(word in lowered for word in query_words) else 0


def _pick_product(products, query=""):
    best = None
    best_score = 0

    for product in products:
        name = (product.get("product_name") or "").strip()
        if not name:
            continue

        calories = product.get("energy-kcal_100g")
        if calories is None:
            continue

        score = _name_match_score(name, query)
        if score > best_score:
            best_score = score
            best = product

    if not best:
        return None

    category = _normalize_category(best.get("categories_tags") or [])
    carbon = best.get("co2_total_100g")
    if carbon is None:
        carbon = _estimate_carbon(category, float(best.get("energy-kcal_100g")))

    return {
        "food_name": (best.get("product_name") or "").strip(),
        "category": category,
        "calories_per_100g": int(round(float(best.get("energy-kcal_100g")))),
        "carbon_footprint_kgCO2e": round(float(carbon), 3),
        "source": "open_food_facts",
    }


def _normalize_category(tags):
    joined = " ".join(tags).lower()
    mapping = {
        "vegetable": "Vegetables",
        "fruit": "Fruit",
        "dairy": "Dairy",
        "beverage": "Beverages",
        "drink": "Beverages",
        "meat": "Meat",
        "seafood": "Seafood",
        "fish": "Seafood",
        "grain": "Grains",
        "cereal": "Grains",
        "bread": "Grains",
    }
    for key, label in mapping.items():
        if key in joined:
            return label
    return "Other"


def _estimate_carbon(category, calories):
    factors = {
        "Meat": 0.05,
        "Seafood": 0.04,
        "Dairy": 0.025,
        "Beverages": 0.01,
        "Grains": 0.012,
        "Vegetables": 0.008,
        "Fruit": 0.009,
        "Other": 0.015,
    }
    return round((calories / 100) * factors.get(category, 0.015), 3)
