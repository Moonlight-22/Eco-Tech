from pathlib import Path

import joblib
import pandas as pd

from config import Config

MODEL_DIR = Path(__file__).resolve().parent / "models"
CALORIES_MODEL = MODEL_DIR / "calories_model.joblib"
CARBON_MODEL = MODEL_DIR / "carbon_model.joblib"
VECTORIZER = MODEL_DIR / "tfidf_vectorizer.joblib"


def models_available():
    return all(path.exists() for path in (CALORIES_MODEL, CARBON_MODEL, VECTORIZER))


def predict_food(food_name, category="Other"):
    if not models_available():
        return _fallback_prediction(food_name, category)

    vectorizer = joblib.load(VECTORIZER)
    calories_model = joblib.load(CALORIES_MODEL)
    carbon_model = joblib.load(CARBON_MODEL)

    text = f"{food_name} {category}".strip().lower()
    features = vectorizer.transform([text])
    calories = max(10, int(round(float(calories_model.predict(features)[0]))))
    carbon = max(0.01, round(float(carbon_model.predict(features)[0]), 3))

    return {
        "food_name": food_name,
        "category": category,
        "calories_per_100g": calories,
        "carbon_footprint_kgCO2e": carbon,
        "source": "ml_model",
    }


def _fallback_prediction(food_name, category):
    defaults = {
        "Vegetables": (25, 0.3),
        "Fruit": (55, 0.5),
        "Dairy": (120, 1.5),
        "Meat": (220, 6.0),
        "Seafood": (180, 4.5),
        "Grains": (130, 1.2),
        "Other": (100, 1.0),
    }
    calories, carbon = defaults.get(category, defaults["Other"])
    return {
        "food_name": food_name,
        "category": category,
        "calories_per_100g": calories,
        "carbon_footprint_kgCO2e": carbon,
        "source": "heuristic_fallback",
    }


def load_reference_rows():
    dataset = Path(__file__).resolve().parent / "data" / "food_reference_dataset.csv"
    if not dataset.exists():
        return []
    return pd.read_csv(dataset).to_dict("records")
