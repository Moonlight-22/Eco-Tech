"""Train the Eco Tech food image classifier.

Data sources (combined by default):
  1. Local folders:     data/food_images/<FoodName>/*   (every image)
  2. Food-101:          TFDS download OR data/datasets/food-101/images/
  3. Fruits-360:        data/datasets/fruits-360/Training/
  4. UECFOOD-256:       data/datasets/UECFOOD256/

Usage:
  # Use ALL images from every available source (recommended)
  python train_image_classifier.py --source all --max-per-class 0

  # Cap each EcoTech class (faster experiments)
  python train_image_classifier.py --source all --max-per-class 200

  # Local folders only
  python train_image_classifier.py --source local --max-per-class 0
"""

from __future__ import annotations

import argparse
import json
import shutil
from pathlib import Path

import pandas as pd

from dataset_sources import (
    FOOD101_CLASS_MAP,
    DATASETS_DIR,
    dataset_status,
    import_food101_local,
    import_food101_tfds,
    import_fruits360,
    import_uecfood256,
    list_images,
)

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
IMAGE_DIR = DATA_DIR / "food_images"
MANIFEST_PATH = DATA_DIR / "food_image_manifest.csv"
MODEL_DIR = BASE_DIR / "models"
MODEL_PATH = MODEL_DIR / "food_image_classifier.keras"
LABELS_PATH = MODEL_DIR / "food_image_labels.json"


def ensure_manifest_template():
    if MANIFEST_PATH.exists():
        return
    IMAGE_DIR.mkdir(parents=True, exist_ok=True)
    rows = [
        {"image_path": "food_images/apple/example.jpg", "food_name": "Apple", "category": "Fruit", "split": "train"},
        {"image_path": "food_images/chicken/example.jpg", "food_name": "Chicken", "category": "Meat", "split": "train"},
    ]
    pd.DataFrame(rows).to_csv(MANIFEST_PATH, index=False)


def materialize_manifest_images(target_dir):
    if not MANIFEST_PATH.exists():
        return 0
    df = pd.read_csv(MANIFEST_PATH)
    count = 0
    for _, row in df.iterrows():
        src = DATA_DIR / str(row["image_path"])
        if not src.exists():
            continue
        food_name = str(row["food_name"])
        dest_dir = target_dir / food_name
        dest_dir.mkdir(parents=True, exist_ok=True)
        dest = dest_dir / src.name
        if not dest.exists():
            shutil.copy2(src, dest)
            count += 1
    return count


def count_images(root):
    return len(list_images(root)) if root.exists() else 0


def normalize_max_per_class(value: int):
    """0 or negative => no limit (train every image)."""
    if value is None or value <= 0:
        return None
    return value


def import_local_food_images(staging: Path, max_per_class):
    """Copy EVERY image from each non-empty local class folder (BASE_FOODS only)."""
    from food_constants import all_food_names

    if not IMAGE_DIR.exists():
        return 0, {}
    allowed = set(all_food_names())
    counts = {}
    total = 0
    for class_dir in sorted(p for p in IMAGE_DIR.iterdir() if p.is_dir()):
        if class_dir.name not in allowed:
            print(f"Skipping non-catalog folder: {class_dir.name}")
            continue
        images = list_images(class_dir)
        if len(images) < 1:
            print(f"Skipping empty folder: {class_dir.name}")
            continue
        if len(images) < 5:
            print(f"Warning: {class_dir.name} has only {len(images)} images (still included).")
        dest_dir = staging / class_dir.name
        dest_dir.mkdir(parents=True, exist_ok=True)
        saved = 0
        for index, image_path in enumerate(images):
            if max_per_class is not None and saved >= max_per_class:
                break
            dest = dest_dir / f"local_{index:05d}{image_path.suffix.lower()}"
            if not dest.exists():
                shutil.copy2(image_path, dest)
            saved += 1
        counts[class_dir.name] = saved
        total += saved
    return total, counts


def load_training_dir(source: str, max_per_class):
    staging = DATA_DIR / "_train_staging"
    if staging.exists():
        shutil.rmtree(staging)
    staging.mkdir(parents=True, exist_ok=True)
    DATASETS_DIR.mkdir(parents=True, exist_ok=True)

    limit = normalize_max_per_class(max_per_class)
    limit_label = "ALL images" if limit is None else f"max {limit}/class"
    print(f"Training image budget: {limit_label}")
    print("Dataset paths:", dataset_status())

    use_external = source in ("all", "hybrid", "external", "tfds", "auto")
    use_local = source in ("all", "hybrid", "local", "auto")

    if use_external:
        # Food-101 local folder first; else TFDS
        saved, counts = import_food101_local(staging, limit)
        if saved:
            print(f"Food-101 (local): {saved} images -> {counts}")
        else:
            try:
                print("Food-101 local folder not found. Trying tensorflow_datasets (may download ~5GB)...")
                saved, counts = import_food101_tfds(staging, limit)
                print(f"Food-101 (TFDS): {saved} images -> {counts}")
            except Exception as exc:
                print(f"Food-101 unavailable ({exc}).")

        saved, counts = import_fruits360(staging, limit)
        if saved:
            print(f"Fruits-360: {saved} images -> {counts}")
        else:
            print(
                "Fruits-360 not found. Place at data/datasets/fruits-360/Training/<class>/"
            )

        saved, counts = import_uecfood256(staging, limit)
        if saved:
            print(f"UECFOOD-256: {saved} images -> {counts}")
        else:
            print(
                "UECFOOD-256 not found. Place at data/datasets/UECFOOD256/<id>/ + category.txt"
            )

    if use_local:
        # Expand sparse catalog folders so every class has enough variety.
        try:
            from augment_food_images import expand_sparse_classes
            from food_constants import all_food_names

            target = 80 if limit is None else max(40, min(limit, 80))
            expand_sparse_classes(target_per_class=target, only_foods=all_food_names())
        except Exception as exc:
            print(f"Warning: image augmentation skipped ({exc})")

        if source == "auto" and not any(staging.iterdir()):
            if count_images(IMAGE_DIR) < 10:
                print("No usable local images found. Generating synthetic training images...")
                from generate_synthetic_food_images import generate
                generate(per_class=24)

        saved, counts = import_local_food_images(staging, limit)
        print(f"Local food_images: {saved} images -> {counts}")
        materialize_manifest_images(staging)

    if not any(staging.iterdir()):
        raise RuntimeError(
            "No training images found.\n"
            "Add images under data/food_images/<FoodName>/ and/or download datasets to:\n"
            f"  {DATASETS_DIR / 'food-101' / 'images'}\n"
            f"  {DATASETS_DIR / 'fruits-360' / 'Training'}\n"
            f"  {DATASETS_DIR / 'UECFOOD256'}\n"
            "Then run: python train_image_classifier.py --source all --max-per-class 0"
        )

    # Summary
    summary = {
        p.name: len(list_images(p))
        for p in staging.iterdir() if p.is_dir()
    }
    print(f"Staging classes ({len(summary)}): {summary}")
    print(f"Total staging images: {sum(summary.values())}")
    return staging


def build_datasets(train_dir, img_size=(224, 224), batch_size=16, val_split=0.2, seed=42):
    import tensorflow as tf
    from tensorflow.keras import layers

    train_ds = tf.keras.utils.image_dataset_from_directory(
        train_dir,
        validation_split=val_split,
        subset="training",
        seed=seed,
        image_size=img_size,
        batch_size=batch_size,
    )
    val_ds = tf.keras.utils.image_dataset_from_directory(
        train_dir,
        validation_split=val_split,
        subset="validation",
        seed=seed,
        image_size=img_size,
        batch_size=batch_size,
    )

    class_names = train_ds.class_names
    autotune = tf.data.AUTOTUNE

    augmentation = tf.keras.Sequential([
        layers.RandomFlip("horizontal"),
        layers.RandomRotation(0.12),
        layers.RandomZoom(0.15),
        layers.RandomContrast(0.12),
    ])

    def augment(images, labels):
        return augmentation(images, training=True), labels

    train_ds = train_ds.map(augment, num_parallel_calls=autotune)
    # Large datasets: avoid full cache (RAM). Shuffle buffer scales a bit with size.
    train_ds = train_ds.shuffle(2048).prefetch(autotune)
    val_ds = val_ds.prefetch(autotune)
    return train_ds, val_ds, class_names


def category_for_food(food_name):
    from food_constants import BASE_FOODS

    for name, category, _cal, _carbon in BASE_FOODS:
        if name.lower() == food_name.lower():
            return category
    return "Other"


def train(epochs=12, source="all", max_per_class=0, fine_tune_epochs=6, batch_size=16):
    import tensorflow as tf
    from tensorflow import keras
    from tensorflow.keras import layers

    ensure_manifest_template()
    MODEL_DIR.mkdir(parents=True, exist_ok=True)

    if source == "auto":
        source = "all"

    train_dir = load_training_dir(source, max_per_class)
    train_ds, val_ds, class_names = build_datasets(train_dir, batch_size=batch_size)

    base = keras.applications.MobileNetV2(
        input_shape=(224, 224, 3),
        include_top=False,
        weights="imagenet",
    )
    base.trainable = False

    inputs = keras.Input(shape=(224, 224, 3))
    x = keras.applications.mobilenet_v2.preprocess_input(inputs)
    x = base(x, training=False)
    x = layers.GlobalAveragePooling2D()(x)
    x = layers.Dropout(0.3)(x)
    outputs = layers.Dense(len(class_names), activation="softmax")(x)
    model = keras.Model(inputs, outputs)
    model.compile(
        optimizer=keras.optimizers.Adam(learning_rate=1e-3),
        loss="sparse_categorical_crossentropy",
        metrics=["accuracy"],
    )

    callbacks = [
        keras.callbacks.EarlyStopping(patience=4, restore_best_weights=True, monitor="val_accuracy"),
        keras.callbacks.ReduceLROnPlateau(patience=2, factor=0.5, min_lr=1e-6),
        keras.callbacks.ModelCheckpoint(
            str(MODEL_DIR / "food_image_classifier_best.keras"),
            monitor="val_accuracy",
            save_best_only=True,
        ),
    ]
    print("Phase 1: training classifier head...")
    model.fit(train_ds, validation_data=val_ds, epochs=epochs, callbacks=callbacks)

    print("Phase 2: fine-tuning top layers...")
    base.trainable = True
    for layer in base.layers[:-40]:
        layer.trainable = False
    model.compile(
        optimizer=keras.optimizers.Adam(learning_rate=1e-5),
        loss="sparse_categorical_crossentropy",
        metrics=["accuracy"],
    )
    model.fit(train_ds, validation_data=val_ds, epochs=fine_tune_epochs, callbacks=callbacks)

    val_loss, val_accuracy = model.evaluate(val_ds, verbose=0)
    model.save(MODEL_PATH)

    labels = [
        {"food_name": name, "category": category_for_food(name)}
        for name in class_names
    ]
    LABELS_PATH.write_text(json.dumps(labels, indent=2), encoding="utf-8")

    print(f"Classes: {len(class_names)}")
    print(f"Validation accuracy: {val_accuracy:.3f}")
    print(f"Model saved to {MODEL_PATH}")
    print(f"Labels saved to {LABELS_PATH}")
    return model


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Train Eco Tech food image classifier")
    parser.add_argument("--epochs", type=int, default=12)
    parser.add_argument("--fine-tune-epochs", type=int, default=6)
    parser.add_argument(
        "--source",
        choices=["auto", "all", "local", "external", "tfds", "hybrid"],
        default="all",
        help="all/hybrid/external = Food-101 + Fruits-360 + UECFOOD-256 + local",
    )
    parser.add_argument(
        "--max-per-class",
        type=int,
        default=0,
        help="Max images per EcoTech class after merging sources. 0 = use EVERY image.",
    )
    parser.add_argument("--batch-size", type=int, default=16)
    parser.add_argument("--status", action="store_true", help="Print dataset folder status and exit")
    args = parser.parse_args()

    if args.status:
        print(json.dumps(dataset_status(), indent=2))
        raise SystemExit(0)

    train(
        epochs=args.epochs,
        source=args.source,
        max_per_class=args.max_per_class,
        fine_tune_epochs=args.fine_tune_epochs,
        batch_size=args.batch_size,
    )
