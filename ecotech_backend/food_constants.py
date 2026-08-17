"""Shared Eco Tech food catalog used by CSV, OCR, training, and classifier labels."""

# name, category, calories_per_100g, carbon_kg_per_kg (approx LCA-style factors)
# 50 common foods + 51 Myanmar/local dishes for the image classifier catalog.
BASE_FOODS = [
    # Grains / staples / meals (10)
    ("Rice", "Grains", 130, 2.7),
    ("Bread", "Grains", 265, 1.1),
    ("Pasta", "Grains", 131, 1.4),
    ("Noodles", "Grains", 138, 1.5),
    ("Pizza", "Grains", 266, 2.0),
    ("Corn", "Grains", 86, 0.6),
    ("Burger", "Grains", 295, 3.5),
    ("Fries", "Grains", 312, 1.2),
    ("Curry", "Other", 140, 1.5),
    ("Salad", "Vegetables", 35, 0.6),
    # Dairy (4)
    ("Milk", "Dairy", 42, 1.3),
    ("Cheese", "Dairy", 402, 8.5),
    ("Yogurt", "Dairy", 59, 1.8),
    ("Butter", "Dairy", 717, 11.0),
    # Protein / meat (8)
    ("Eggs", "Meat", 155, 4.8),
    ("Chicken", "Meat", 239, 6.9),
    ("Beef", "Meat", 250, 27.0),
    ("Pork", "Meat", 242, 12.0),
    ("Duck", "Meat", 337, 5.5),
    ("Lamb", "Meat", 294, 39.0),
    ("Sausage", "Meat", 301, 8.0),
    ("Tofu", "Other", 76, 1.0),
    # Seafood (5)
    ("Salmon", "Seafood", 208, 5.4),
    ("Shrimp", "Seafood", 99, 3.0),
    ("Crab", "Seafood", 97, 10.0),
    ("Squid", "Seafood", 92, 4.0),
    ("Tuna", "Seafood", 132, 4.5),
    # Fruit (12)
    ("Apple", "Fruit", 52, 0.4),
    ("Banana", "Fruit", 89, 0.7),
    ("Orange", "Fruit", 47, 0.5),
    ("Mango", "Fruit", 60, 0.9),
    ("Strawberry", "Fruit", 32, 0.9),
    ("Watermelon", "Fruit", 30, 0.5),
    ("Grape", "Fruit", 69, 0.7),
    ("Pineapple", "Fruit", 50, 0.7),
    ("Avocado", "Fruit", 160, 1.5),
    ("Papaya", "Fruit", 43, 0.6),
    ("Coconut", "Fruit", 354, 1.2),
    ("Guava", "Fruit", 68, 0.6),
    # Vegetables (10)
    ("Tomato", "Vegetables", 18, 1.4),
    ("Potato", "Vegetables", 77, 0.3),
    ("Lettuce", "Vegetables", 15, 0.6),
    ("Broccoli", "Vegetables", 34, 0.4),
    ("Carrot", "Vegetables", 41, 0.3),
    ("Cucumber", "Vegetables", 16, 0.5),
    ("Onion", "Vegetables", 40, 0.4),
    ("Cabbage", "Vegetables", 25, 0.4),
    ("Mushroom", "Vegetables", 22, 1.0),
    ("Spinach", "Vegetables", 23, 0.5),
    # Other (1)
    ("Chocolate", "Other", 546, 5.0),
    # Myanmar / local dishes (previous 4 + newly added)
    ("Laphet Thokel", "Other", 250, 0.5),
    ("Mohinga", "Other", 100, 0.8),
    ("Ohn No Khao Swe", "Other", 300, 0.7),
    ("Kyar San", "Other", 200, 0.6),
    ("Nan Gyi Thoke", "Other", 220, 0.7),
    ("Shan Noodles", "Other", 190, 0.7),
    ("Kyay Oh", "Other", 180, 0.9),
    ("Samosa Thoke", "Other", 260, 0.8),
    ("Dan Bauk", "Other", 210, 1.2),
    ("Htamane", "Other", 280, 0.6),
    ("Shwe Yin Aye", "Other", 150, 0.5),
    ("Mont Lin Ma Yar", "Other", 240, 0.6),
    ("Palata", "Other", 300, 0.7),
    ("E Kya Kway", "Other", 320, 0.6),
    ("Nga Pi Yay", "Other", 90, 1.0),
    ("Chicken Curry", "Meat", 180, 3.5),
    ("Pork Curry", "Meat", 220, 5.0),
    ("Fish Curry", "Seafood", 140, 2.5),
    ("Prawn Curry", "Seafood", 130, 3.0),
    ("Beef Curry", "Meat", 200, 12.0),
    ("Pe Pyote", "Other", 160, 0.5),
    ("Htoe Mont", "Other", 270, 0.6),
    ("Mont Kywe The", "Other", 250, 0.5),
    ("Mont Lone Yay Paw", "Other", 260, 0.5),
    ("Sanwin Makin", "Other", 310, 0.7),
    ("Thagu Pyin", "Other", 200, 0.5),
    ("Khauk Swe Thoke", "Other", 230, 0.8),
    ("Htamin Thoke", "Other", 200, 0.7),
    ("Let Thoke Sone", "Other", 180, 0.6),
    ("Gyin Thoke", "Other", 120, 0.5),
    ("Khayan Thi Hnut", "Vegetables", 90, 0.6),
    ("Pone Yay Gyi", "Other", 110, 0.8),
    ("Nga Shwe Chauk Kyaw", "Seafood", 250, 2.0),
    ("Balachaung Kyaw", "Other", 280, 1.2),
    ("Mont Pyar Thalet", "Other", 290, 0.6),
    ("Mont Let Saung", "Other", 180, 0.5),
    ("Tofu Nway", "Other", 100, 0.8),
    ("Tofu Kyaw", "Other", 180, 0.9),
    ("Tofu Thoke", "Other", 140, 0.8),
    ("Mala Hin", "Other", 170, 1.0),
    ("Mee Shay", "Other", 210, 0.8),
    ("Kyar Zan Hin", "Other", 190, 0.7),
    ("Kyar Zan Thoke", "Other", 200, 0.7),
    ("Htamin Kyaw", "Grains", 220, 1.0),
    ("Bazun Hnut", "Seafood", 150, 2.5),
    ("Nga Baung Htoke", "Seafood", 160, 2.0),
    ("Wet Thar Dote Htoe", "Meat", 280, 6.0),
    ("Si Htamin", "Grains", 200, 1.0),
    ("Htawbat Htamin", "Grains", 190, 0.9),
    ("Halawa", "Other", 350, 0.8),
    ("Kyauk Kyaw", "Other", 120, 0.4),
]

EXPECTED_FOOD_COUNT = 101
assert len(BASE_FOODS) == EXPECTED_FOOD_COUNT, f"Expected {EXPECTED_FOOD_COUNT} foods, got {len(BASE_FOODS)}"
assert len({name for name, *_ in BASE_FOODS}) == EXPECTED_FOOD_COUNT, "Duplicate food names in BASE_FOODS"

DEFAULT_STORAGE_TIP = "Store properly and check the expiry date."


def known_foods_for_ocr():
    return {
        name.lower(): (name, category, carbon, DEFAULT_STORAGE_TIP)
        for name, category, _calories, carbon in BASE_FOODS
    }


def catalog_for_api():
    return [
        {
            "name": name,
            "category": category,
            "carbon_factor": carbon,
            "storage_tip": DEFAULT_STORAGE_TIP,
        }
        for name, category, _calories, carbon in BASE_FOODS
    ]


def all_food_names():
    return [name for name, *_ in BASE_FOODS]
