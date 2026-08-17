ACTIVITY_MULTIPLIERS = {
    "sedentary": 1.2,
    "lightly_active": 1.375,
    "moderately_active": 1.55,
    "very_active": 1.725,
    "extra_active": 1.9,
}


def calculate_bmr(age, gender, weight_kg, height_cm, activity_level):
    if not all([age, gender, weight_kg, height_cm, activity_level]):
        raise ValueError("age, gender, weight_kg, height_cm, and activity_level are required")

    age = int(age)
    weight_kg = float(weight_kg)
    height_cm = float(height_cm)
    gender = gender.strip().lower()

    if gender in ("male", "m"):
        bmr = 10 * weight_kg + 6.25 * height_cm - 5 * age + 5
    elif gender in ("female", "f"):
        bmr = 10 * weight_kg + 6.25 * height_cm - 5 * age - 161
    else:
        raise ValueError("gender must be male or female")

    multiplier = ACTIVITY_MULTIPLIERS.get(activity_level.strip().lower())
    if multiplier is None:
        raise ValueError("Invalid activity_level")

    daily_goal = int(round(bmr * multiplier))
    return {"bmr": round(bmr, 1), "daily_calorie_goal": daily_goal, "activity_multiplier": multiplier}
