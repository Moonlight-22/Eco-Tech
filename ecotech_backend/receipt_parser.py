"""Receipt OCR parsing for automated multi-item inventory tracking.

Uses Tesseract OCR text + catalog matching (Computer Vision OCR pipeline).
"""

from __future__ import annotations

import re
from pathlib import Path

from food_constants import DEFAULT_STORAGE_TIP, known_foods_for_ocr
from ocr import extract_text, is_ocr_noise

KNOWN_FOODS = known_foods_for_ocr()

# Lines that are almost never grocery products
SKIP_LINE_RE = re.compile(
    r"\b("
    r"total|subtotal|sub\s*total|tax|vat|gst|change|cash|card|credit|debit|"
    r"visa|mastercard|paypal|thank\s*you|welcome|receipt|invoice|tel|phone|"
    r"www\.|http|open|close|hours|member|loyalty|points|balance|paid|"
    r"amount|discount|coupon|promo|cashier|store|market|supermarket|"
    r"qty|quantity|price|item\s*#|trans|auth|approval|ref\s*no|"
    r"date|time|addr|street|road|avenue"
    r")\b",
    re.I,
)

PRICE_TAIL_RE = re.compile(
    r"[\s\$£€]?\d+[.,]\d{2}\s*(?:[A-Z]{0,3})?\s*$"
)
QTY_PREFIX_RE = re.compile(
    r"^\s*(\d+(?:[.,]\d+)?)\s*[xX×]\s+(.+)$"
)
QTY_SUFFIX_RE = re.compile(
    r"^(.+?)\s+[xX×]\s*(\d+(?:[.,]\d+)?)\s*$"
)
WEIGHT_RE = re.compile(
    r"(\d+(?:[.,]\d+)?)\s*(kg|g|lb|oz|l|ml)\b",
    re.I,
)


def _canonical_foods_sorted():
    """Longer names first so 'Sweet Potato' beats 'Potato'."""
    return sorted(KNOWN_FOODS.items(), key=lambda item: len(item[0]), reverse=True)


def _clean_line(line: str) -> str:
    line = (line or "").strip()
    line = PRICE_TAIL_RE.sub("", line).strip(" -.*\t")
    line = re.sub(r"\s{2,}", " ", line)
    return line


def _should_skip_line(line: str) -> bool:
    if not line or len(line) < 2:
        return True
    if is_ocr_noise(line):
        return True
    if SKIP_LINE_RE.search(line):
        return True
    # Mostly digits / prices
    letters = sum(ch.isalpha() for ch in line)
    if letters < 2:
        return True
    return False


def _extract_qty_and_name(line: str):
    quantity = 1.0
    unit = "item"
    name_part = line

    weight = WEIGHT_RE.search(line)
    if weight:
        quantity = float(weight.group(1).replace(",", "."))
        unit = weight.group(2).lower()
        name_part = (line[: weight.start()] + line[weight.end() :]).strip(" -")
    else:
        m = QTY_PREFIX_RE.match(line)
        if m:
            quantity = float(m.group(1).replace(",", "."))
            name_part = m.group(2).strip()
        else:
            m = QTY_SUFFIX_RE.match(line)
            if m:
                name_part = m.group(1).strip()
                quantity = float(m.group(2).replace(",", "."))

    name_part = PRICE_TAIL_RE.sub("", name_part).strip(" -.*")
    return name_part, quantity, unit


def match_food_in_text(text: str):
    """Return (food_name, category, carbon, tip) if a catalog food appears in text."""
    low = (text or "").lower()
    if not low:
        return None
    for key, meta in _canonical_foods_sorted():
        if re.search(rf"\b{re.escape(key)}s?\b", low):
            return meta
    return None


def parse_receipt_text(text: str, default_quantity: float = 1.0):
    """Parse OCR receipt text into proposed inventory line items."""
    text = (text or "").strip()
    if not text or is_ocr_noise(text):
        return []

    proposed = []
    seen = set()

    for raw in text.splitlines():
        line = _clean_line(raw)
        if _should_skip_line(line):
            continue

        name_part, quantity, unit = _extract_qty_and_name(line)
        if _should_skip_line(name_part):
            continue

        matched = match_food_in_text(name_part)
        if not matched:
            continue

        food_name, category, carbon, tip = matched
        key = food_name.lower()
        if key in seen:
            # Merge quantities for duplicates
            for item in proposed:
                if item["food_name"].lower() == key:
                    item["quantity"] = round(float(item["quantity"]) + float(quantity or default_quantity), 2)
                    break
            continue

        seen.add(key)
        qty = float(quantity) if quantity else float(default_quantity)
        if unit == "item":
            # Treat count lines as one default portion each (nutrition uses grams)
            qty = float(default_quantity) * max(qty, 1.0)
            unit = "g"
        elif unit in ("kg", "l"):
            pass
        elif unit in ("g", "ml", "oz", "lb"):
            pass
        else:
            unit = "g"
            qty = float(default_quantity)

        proposed.append({
            "food_name": food_name,
            "category": category,
            "quantity": round(qty, 2),
            "unit": unit,
            "carbon_kg": round(float(carbon), 3),
            "storage_tip": tip or DEFAULT_STORAGE_TIP,
            "matched_from": name_part,
            "selected": True,
        })

    # Fallback: scan whole text if line parsing found nothing
    if not proposed:
        for key, meta in _canonical_foods_sorted():
            if re.search(rf"\b{re.escape(key)}s?\b", text.lower()):
                food_name, category, carbon, tip = meta
                if food_name.lower() in seen:
                    continue
                seen.add(food_name.lower())
                proposed.append({
                    "food_name": food_name,
                    "category": category,
                    "quantity": float(default_quantity),
                    "unit": "g",
                    "carbon_kg": round(float(carbon), 3),
                    "storage_tip": tip or DEFAULT_STORAGE_TIP,
                    "matched_from": key,
                    "selected": True,
                })

    return proposed


def analyze_receipt_image(image_path, default_quantity: float = 250.0):
    """OCR a receipt photo and return extracted text + proposed foods."""
    path = Path(image_path)
    extracted_text = extract_text(path, max_variants=3)
    items = parse_receipt_text(extracted_text, default_quantity=default_quantity)
    return {
        "extracted_text": extracted_text,
        "items": items,
        "item_count": len(items),
        "detection_method": "receipt_ocr",
    }
