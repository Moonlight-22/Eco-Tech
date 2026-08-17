"""Split food images 70/20/10 and evaluate classifier accuracy.

Splits (per class, seeded):
  - train   70%  — used only for reporting train accuracy (optional)
  - prepare 20%  — validation / prepare-test set
  - unseen  10%  — hold-out unseen test (never used for training decisions in this script)

Usage:
  python accuracy_split_eval.py
  python accuracy_split_eval.py --min-images 10
  python accuracy_split_eval.py --write-report
"""

from __future__ import annotations

import argparse
import json
import random
import shutil
from collections import defaultdict
from datetime import datetime
from pathlib import Path

import numpy as np
from PIL import Image

BASE_DIR = Path(__file__).resolve().parent
IMAGE_DIR = BASE_DIR / "data" / "food_images"
SPLIT_DIR = BASE_DIR / "data" / "_accuracy_splits"
MODEL_DIR = BASE_DIR / "models"
MODEL_CANDIDATES = [
    MODEL_DIR / "food_image_classifier_best.keras",
    MODEL_DIR / "food_image_classifier.keras",
]
LABELS_PATH = MODEL_DIR / "food_image_labels.json"
REPORT_JSON = BASE_DIR / "data" / "accuracy_split_results.json"
ALLOWED = {".jpg", ".jpeg", ".png", ".webp", ".bmp"}
IMG_SIZE = (224, 224)


def list_images(folder: Path, exclude_synth=False, exclude_aug=False):
    if not folder.exists():
        return []
    out = []
    for p in folder.iterdir():
        if not p.is_file() or p.suffix.lower() not in ALLOWED:
            continue
        stem = p.stem
        if exclude_synth and "_synth_" in stem:
            continue
        if exclude_aug and "_aug_" in stem:
            continue
        out.append(p)
    return sorted(out)


def local_food_names():
    from food_constants import BASE_FOODS

    return [name for name, *_ in BASE_FOODS[50:]]


def common_food_names():
    from food_constants import BASE_FOODS

    return [name for name, *_ in BASE_FOODS[:50]]


def choose_image_pool(folder: Path, min_images: int):
    """Prefer real photos, then any non-augmented, then all images."""
    real = list_images(folder, exclude_synth=True, exclude_aug=True)
    if len(real) >= min_images:
        return real, "real"
    non_aug = list_images(folder, exclude_synth=False, exclude_aug=True)
    if len(non_aug) >= min_images:
        return non_aug, "non_aug"
    all_imgs = list_images(folder)
    if len(all_imgs) >= min_images:
        return all_imgs, "all"
    return all_imgs, "insufficient"


def split_paths(paths, seed=42):
    paths = list(paths)
    random.Random(seed).shuffle(paths)
    n = len(paths)
    if n < 3:
        if n == 0:
            return [], [], []
        if n == 1:
            return paths, [], []
        return [paths[0]], [paths[1]], []
    n_train = max(1, int(round(n * 0.70)))
    n_prep = max(1, int(round(n * 0.20)))
    if n_train + n_prep >= n:
        n_prep = max(1, n - n_train - 1) if n > n_train else 0
    n_unseen = n - n_train - n_prep
    if n_unseen < 1 and n >= 3:
        n_unseen = 1
        n_train = n - n_prep - n_unseen
    train = paths[:n_train]
    prepare = paths[n_train:n_train + n_prep]
    unseen = paths[n_train + n_prep:]
    return train, prepare, unseen


def materialize_splits(min_images=1, seed=42, only_with_images=True):
    from food_constants import all_food_names

    if SPLIT_DIR.exists():
        shutil.rmtree(SPLIT_DIR)
    for split in ("train", "prepare", "unseen"):
        (SPLIT_DIR / split).mkdir(parents=True, exist_ok=True)

    summary = []
    for name in all_food_names():
        pool, pool_kind = choose_image_pool(IMAGE_DIR / name, min_images)
        if only_with_images and len(pool) < min_images:
            continue
        train, prepare, unseen = split_paths(pool, seed=seed + (abs(hash(name)) % 10000))
        for split_name, group in (("train", train), ("prepare", prepare), ("unseen", unseen)):
            dest = SPLIT_DIR / split_name / name
            dest.mkdir(parents=True, exist_ok=True)
            for index, src in enumerate(group):
                shutil.copy2(src, dest / f"{index:04d}{src.suffix.lower()}")
        summary.append({
            "food_name": name,
            "pool_kind": pool_kind,
            "total_used": len(pool),
            "train": len(train),
            "prepare": len(prepare),
            "unseen": len(unseen),
            "is_local": name in set(local_food_names()),
        })
    return summary


def pick_model_path():
    for path in MODEL_CANDIDATES:
        if path.exists():
            return path
    return None


def load_model_and_labels(model_path):
    import tensorflow as tf

    model = tf.keras.models.load_model(model_path)
    labels = []
    if LABELS_PATH.exists():
        labels = json.loads(LABELS_PATH.read_text(encoding="utf-8"))
    # Prefer folder names from split train dir if mismatch
    out_dim = int(model.output_shape[-1])
    return model, labels, out_dim


def predict_folder(model, class_names, folder: Path):
    """Return (correct, total, confusion rows). class_names order must match model softmax."""
    correct = 0
    total = 0
    per_class = {}
    details = []
    name_to_index = {n: i for i, n in enumerate(class_names)}

    for class_dir in sorted(p for p in folder.iterdir() if p.is_dir()):
        true_name = class_dir.name
        if true_name not in name_to_index:
            continue
        imgs = list_images(class_dir)
        class_ok = 0
        class_n = 0
        for img_path in imgs:
            try:
                image = Image.open(img_path).convert("RGB").resize(IMG_SIZE)
            except OSError:
                continue
            batch = np.expand_dims(np.array(image, dtype=np.float32), axis=0)
            preds = model.predict(batch, verbose=0)[0]
            pred_idx = int(np.argmax(preds))
            pred_name = class_names[pred_idx] if pred_idx < len(class_names) else "?"
            conf = float(preds[pred_idx])
            ok = pred_name == true_name
            correct += int(ok)
            total += 1
            class_ok += int(ok)
            class_n += 1
            details.append({
                "split_folder": folder.name,
                "true": true_name,
                "pred": pred_name,
                "confidence": round(conf, 4),
                "correct": ok,
                "file": img_path.name,
            })
        if class_n:
            per_class[true_name] = {
                "correct": class_ok,
                "total": class_n,
                "accuracy": round(100.0 * class_ok / class_n, 2),
            }
    overall = round(100.0 * correct / total, 2) if total else 0.0
    return overall, correct, total, per_class, details


def resolve_class_names(model, labels, split_root: Path):
    """Align class names with model output size using labels or split folders."""
    out_dim = int(model.output_shape[-1])
    split_classes = sorted(
        p.name for p in (split_root / "prepare").iterdir() if p.is_dir()
    ) if (split_root / "prepare").exists() else []
    label_names = [x["food_name"] for x in labels] if labels else []

    if len(label_names) == out_dim:
        return label_names
    # Training used image_dataset_from_directory alphabetical class order
    if len(split_classes) == out_dim:
        return split_classes
    # Model trained on a subset: use alphabetical intersection of catalog folders with images
    from food_constants import all_food_names

    ready = []
    for name in all_food_names():
        if list_images(IMAGE_DIR / name):
            ready.append(name)
    ready_sorted = sorted(ready)
    if len(ready_sorted) == out_dim:
        return ready_sorted
    raise RuntimeError(
        f"Model output classes ({out_dim}) do not match labels ({len(label_names)}) "
        f"or split folders ({len(split_classes)}) or image folders ({len(ready_sorted)}). "
        "Retrain so labels match the model."
    )


def evaluate(min_images=5, seed=42):
    summary = materialize_splits(min_images=min_images, seed=seed)
    model_path = pick_model_path()
    if not model_path:
        raise RuntimeError("No classifier model found in models/")

    model, labels, out_dim = load_model_and_labels(model_path)
    class_names = resolve_class_names(model, labels, SPLIT_DIR)

    results = {
        "generated_at": datetime.now().isoformat(timespec="seconds"),
        "model_path": str(model_path),
        "model_output_classes": out_dim,
        "class_names_used": class_names,
        "split_ratio": {"train": 0.70, "prepare": 0.20, "unseen": 0.10},
        "min_images_per_class": min_images,
        "classes_in_split": len(summary),
        "split_summary": summary,
        "local_foods_needing_images": [],
        "metrics": {},
    }

    from food_constants import BASE_FOODS

    local = [n for n, *_ in BASE_FOODS[50:]]
    for name in local:
        count = len(list_images(IMAGE_DIR / name))
        if count == 0:
            results["local_foods_needing_images"].append(name)

    for split in ("train", "prepare", "unseen"):
        folder = SPLIT_DIR / split
        overall, correct, total, per_class, details = predict_folder(model, class_names, folder)
        results["metrics"][split] = {
            "accuracy_percent": overall,
            "correct": correct,
            "total": total,
            "per_class": per_class,
        }
        results[f"{split}_details_sample"] = details[:50]

    REPORT_JSON.write_text(json.dumps(results, indent=2), encoding="utf-8")
    return results


def print_report(results):
    print("=== Eco Tech Accuracy Split Evaluation (70 / 20 / 10) ===")
    print(f"Model: {results['model_path']}")
    print(f"Model classes: {results['model_output_classes']}")
    print(f"Classes with enough images in split: {results['classes_in_split']}")
    print(f"Local foods still needing images: {len(results['local_foods_needing_images'])}")
    for split in ("train", "prepare", "unseen"):
        m = results["metrics"][split]
        print(f"  {split:8}  {m['accuracy_percent']:6.2f}%  ({m['correct']}/{m['total']})")
    print(f"JSON saved: {REPORT_JSON}")


def write_docx(results):
    from docx import Document
    from docx.enum.text import WD_ALIGN_PARAGRAPH
    from docx.shared import Inches, Pt

    out = Path(r"c:\Final\PP\doc\2631582_AungMyatMin_Accuracy_Test_Report.docx")
    doc = Document()
    for sec in doc.sections:
        sec.top_margin = sec.bottom_margin = sec.left_margin = sec.right_margin = Inches(1)
    style = doc.styles["Normal"]
    style.font.name = "Times New Roman"
    style.font.size = Pt(12)

    def h(level, text):
        p = doc.add_heading(text, level=level)
        for r in p.runs:
            r.font.name = "Times New Roman"
        return p

    def para(text, indent=True):
        p = doc.add_paragraph(text)
        if indent:
            p.paragraph_format.first_line_indent = Inches(0.3)
        for r in p.runs:
            r.font.name = "Times New Roman"
            r.font.size = Pt(12)
        return p

    def bullet(text):
        p = doc.add_paragraph(text, style="List Bullet")
        for r in p.runs:
            r.font.name = "Times New Roman"
            r.font.size = Pt(12)

    title = doc.add_paragraph()
    title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = title.add_run("Eco Tech — Image Classification Accuracy Test Report")
    run.bold = True
    run.font.size = Pt(16)
    run.font.name = "Times New Roman"
    for line in [
        "Aung Myat Min — Student Number 2631582",
        "BSc Computer Science — University of Wolverhampton",
        f"Generated: {results['generated_at']}",
    ]:
        p = doc.add_paragraph(line)
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER

    h(1, "1. Purpose")
    para(
        "This document records the accuracy evaluation plan and measured results for the Eco Tech "
        "food image classifier. Images are split per class into 70% training reference, 20% prepare-test "
        "(validation), and 10% unseen-test (hold-out). The goal is to report honest recognition "
        "performance for classes that currently have photographs."
    )

    h(1, "2. Dataset Split Method")
    para(
        "For each food class folder under data/food_images/<FoodName>/, available images are shuffled "
        "with a fixed seed and divided as follows:"
    )
    bullet("70% — Train reference set (used to characterise training coverage).")
    bullet("20% — Prepare-test / validation set (tune and check generalisation during evaluation).")
    bullet("10% — Unseen-test set (final hold-out; not used for training decisions in this evaluation script).")
    para(
        "Where possible, non-augmented originals are preferred for splitting so the unseen set better "
        "represents real photos. Classes with fewer than the minimum image count are skipped for "
        "accuracy scoring until more photos are added."
    )
    para(
        f"Minimum images per class for this run: {results['min_images_per_class']}. "
        f"Classes included in the split: {results['classes_in_split']}."
    )

    h(1, "3. Local Foods That Still Need Images")
    para(
        f"The classifier catalogue contains 101 foods (50 common + 51 Myanmar/local). "
        f"Currently {len(results['local_foods_needing_images'])} local dishes have empty image folders "
        "and therefore cannot be included in the 70/20/10 accuracy test until photos are added."
    )
    if results["local_foods_needing_images"]:
        para("Add photos to these folders (recommended 40–100 real images each):", indent=False)
        for name in results["local_foods_needing_images"]:
            bullet(f"{name}  →  data/food_images/{name}/")
    else:
        para("All local foods currently have at least one image.")

    h(1, "4. Local Foods Already Photographed")
    local_ok = [row for row in results["split_summary"] if row.get("is_local")]
    if local_ok:
        para("Local classes included in this accuracy run:", indent=False)
        for row in local_ok:
            bullet(
                f"{row['food_name']}: used {row['total_used']} "
                f"(train {row['train']}, prepare {row['prepare']}, unseen {row['unseen']})"
            )
    else:
        para("No local classes met the minimum image threshold for this run.")

    h(1, "5. Model Under Test")
    para(f"Model file: {results['model_path']}")
    para(f"Softmax output classes: {results['model_output_classes']}")
    para(
        "If model output size does not match the number of label names, retrain after adding images "
        "so food_image_classifier.keras and food_image_labels.json stay aligned."
    )

    h(1, "6. Accuracy Results (70 / 20 / 10)")
    for split, title_s in (
        ("train", "Train reference (70%)"),
        ("prepare", "Prepare-test / validation (20%)"),
        ("unseen", "Unseen-test hold-out (10%)"),
    ):
        m = results["metrics"].get(split, {})
        para(
            f"{title_s}: {m.get('accuracy_percent', 0)}% "
            f"({m.get('correct', 0)} / {m.get('total', 0)} images)."
        )

    h(2, "6.1 Per-class prepare-test accuracy")
    prep = results["metrics"].get("prepare", {}).get("per_class", {})
    if prep:
        for name in sorted(prep.keys()):
            row = prep[name]
            bullet(f"{name}: {row['accuracy']}% ({row['correct']}/{row['total']})")
    else:
        para("No prepare-test per-class scores available (model/label mismatch or empty split).")

    h(2, "6.2 Per-class unseen-test accuracy")
    uns = results["metrics"].get("unseen", {}).get("per_class", {})
    if uns:
        for name in sorted(uns.keys()):
            row = uns[name]
            bullet(f"{name}: {row['accuracy']}% ({row['correct']}/{row['total']})")
    else:
        para("No unseen-test per-class scores available.")

    h(1, "7. Interpretation")
    para(
        "Prepare-test accuracy estimates how well the model performs on held-out images from the same "
        "collection used for development. Unseen-test accuracy is stricter for reporting final "
        "generalisation. Scores may be optimistic if many images are augmentations of the same photo; "
        "adding diverse real photographs for each local dish will improve reliability."
    )
    para(
        "Classes without images cannot claim classifier accuracy yet. Until photos are added and the "
        "model is retrained, those local foods remain available via OCR/manual name entry and nutrition "
        "lookup, but not via reliable camera classification."
    )

    h(1, "8. How to Reproduce")
    bullet("Add images under data/food_images/<FoodName>/ for every missing local food.")
    bullet("Retrain: python train_image_classifier.py --source local --max-per-class 0 --epochs 18 --fine-tune-epochs 10")
    bullet("Evaluate: python accuracy_split_eval.py --min-images 10 --write-report")
    bullet("Results JSON: data/accuracy_split_results.json")

    h(1, "9. Summary Table")
    table = doc.add_table(rows=1, cols=3)
    table.style = "Table Grid"
    hdr = table.rows[0].cells
    hdr[0].text = "Split"
    hdr[1].text = "Role"
    hdr[2].text = "Accuracy"
    rows = [
        ("Train 70%", "Coverage / reference", f"{results['metrics'].get('train', {}).get('accuracy_percent', 0)}%"),
        ("Prepare 20%", "Validation / prepare-test", f"{results['metrics'].get('prepare', {}).get('accuracy_percent', 0)}%"),
        ("Unseen 10%", "Final hold-out test", f"{results['metrics'].get('unseen', {}).get('accuracy_percent', 0)}%"),
    ]
    for a, b, c in rows:
        cells = table.add_row().cells
        cells[0].text = a
        cells[1].text = b
        cells[2].text = c

    doc.save(str(out))
    return out


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--min-images", type=int, default=5)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--write-report", action="store_true")
    parser.add_argument("--split-only", action="store_true", help="Only create folders, no model eval")
    args = parser.parse_args()

    if args.split_only:
        summary = materialize_splits(min_images=args.min_images, seed=args.seed)
        print(f"Split written to {SPLIT_DIR} for {len(summary)} classes")
        return

    try:
        results = evaluate(min_images=args.min_images, seed=args.seed)
        print_report(results)
        if args.write_report:
            path = write_docx(results)
            print("DOCX:", path)
    except Exception as exc:
        # Still write a planning document if evaluation fails (e.g. class mismatch)
        print("EVAL_ERROR:", exc)
        from food_constants import BASE_FOODS

        local = [n for n, *_ in BASE_FOODS[50:]]
        needing = [n for n in local if len(list_images(IMAGE_DIR / n)) == 0]
        summary = materialize_splits(min_images=args.min_images, seed=args.seed)
        results = {
            "generated_at": datetime.now().isoformat(timespec="seconds"),
            "model_path": str(pick_model_path() or ""),
            "model_output_classes": None,
            "class_names_used": [],
            "split_ratio": {"train": 0.70, "prepare": 0.20, "unseen": 0.10},
            "min_images_per_class": args.min_images,
            "classes_in_split": len(summary),
            "split_summary": summary,
            "local_foods_needing_images": needing,
            "metrics": {
                "train": {"accuracy_percent": 0, "correct": 0, "total": 0, "per_class": {}},
                "prepare": {"accuracy_percent": 0, "correct": 0, "total": 0, "per_class": {}},
                "unseen": {"accuracy_percent": 0, "correct": 0, "total": 0, "per_class": {}},
            },
            "error": str(exc),
        }
        REPORT_JSON.write_text(json.dumps(results, indent=2), encoding="utf-8")
        if args.write_report:
            path = write_docx(results)
            print("DOCX (planning + missing images):", path)
        raise SystemExit(1)


if __name__ == "__main__":
    main()
