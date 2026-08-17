LIQUID_CATEGORIES = {"beverages", "beverage", "drinks", "drink", "liquid", "liquids"}
LIQUID_FOOD_KEYWORDS = (
    "milk", "juice", "water", "oil", "soup", "broth", "soda", "tea", "coffee",
    "wine", "beer", "yogurt drink", "smoothie", "cola", "lemonade",
)


def is_liquid(category="", food_name=""):
    category_value = (category or "").strip().lower()
    food_value = (food_name or "").strip().lower()

    if category_value in LIQUID_CATEGORIES:
        return True
    if "dairy" in category_value and any(word in food_value for word in ("milk", "yogurt", "cream")):
        return True
    return any(keyword in food_value for keyword in LIQUID_FOOD_KEYWORDS)


def default_unit_for(category="", food_name=""):
    return "L" if is_liquid(category, food_name) else "g"


def normalize_quantity_input(quantity, unit, category="", food_name=""):
    unit = (unit or default_unit_for(category, food_name)).strip().lower()
    quantity = float(quantity or 1)

    if unit in ("l", "liter", "litre", "liters", "litres"):
        return {
            "quantity": round(quantity, 3),
            "unit": "L",
            "quantity_grams": round(quantity * 1000, 1),
        }

    if unit in ("ml", "milliliter", "millilitre"):
        liters = quantity / 1000
        return {
            "quantity": round(liters, 3),
            "unit": "L",
            "quantity_grams": round(quantity, 1),
        }

    return {
        "quantity": round(quantity, 1),
        "unit": "g",
        "quantity_grams": round(quantity, 1),
    }
