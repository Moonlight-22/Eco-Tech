"""Generate the ML training dataset and train Scikit-Learn models."""

from pathlib import Path
import random

import joblib
import pandas as pd
from sklearn.ensemble import RandomForestRegressor
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.model_selection import train_test_split

from food_constants import BASE_FOODS

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
MODEL_DIR = BASE_DIR / "models"

DESCRIPTORS = [
    "fresh", "organic", "whole", "lean", "smoked", "grilled", "raw", "frozen",
    "cooked", "steamed", "roasted", "low fat", "full fat", "wild", "farm",
]


def generate_dataset(rows=3000):
    records = []
    random.seed(42)
    for index in range(rows):
        name, category, calories, carbon = random.choice(BASE_FOODS)
        descriptor = random.choice(DESCRIPTORS)
        variant = f"{descriptor} {name} {index % 17}"
        calorie_noise = random.uniform(0.85, 1.15)
        carbon_noise = random.uniform(0.8, 1.2)
        records.append({
            "food_name": variant.strip(),
            "category": category,
            "calories_per_100g": max(10, int(round(calories * calorie_noise))),
            "carbon_footprint_kgCO2e": round(max(0.05, carbon * carbon_noise), 3),
        })
    return pd.DataFrame(records)


def train():
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    MODEL_DIR.mkdir(parents=True, exist_ok=True)

    dataset_path = DATA_DIR / "food_reference_dataset.csv"
    if not dataset_path.exists():
        generate_dataset().to_csv(dataset_path, index=False)

    df = pd.read_csv(dataset_path)
    df["text"] = (df["food_name"].astype(str) + " " + df["category"].astype(str)).str.lower()

    vectorizer = TfidfVectorizer(max_features=5000, ngram_range=(1, 2))
    features = vectorizer.fit_transform(df["text"])

    x_train, x_test, y_cal_train, y_cal_test = train_test_split(
        features, df["calories_per_100g"], test_size=0.2, random_state=42
    )
    _, _, y_car_train, y_car_test = train_test_split(
        features, df["carbon_footprint_kgCO2e"], test_size=0.2, random_state=42
    )

    calories_model = RandomForestRegressor(n_estimators=120, random_state=42)
    carbon_model = RandomForestRegressor(n_estimators=120, random_state=42)
    calories_model.fit(x_train, y_cal_train)
    carbon_model.fit(x_train, y_car_train)

    joblib.dump(vectorizer, MODEL_DIR / "tfidf_vectorizer.joblib")
    joblib.dump(calories_model, MODEL_DIR / "calories_model.joblib")
    joblib.dump(carbon_model, MODEL_DIR / "carbon_model.joblib")

    cal_score = calories_model.score(x_test, y_cal_test)
    car_score = carbon_model.score(x_test, y_car_test)
    print(f"Dataset rows: {len(df)}")
    print(f"Calories model R²: {cal_score:.3f}")
    print(f"Carbon model R²: {car_score:.3f}")
    print(f"Models saved to {MODEL_DIR}")


if __name__ == "__main__":
    train()
