"""Realistic accuracy evaluation for Eco Tech backend models."""

import json
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.metrics import mean_absolute_error, r2_score
from sklearn.model_selection import train_test_split

from food_constants import BASE_FOODS
from db import init_db, get_connection
from food_pipeline import resolve_food
from ml_predictor import predict_food

BASE = Path(__file__).resolve().parent
MODEL = BASE / "models"
DATA = BASE / "data" / "food_reference_dataset.csv"


def evaluate_text_ml():
    print("=== TEXT ML (RandomForest + TF-IDF) ===")
    df = pd.read_csv(DATA)
    df["text"] = (df["food_name"].astype(str) + " " + df["category"].astype(str)).str.lower()
    vec = joblib.load(MODEL / "tfidf_vectorizer.joblib")
    cal = joblib.load(MODEL / "calories_model.joblib")
    car = joblib.load(MODEL / "carbon_model.joblib")
    X = vec.transform(df["text"])

    X_train, X_test, y_cal_train, y_cal_test, y_car_train, y_car_test = train_test_split(
        X,
        df["calories_per_100g"],
        df["carbon_footprint_kgCO2e"],
        test_size=0.2,
        random_state=42,
    )
    cal_pred = cal.predict(X_test)
    car_pred = car.predict(X_test)

    print(f"  Dataset: {len(df)} synthetic rows")
    print(f"  Test R2 calories: {r2_score(y_cal_test, cal_pred):.4f}")
    print(f"  Test R2 carbon:   {r2_score(y_car_test, car_pred):.4f}")
    print(f"  Test MAE calories: {mean_absolute_error(y_cal_test, cal_pred):.1f} kcal/100g")
    print(f"  Test MAE carbon:   {mean_absolute_error(y_car_test, car_pred):.3f} kg CO2e/100g")

    print("\n  On 15 reference foods (real expected values):")
    cal_errors = []
    car_errors = []
    for name, cat, true_cal, true_car in BASE_FOODS:
        pred = predict_food(name, cat)
        cal_err = abs(pred["calories_per_100g"] - true_cal)
        car_err = abs(pred["carbon_footprint_kgCO2e"] - true_car)
        cal_errors.append(cal_err)
        car_errors.append(car_err)
        status = "good" if cal_err <= 15 and car_err <= 1.0 else "poor"
        print(f"    {name:8} true {true_cal:3}/{true_car:5} -> ML {pred['calories_per_100g']:3}/{pred['carbon_footprint_kgCO2e']:5} [{status}]")
    print(f"  Avg error on reference foods: {np.mean(cal_errors):.1f} kcal, {np.mean(car_errors):.2f} CO2e")

    print("\n  On unseen brand names (ML only, no API):")
    for name, cat in [
        ("Honey Nut Cheerios", "Grains"),
        ("Pizza Margherita", "Grains"),
        ("Dragon Fruit Smoothie", "Fruit"),
    ]:
        pred = predict_food(name, cat)
        print(f"    {name}: {pred['calories_per_100g']} kcal, {pred['carbon_footprint_kgCO2e']} CO2e")


def evaluate_cnn():
    print("\n=== IMAGE CNN (MobileNetV2) ===")
    model_path = MODEL / "food_image_classifier.keras"
    if not model_path.exists():
        print("  Model not found")
        return

    import tensorflow as tf
    from image_classifier import classify_food_image

    model = tf.keras.models.load_model(model_path)
    train_dir = BASE / "data" / "food_images"
    labels = json.loads((MODEL / "food_image_labels.json").read_text(encoding="utf-8"))
    print(f"  Classes: {len(labels)}")
    print(f"  Images: {sum(1 for _ in train_dir.rglob('*.*') if _.suffix.lower() in {'.jpg', '.jpeg', '.png'})}")

    for subset in ("training", "validation"):
        ds = tf.keras.utils.image_dataset_from_directory(
            train_dir,
            validation_split=0.2,
            subset=subset,
            seed=42,
            image_size=(224, 224),
            batch_size=32,
        )
        loss, acc = model.evaluate(ds, verbose=0)
        print(f"  {subset.capitalize()} accuracy: {acc * 100:.2f}%  (loss {loss:.3f})")

    correct = 0
    total = 0
    print("\n  One synthetic image per class:")
    for class_dir in sorted(train_dir.iterdir()):
        if not class_dir.is_dir():
            continue
        imgs = list(class_dir.glob("*.jpg")) + list(class_dir.glob("*.png"))
        if not imgs:
            continue
        pred = classify_food_image(str(imgs[0]))
        ok = pred and pred["food_name"] == class_dir.name
        correct += int(ok)
        total += 1
        print(f"    {class_dir.name:10} -> {pred['food_name'] if pred else '?'} ({pred['confidence'] if pred else 0}) {'OK' if ok else 'WRONG'}")
    print(f"  Class match rate: {correct}/{total} = {100 * correct / max(total, 1):.1f}%")


def evaluate_pipeline():
    print("\n=== FULL FOOD PIPELINE (resolve_food) ===")
    init_db()
    tests = ["Chicken", "Honey Nut Cheerios", "Gan youcount the added sugars", "xyzunknownfood123"]
    with get_connection() as conn:
        for query in tests:
            try:
                result = resolve_food(query, conn)
                print(f"  '{query[:40]}' -> {result['food_name']} ({result['source']})")
            except Exception as exc:
                print(f"  '{query[:40]}' → ERROR: {exc}")


if __name__ == "__main__":
    evaluate_text_ml()
    evaluate_cnn()
    evaluate_pipeline()
