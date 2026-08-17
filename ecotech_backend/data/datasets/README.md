# External datasets for image classifier

Place downloads under `ecotech_backend/data/datasets/`:

## Food-101
Option A — automatic via TensorFlow Datasets (first run downloads):
```bash
python train_image_classifier.py --source all --max-per-class 0
```

Option B — local mirror:
```
data/datasets/food-101/images/<class_slug>/*.jpg
```

## Fruits-360
Download Fruits-360, then:
```
data/datasets/fruits-360/Training/Apple Braeburn/*.jpg
data/datasets/fruits-360/Training/Banana/*.jpg
...
```
Mapped into Eco Tech classes: Apple, Banana, Tomato, Potato, Lettuce, Orange.

## UECFOOD-256
```
data/datasets/UECFOOD256/category.txt
data/datasets/UECFOOD256/1/*.jpg
data/datasets/UECFOOD256/2/*.jpg
...
```
Category names are keyword-mapped to Eco Tech foods (rice, pasta, chicken, …).

## Train on every image
```bash
cd ecotech_backend
python train_image_classifier.py --status
python train_image_classifier.py --source all --max-per-class 0 --epochs 12 --fine-tune-epochs 6
```

`--max-per-class 0` means **no cap** (use every image from every available folder/source).
