from datetime import date, datetime


def days_until(expiry_date):
    if not expiry_date:
        return None
    if isinstance(expiry_date, str):
        try:
            expiry = datetime.strptime(expiry_date[:10], "%Y-%m-%d").date()
        except ValueError:
            return None
    elif isinstance(expiry_date, datetime):
        expiry = expiry_date.date()
    elif isinstance(expiry_date, date):
        expiry = expiry_date
    else:
        return None
    return (expiry - date.today()).days


def status_for_expiry(expiry_date):
    remaining = days_until(expiry_date)
    if remaining is None:
        return "unknown"
    if remaining < 0:
        return "expired"
    if remaining <= 3:
        return "urgent"
    if remaining <= 7:
        return "soon"
    return "fresh"


def build_recommendations(items):
    recommendations = []
    urgent = [item for item in items if status_for_expiry(item.get("expiry_date")) in ("expired", "urgent")]
    high_carbon = sorted(items, key=lambda item: float(item.get("carbon_kg") or 0), reverse=True)[:3]

    if urgent:
        names = ", ".join(item["food_name"] for item in urgent[:4])
        recommendations.append({
            "title": "Use soon",
            "body": f"Prioritize {names} before buying more groceries.",
            "type": "waste",
        })

    if high_carbon and float(high_carbon[0].get("carbon_kg") or 0) > 5:
        recommendations.append({
            "title": "Reduce high-impact waste",
            "body": f"{high_carbon[0]['food_name']} has the highest stored carbon impact. Plan a meal around it first.",
            "type": "carbon",
        })

    if not recommendations:
        recommendations.append({
            "title": "Inventory looks balanced",
            "body": "Keep adding expiry dates so Eco Tech can warn you before food becomes waste.",
            "type": "habit",
        })

    recommendations.append({
        "title": "Storage habit",
        "body": "Move older items to the front of shelves and record new items after each shopping trip.",
        "type": "storage",
    })
    return recommendations
