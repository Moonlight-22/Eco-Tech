import os
import re
import shutil
from pathlib import Path

from PIL import Image, ImageEnhance, ImageFilter, ImageOps
import pytesseract

from config import Config
from food_constants import known_foods_for_ocr
from recipe_ingredients import INGREDIENT_ALIASES


KNOWN_FOODS = known_foods_for_ocr()

NUTRITION_LINE_KEYWORDS = {
    "nutrition", "facts", "serving", "calorie", "sodium", "protein", "carbohydrate",
    "daily", "value", "ingredients", "contains", "vitamin", "total fat", "sugars",
    "fiber", "percent", "amount", "per cup", "per 100", "mg", "dv", "added sugar",
    "sugars", "can you", "count the", "see nutrition", "ww", "smartlabel", "youcount",
}

STOP_WORDS = {
    "the", "and", "for", "with", "from", "your", "our", "are", "you", "can",
    "see", "per", "cup", "g", "oz", "ml",
}

WATERMARK_NOISE = {
    "shutterstock", "getty", "istock", "unsplash", "pexels", "depositphotos",
    "adobe", "stock", "watermark", "copyright",
}

WINDOWS_TESSERACT_PATHS = [
    Path(r"C:\Program Files\Tesseract-OCR\tesseract.exe"),
    Path(r"C:\Program Files (x86)\Tesseract-OCR\tesseract.exe"),
]

# Prefer sparse text / product labels; fall back to denser page layout.
OCR_CONFIGS = (
    r"--oem 3 --psm 6",
    r"--oem 3 --psm 11",
    r"--oem 3 --psm 4",
)

_tesseract_configured = False
_tesseract_ok = None


def resolve_tesseract_cmd():
    env_path = os.getenv("TESSERACT_CMD") or getattr(Config, "TESSERACT_CMD", None)
    if env_path and Path(env_path).exists():
        return str(env_path)

    which_path = shutil.which("tesseract")
    if which_path:
        return which_path

    for candidate in WINDOWS_TESSERACT_PATHS:
        if candidate.exists():
            return str(candidate)

    return None


def configure_tesseract():
    global _tesseract_configured
    cmd = resolve_tesseract_cmd()
    if cmd:
        pytesseract.pytesseract.tesseract_cmd = cmd
        _tesseract_configured = True
    return cmd


def tesseract_available():
    global _tesseract_ok
    if _tesseract_ok is not None:
        return _tesseract_ok
    configure_tesseract()
    if not resolve_tesseract_cmd():
        _tesseract_ok = False
        return False
    try:
        pytesseract.get_tesseract_version()
        _tesseract_ok = True
    except Exception:
        _tesseract_ok = False
    return _tesseract_ok


def _resize_for_ocr(image, min_side=1400, max_side=2200):
    width, height = image.size
    longest = max(width, height)
    if longest < min_side:
        scale = min_side / longest
        return image.resize((int(width * scale), int(height * scale)), Image.Resampling.LANCZOS)
    if longest > max_side:
        scale = max_side / longest
        return image.resize((int(width * scale), int(height * scale)), Image.Resampling.LANCZOS)
    return image


def _preprocess_variants(image):
    """Create a few contrast variants so OCR is more reliable on labels/receipts."""
    base = _resize_for_ocr(image.convert("RGB"))
    gray = ImageOps.autocontrast(base.convert("L"))
    sharp = gray.filter(ImageFilter.SHARPEN)
    contrast = ImageEnhance.Contrast(sharp).enhance(1.35)
    bright = ImageEnhance.Brightness(contrast).enhance(1.05)
    return [sharp, contrast, bright]


def _score_ocr_text(text):
    if not text:
        return -1
    letters = sum(ch.isalpha() for ch in text)
    digits = sum(ch.isdigit() for ch in text)
    noise = sum(1 for word in WATERMARK_NOISE if word in text.lower())
    words = re.findall(r"[A-Za-z]{3,}", text)
    return letters + digits * 0.5 + len(words) * 2 - noise * 20


def extract_text(image_path, max_variants=2):
    if not configure_tesseract():
        raise RuntimeError(
            "Tesseract OCR is not installed. Install it with: "
            "winget install UB-Mannheim.TesseractOCR"
        )

    try:
        image = Image.open(image_path)
        variants = _preprocess_variants(image)[:max_variants]
        best_text = ""
        best_score = -1

        for variant in variants:
            for config in OCR_CONFIGS[:2]:
                text = pytesseract.image_to_string(variant, config=config).strip()
                score = _score_ocr_text(text)
                if score > best_score:
                    best_score = score
                    best_text = text
                # Early exit when OCR already looks strong
                if best_score >= 40 and len(re.findall(r"[A-Za-z]{3,}", best_text)) >= 4:
                    return best_text
        return best_text
    except Exception as exc:
        raise RuntimeError(f"OCR failed to read the image: {exc}") from exc


def is_ocr_noise(text):
    """Detect watermarks / garbage OCR that should not drive food detection."""
    text = (text or "").strip().lower()
    if not text:
        return True
    if any(noise in text for noise in WATERMARK_NOISE):
        return True
    words = re.findall(r"[a-z]{3,}", text)
    if len(words) <= 1 and len(text) < 12:
        return True
    alpha_ratio = sum(ch.isalpha() for ch in text) / max(len(text), 1)
    return alpha_ratio < 0.35


def is_valid_product_name(name):
    name = (name or "").strip()
    if len(name) < 2 or len(name) > 80:
        return False
    if is_ocr_noise(name):
        return False
    words = re.findall(r"[A-Za-z]{2,}", name)
    return bool(words)


def extract_recipe_title(text):
    lines = [line.strip() for line in (text or "").splitlines() if line.strip()]
    title_lines = []
    for line in lines[:8]:
        low = line.lower()
        if any(keyword in low for keyword in NUTRITION_LINE_KEYWORDS):
            continue
        if is_ocr_noise(line):
            continue
        if len(re.findall(r"[A-Za-z]{3,}", line)) >= 2:
            title_lines.append(line)
        if len(title_lines) >= 2:
            break

    if len(title_lines) >= 2:
        return f"{title_lines[0]} {title_lines[1]}"
    if title_lines:
        return title_lines[0]
    return ""


def extract_product_name_from_ocr(text, fallback_name=""):
    text = (text or "").strip()
    if not text or is_ocr_noise(text):
        return ""

    lines = [line.strip() for line in text.splitlines() if line.strip()]
    candidates = []
    for line in lines[:12]:
        low = line.lower()
        if any(keyword in low for keyword in NUTRITION_LINE_KEYWORDS):
            continue
        if is_ocr_noise(line):
            continue
        if not is_valid_product_name(line):
            continue
        candidates.append(line)

    if candidates:
        # Prefer known foods / shorter product-like names
        for candidate in candidates:
            low = candidate.lower()
            for key in KNOWN_FOODS:
                if re.search(rf"\b{re.escape(key)}s?\b", low):
                    return KNOWN_FOODS[key][0]
        return min(candidates, key=len)

    return _fallback_food_query(text, fallback_name)


def extract_ingredients_from_ocr(text):
    text = (text or "").strip()
    if not text or is_ocr_noise(text):
        return []

    found = []
    low = text.lower()
    for alias, canonical in INGREDIENT_ALIASES.items():
        if re.search(rf"\b{re.escape(alias)}\b", low):
            if canonical and canonical not in found:
                found.append(canonical)
    for key, (name, *_rest) in KNOWN_FOODS.items():
        if re.search(rf"\b{re.escape(key)}s?\b", low):
            if name not in found:
                found.append(name)
    return found[:8]


def is_trustworthy_food_name(name, ocr_text=""):
    """Reject random OCR garbage that is not a known food or ingredient."""
    name = (name or "").strip()
    if not is_valid_product_name(name):
        return False
    if is_ocr_noise(name) or is_ocr_noise(ocr_text):
        return False

    low = name.lower()
    if low in {k.lower() for k in KNOWN_FOODS}:
        return True

    for alias, canonical in INGREDIENT_ALIASES.items():
        if canonical and (low == canonical.lower() or low == alias):
            return True

    if extract_ingredients_from_ocr(ocr_text or name):
        return True

    words = re.findall(r"[A-Za-z]{3,}", name)
    if len(words) >= 2:
        long_words = [w for w in words if len(w) >= 4]
        if len(long_words) >= 2 and not is_ocr_noise(name):
            return True

    return False


def _fallback_food_query(text, fallback_name=""):
    source = f"{text} {Path(fallback_name).stem}".lower()
    for key, (name, *_rest) in KNOWN_FOODS.items():
        if re.search(rf"\b{re.escape(key)}s?\b", source):
            return name
    return ""


def extract_food_query(text, fallback_name=""):
    product = extract_product_name_from_ocr(text, fallback_name)
    if product:
        return product
    return _fallback_food_query(text, fallback_name)


def parse_food_items(text, fallback_name=""):
    product_name = extract_product_name_from_ocr(text, fallback_name)
    if product_name:
        return [{
            "food_name": product_name,
            "category": "Other",
            "quantity": 1,
            "unit": "item",
            "carbon_kg": 1.0,
            "storage_tip": "Review the extracted item and update the name or quantity if needed.",
        }]

    source = f"{text} {Path(fallback_name).stem}".lower()
    found = []
    for key, (name, category, factor, tip) in KNOWN_FOODS.items():
        if re.search(rf"\b{re.escape(key)}s?\b", source):
            found.append({
                "food_name": name,
                "category": category,
                "quantity": 1,
                "unit": "item",
                "carbon_kg": round(float(factor), 2),
                "storage_tip": tip,
            })

    if found:
        return found[:1]

    query = extract_food_query(text, fallback_name)
    if not is_valid_product_name(query):
        return []

    return [{
        "food_name": query,
        "category": "Other",
        "quantity": 1,
        "unit": "item",
        "carbon_kg": 1.0,
        "storage_tip": "Review the extracted item and update the name or quantity if needed.",
    }]
