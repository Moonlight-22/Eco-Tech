from collections import defaultdict
from datetime import date, datetime, timedelta

from carbon import status_for_expiry

WASTE_CATEGORIES = ["Vegetables", "Fruit", "Dairy", "Meat", "Seafood", "Grains", "Other"]


def _parse_date(value):
    if not value:
        return None
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value
    try:
        return datetime.strptime(str(value)[:10], "%Y-%m-%d").date()
    except ValueError:
        return None


def normalize_category(category):
    if not category:
        return "Other"
    value = category.strip().lower()
    mapping = {
        "vegetable": "Vegetables",
        "vegetables": "Vegetables",
        "fruit": "Fruit",
        "dairy": "Dairy",
        "meat": "Meat",
        "seafood": "Seafood",
        "grain": "Grains",
        "grains": "Grains",
        "bakery": "Grains",
        "protein": "Meat",
    }
    for key, label in mapping.items():
        if key in value:
            return label
    if category in WASTE_CATEGORIES:
        return category
    return "Other"


def effective_status(item):
    stored = (item.get("status") or "active").lower()
    if stored in ("consumed", "expired"):
        return stored
    expiry_status = status_for_expiry(item.get("expiry_date"))
    if expiry_status == "expired":
        return "expired"
    return "active"


def sustainability_score(consumed_count, expired_count):
    """Eco score from consume/expire behavior (0–100) for dashboard + analytics."""
    base = 100
    consumed_bonus = int(consumed_count or 0)
    expired_penalty = int(expired_count or 0) * 2
    score = base - expired_penalty + consumed_bonus
    score = max(0, min(100, score))

    if score >= 80:
        level = "Excellent"
        tone = "excellent"
        hint = "Strong waste control - keep consuming items before expiry."
    elif score >= 65:
        level = "Good"
        tone = "good"
        hint = "Solid progress. Prioritize near-expiry foods this week."
    elif score >= 45:
        level = "Average"
        tone = "average"
        hint = "Waste is rising. Use urgent inventory items first."
    else:
        level = "Needs Improvement"
        tone = "low"
        hint = "Too many expired items. Review alerts and meal plans."

    return {
        "eco_score": score,
        "performance_level": level,
        "score_tone": tone,
        "score_hint": hint,
        "score_components": {
            "base": base,
            "consumed_count": int(consumed_count or 0),
            "expired_count": int(expired_count or 0),
            "consumed_bonus": consumed_bonus,
            "expired_penalty": expired_penalty,
        },
    }


def build_analytics_summary(items):
    consumed = [item for item in items if effective_status(item) == "consumed"]
    expired = [item for item in items if effective_status(item) == "expired"]
    active = [item for item in items if effective_status(item) == "active"]

    total_added = len(items)
    total_consumed = len(consumed)
    total_expired = len(expired)
    denominator = total_consumed + total_expired
    waste_percentage = round((total_expired / denominator) * 100, 1) if denominator else 0.0

    calories_consumed = sum(int(item.get("calories_total") or 0) for item in consumed)
    calories_wasted = sum(int(item.get("calories_total") or 0) for item in expired)
    carbon_saved = round(sum(float(item.get("carbon_total") or item.get("carbon_kg") or 0) for item in consumed), 2)
    carbon_wasted = round(sum(float(item.get("carbon_total") or item.get("carbon_kg") or 0) for item in expired), 2)

    score = sustainability_score(total_consumed, total_expired)

    return {
        "total_food_added": total_added,
        "total_food_consumed": total_consumed,
        "total_food_expired": total_expired,
        "waste_percentage": waste_percentage,
        "total_calories_consumed": calories_consumed,
        "total_calories_wasted": calories_wasted,
        "total_carbon_saved": carbon_saved,
        "total_carbon_wasted": carbon_wasted,
        "active_inventory_count": len(active),
        **score,
    }


def _activity_date(item):
    """Date used for weekly/monthly charts (consume or expire event)."""
    status = effective_status(item)
    created = _parse_date(item.get("created_at"))
    if status == "consumed":
        return _parse_date(item.get("consumed_date")) or created
    if status == "expired":
        # Prefer when it expired / was due; never count future dates past today
        expiry = _parse_date(item.get("expiry_date"))
        if expiry:
            return expiry if expiry <= date.today() else date.today()
        return created
    return None


def build_weekly_metrics(items, weeks=4):
    """Rolling weekly buckets; last week includes today."""
    today = date.today()
    buckets = []
    for index in range(weeks):
        # index 0 = oldest week, last index = current week (includes today)
        end = today - timedelta(days=(weeks - 1 - index) * 7)
        start = end - timedelta(days=6)
        consumed = 0
        expired = 0
        carbon_saved = 0.0
        for item in items:
            event_date = _activity_date(item)
            if not event_date or not (start <= event_date <= end):
                continue
            status = effective_status(item)
            if status == "consumed":
                consumed += 1
                carbon_saved += float(item.get("carbon_total") or item.get("carbon_kg") or 0)
            elif status == "expired":
                expired += 1
        buckets.append({
            "week": f"{start.strftime('%b %d')} - {end.strftime('%b %d')}",
            "week_index": index + 1,
            "start": start.isoformat(),
            "end": end.isoformat(),
            "consumed": consumed,
            "expired": expired,
            "carbon_saved": round(carbon_saved, 2),
        })
    return buckets


def build_monthly_metrics(items, months=6):
    today = date.today()
    buckets = []
    for offset in range(months - 1, -1, -1):
        month = today.month - offset
        year = today.year
        while month <= 0:
            month += 12
            year -= 1
        label = datetime(year, month, 1).strftime("%B")
        consumed = 0
        expired = 0
        carbon_saved = 0.0
        carbon_wasted = 0.0
        for item in items:
            event_date = _activity_date(item)
            if not event_date or event_date.year != year or event_date.month != month:
                continue
            status = effective_status(item)
            carbon = float(item.get("carbon_total") or item.get("carbon_kg") or 0)
            if status == "consumed":
                consumed += 1
                carbon_saved += carbon
            elif status == "expired":
                expired += 1
                carbon_wasted += carbon
        buckets.append({
            "month": label,
            "consumed": consumed,
            "expired": expired,
            "carbon_saved": round(carbon_saved, 2),
            "carbon_wasted": round(carbon_wasted, 2),
        })
    return buckets


def build_waste_categories(items):
    counts = defaultdict(int)
    for item in items:
        if effective_status(item) != "expired":
            continue
        counts[normalize_category(item.get("category"))] += 1
    return [{"category": category, "count": counts.get(category, 0)} for category in WASTE_CATEGORIES]


def build_insights(summary, monthly, waste_categories):
    insights = []
    if len(monthly) >= 2:
        previous = monthly[-2]
        current = monthly[-1]
        if previous["expired"]:
            delta = round(((previous["expired"] - current["expired"]) / max(previous["expired"], 1)) * 100)
            direction = "decreased" if delta >= 0 else "increased"
            insights.append(f"Food waste {direction} by {abs(delta)}% compared to last month.")
        if current["carbon_saved"] > previous["carbon_saved"]:
            insights.append("Your sustainability score improved this month.")

    if summary["total_carbon_saved"]:
        insights.append(f"You prevented approximately {summary['total_carbon_saved']} kg CO₂e emissions.")

    if waste_categories:
        top = max(waste_categories, key=lambda row: row["count"])
        if top["count"]:
            insights.append(f"{top['category']} are your most wasted category.")

    if not insights:
        insights.append("Keep tracking expiry dates to unlock deeper sustainability insights.")

    return insights


def build_dashboard_extras(items, daily_goal):
    """Daily calories/carbon count items consumed today (not merely added today)."""
    today = date.today()
    consumed_today = 0
    daily_carbon = 0.0
    weekly_carbon = 0.0
    monthly_carbon = 0.0

    week_start = today - timedelta(days=6)
    month_start = today.replace(day=1)

    for item in items:
        if effective_status(item) != "consumed":
            continue

        carbon = float(item.get("carbon_total") or item.get("carbon_kg") or 0)
        event_date = _parse_date(item.get("consumed_date")) or _parse_date(item.get("created_at"))
        if not event_date:
            continue

        if event_date == today:
            consumed_today += int(item.get("calories_total") or 0)
            daily_carbon += carbon
        if event_date >= week_start:
            weekly_carbon += carbon
        if event_date >= month_start:
            monthly_carbon += carbon

    return {
        "calories_consumed_today": consumed_today,
        "daily_calorie_goal": daily_goal or 0,
        "daily_carbon": round(daily_carbon, 2),
        "weekly_carbon": round(weekly_carbon, 2),
        "monthly_carbon": round(monthly_carbon, 2),
    }
