from functools import wraps
from datetime import date
from pathlib import Path
from uuid import uuid4

from flask import Flask, jsonify, request, send_from_directory
from flask_cors import CORS
from werkzeug.exceptions import HTTPException
from werkzeug.security import check_password_hash, generate_password_hash
from werkzeug.utils import secure_filename

from analytics_engine import (
    build_analytics_summary,
    build_dashboard_extras,
    build_insights,
    build_monthly_metrics,
    build_waste_categories,
    build_weekly_metrics,
    effective_status,
)
from bmr import calculate_bmr
from carbon import build_recommendations, status_for_expiry
from config import Config
from db import execute, get_connection, init_db, query_all, query_one
from food_constants import catalog_for_api
from food_pipeline import (
    build_inventory_payload,
    lookup_nutrition_for_name,
    resolve_barcode,
    resolve_food,
    resolve_ocr_upload,
)
from gemini_service import (
    enrich_dashboard_recommendations,
    gemini_configured,
    generate_recipes_and_tips,
    generate_recommendations,
)
from hybrid_image_pipeline import resolve_query_from_image
from image_classifier import model_available as image_classifier_available, warm_models
from ocr import extract_text, extract_food_query, parse_food_items, tesseract_available, is_ocr_noise
from receipt_parser import analyze_receipt_image
from units import normalize_quantity_input


app = Flask(__name__)
app.config.from_object(Config)
CORS(app, origins=[
    Config.FRONTEND_ORIGIN,
    "http://localhost:5173",
    "http://localhost:5174",
    "http://127.0.0.1:5173",
    r"http://192\.168\.\d{1,3}\.\d{1,3}:\d+",
], supports_credentials=True)

# Warm OCR + classifier models in the background so first upload is faster
def _warm_models_async():
    try:
        tesseract_available()
        if image_classifier_available():
            warm_models()
    except Exception:
        pass


from threading import Thread
Thread(target=_warm_models_async, daemon=True).start()


def token_for(user):
    return f"{user['id']}:{user['role']}"


USER_PUBLIC_FIELDS = (
    "id", "name", "email", "role", "age", "gender", "weight_kg", "height_cm",
    "activity_level", "daily_calorie_goal", "account_status", "avatar_filename",
)

ALLOWED_AVATAR_EXT = {".jpg", ".jpeg", ".png", ".webp", ".gif"}


def serialize_user(user):
    if not user:
        return None
    raw = dict(user)
    data = {key: raw.get(key) for key in USER_PUBLIC_FIELDS}
    filename = data.get("avatar_filename")
    data["avatar_url"] = f"/api/uploads/avatars/{filename}" if filename else None
    return data


def fetch_user_by_id(conn, user_id):
    return query_one(
        conn,
        """SELECT id, name, email, role, age, gender, weight_kg, height_cm,
                  activity_level, daily_calorie_goal, account_status, avatar_filename
           FROM users WHERE id = %s""",
        (user_id,),
    )


def current_user():
    header = request.headers.get("Authorization", "")
    if not header.startswith("Bearer "):
        return None
    token = header.replace("Bearer ", "", 1)
    try:
        user_id, role = token.split(":", 1)
    except ValueError:
        return None
    with get_connection() as conn:
        user = query_one(
            conn,
            """SELECT id, name, email, role, age, gender, weight_kg, height_cm,
                      activity_level, daily_calorie_goal, account_status, avatar_filename
               FROM users WHERE id = %s AND role = %s""",
            (user_id, role),
        )
    return serialize_user(user) if user else None


def require_auth(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        user = current_user()
        if not user:
            return jsonify({"error": "Authentication required"}), 401
        if (user.get("account_status") or "active") == "banned":
            return jsonify({"error": "Your account has been banned. Contact an administrator."}), 403
        request.user = user
        return fn(*args, **kwargs)
    return wrapper


def require_admin(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        user = current_user()
        if not user:
            return jsonify({"error": "Authentication required"}), 401
        if (user.get("account_status") or "active") == "banned":
            return jsonify({"error": "Your account has been banned. Contact an administrator."}), 403
        if user["role"] != "admin":
            return jsonify({"error": "Admin only"}), 403
        request.user = user
        return fn(*args, **kwargs)
    return wrapper


def validate_role(role):
    if role not in ("user", "admin"):
        raise ValueError("role must be user or admin")
    return role


def admin_user_row(conn, user_id):
    return query_one(
        conn,
        """SELECT u.id, u.name, u.email, u.role, u.age, u.gender, u.weight_kg, u.height_cm,
                  u.activity_level, u.daily_calorie_goal, u.account_status, u.created_at,
                  COUNT(i.id) AS inventory_count
           FROM users u
           LEFT JOIN inventory i ON i.user_id = u.id
           WHERE u.id = %s
           GROUP BY u.id, u.name, u.email, u.role, u.age, u.gender, u.weight_kg, u.height_cm,
                    u.activity_level, u.daily_calorie_goal, u.account_status, u.created_at""",
        (user_id,),
    )


def admin_item_row(conn, item_id):
    item = query_one(
        conn,
        """SELECT i.*, u.name AS user_name, u.email AS user_email
           FROM inventory i
           LEFT JOIN users u ON u.id = i.user_id
           WHERE i.id = %s""",
        (item_id,),
    )
    return enrich_inventory_item(item) if item else None


def count_admins(conn):
    row = query_one(conn, "SELECT COUNT(*) AS count FROM users WHERE role = %s", ("admin",))
    return int(row["count"] or 0)


def optional_float(value):
    if value in (None, ""):
        return None
    return float(value)


def optional_int(value):
    if value in (None, ""):
        return None
    return int(value)


def enrich_inventory_item(item):
    if not item:
        return item
    stored_status = (item.get("status") or "active").lower()
    if stored_status == "active":
        expiry_status = status_for_expiry(item.get("expiry_date"))
        if expiry_status == "expired":
            item["expiry_alert"] = "expired"
        elif expiry_status == "urgent":
            item["expiry_alert"] = "urgent"
        else:
            item["expiry_alert"] = expiry_status
    else:
        item["expiry_alert"] = stored_status
    item["status"] = effective_status(item)
    return item


def create_inventory_item(conn, user_id, data):
    food_name = data.get("food_name", "").strip()
    expiry_date = data.get("expiry_date") or None
    if not food_name:
        raise ValueError("Food name is required")

    nutrition = lookup_nutrition_for_name(food_name, conn) if not data.get("calories_total") else None
    category = data.get("category") or (nutrition["category"] if nutrition else "Other")

    if data.get("quantity_grams") is not None and data.get("unit"):
        quantity = float(data.get("quantity") or 1)
        unit = data.get("unit", "g")
        quantity_grams = float(data.get("quantity_grams"))
    else:
        normalized = normalize_quantity_input(
            data.get("quantity") or 1,
            data.get("unit"),
            category,
            food_name,
        )
        quantity = normalized["quantity"]
        unit = normalized["unit"]
        quantity_grams = normalized["quantity_grams"]

    calories_total = data.get("calories_total")
    carbon_total = data.get("carbon_total")

    if carbon_total is not None:
        carbon_kg = round(float(carbon_total), 3)
    elif nutrition:
        carbon_kg = round((quantity_grams / 100) * float(nutrition["carbon_footprint_kgCO2e"]), 3)
        carbon_total = carbon_kg
    else:
        carbon_kg = round(float(data.get("carbon_kg") or 1.0), 3)
        carbon_total = carbon_kg

    if calories_total is None and nutrition:
        calories_total = int(round(float(nutrition["calories_per_100g"]) * float(quantity_grams) / 100))

    status = data.get("status", "active")

    cursor = execute(
        conn,
        """INSERT INTO inventory
           (user_id, food_name, category, quantity, unit, quantity_grams,
            carbon_kg, carbon_total, calories_total, expiry_date, consumed_date, status, source)
           VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)""",
        (
            user_id,
            food_name,
            category,
            quantity,
            unit,
            quantity_grams,
            carbon_kg,
            carbon_total,
            calories_total,
            expiry_date,
            data.get("consumed_date"),
            status,
            data.get("source", "manual"),
        ),
    )
    item = query_one(conn, "SELECT * FROM inventory WHERE id = %s", (cursor.lastrowid,))
    return enrich_inventory_item(item)


@app.errorhandler(HTTPException)
def handle_http_error(exc):
    return jsonify({"error": exc.description}), exc.code


@app.errorhandler(Exception)
def handle_error(exc):
    if isinstance(exc, HTTPException):
        return jsonify({"error": exc.description}), exc.code
    return jsonify({"error": str(exc)}), 500


@app.get("/api/health")
def health():
    return jsonify({
        "status": "ok",
        "database": Config.DB_DRIVER,
        "gemini_api": gemini_configured(),
        "gemini_model": Config.GEMINI_MODEL if gemini_configured() else None,
        "camera_input": True,
        "barcode_scan_available": True,
        "features": [
            "bmr",
            "process_food",
            "analytics",
            "expiration_alerts",
            "image_classification",
            "receipt_inventory",
            "barcode_scan",
            "gemini_recipes",
        ],
        "ocr_available": tesseract_available(),
        "image_classifier_available": image_classifier_available(),
        "receipt_scan_available": tesseract_available(),
    })


@app.post("/api/init")
def initialize():
    safe_init_db()
    return jsonify({"status": "initialized"})


@app.post("/api/auth/register")
def register():
    data = request.get_json(force=True)
    name = data.get("name", "").strip()
    email = data.get("email", "").strip().lower()
    password = data.get("password", "")
    if not name or not email or len(password) < 6:
        return jsonify({"error": "Name, email, and a 6 character password are required"}), 400
    with get_connection() as conn:
        if query_one(conn, "SELECT id FROM users WHERE email = %s", (email,)):
            return jsonify({"error": "Email is already registered"}), 409
        if query_one(conn, "SELECT id FROM users WHERE name = %s", (name,)):
            return jsonify({"error": "Name is already registered"}), 409
        cursor = execute(
            conn,
            "INSERT INTO users (name, email, password_hash, role) VALUES (%s, %s, %s, %s)",
            (name, email, generate_password_hash(password), "user"),
        )
        user = {"id": cursor.lastrowid, "name": name, "email": email, "role": "user"}
    return jsonify({"user": user, "token": token_for(user)}), 201


@app.post("/api/auth/login")
def login():
    data = request.get_json(force=True)
    login_name = data.get("name", data.get("email", "")).strip()
    password = data.get("password", "")
    requested_role = data.get("role", "user")
    try:
        validate_role(requested_role)
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 400
    with get_connection() as conn:
        user = query_one(
            conn,
            "SELECT id, name, email, password_hash, role, account_status FROM users WHERE name = %s OR email = %s",
            (login_name, login_name.lower()),
        )
    if not user or not check_password_hash(user["password_hash"], password):
        return jsonify({"error": "Invalid email or password"}), 401
    if (user.get("account_status") or "active") == "banned":
        return jsonify({"error": "Your account has been banned. Contact an administrator."}), 403
    if user["role"] != requested_role:
        return jsonify({"error": "Selected role does not match this account"}), 403
    public_user = {key: user[key] for key in ("id", "name", "email", "role")}
    return jsonify({"user": public_user, "token": token_for(public_user)})


@app.get("/api/profile")
@require_auth
def get_profile():
    return jsonify(request.user)


@app.put("/api/profile")
@require_auth
def update_profile():
    data = request.get_json(force=True)
    fields = ("age", "gender", "weight_kg", "height_cm", "activity_level")
    updates = {field: data.get(field) for field in fields if field in data}
    if not updates:
        return jsonify({"error": "No profile fields provided"}), 400
    set_clause = ", ".join(f"{field} = %s" for field in updates)
    params = list(updates.values()) + [request.user["id"]]
    with get_connection() as conn:
        execute(conn, f"UPDATE users SET {set_clause} WHERE id = %s", params)
        user = fetch_user_by_id(conn, request.user["id"])
    return jsonify(serialize_user(user))


@app.put("/api/profile/account")
@require_auth
def update_profile_account():
    data = request.get_json(force=True)
    name = data.get("name", "").strip() if "name" in data else None
    old_password = data.get("old_password", "")
    new_password = data.get("new_password", "")

    if not name and not new_password:
        return jsonify({"error": "Provide a new name or new password"}), 400

    with get_connection() as conn:
        user = query_one(conn, "SELECT id, name, email, role, password_hash FROM users WHERE id = %s", (request.user["id"],))
        if not user:
            return jsonify({"error": "User not found"}), 404

        if name and name != user["name"]:
            duplicate = query_one(conn, "SELECT id FROM users WHERE name = %s AND id <> %s", (name, user["id"]))
            if duplicate:
                return jsonify({"error": "Name is already registered"}), 409
            execute(conn, "UPDATE users SET name = %s WHERE id = %s", (name, user["id"]))

        if new_password:
            if len(new_password) < 6:
                return jsonify({"error": "New password must be at least 6 characters"}), 400
            if not old_password or not check_password_hash(user["password_hash"], old_password):
                return jsonify({"error": "Current password is incorrect"}), 403
            execute(conn, "UPDATE users SET password_hash = %s WHERE id = %s", (generate_password_hash(new_password), user["id"]))

        updated = fetch_user_by_id(conn, user["id"])
    return jsonify(serialize_user(updated))


@app.post("/api/profile/avatar")
@require_auth
def upload_profile_avatar():
    if "image" not in request.files and "avatar" not in request.files:
        return jsonify({"error": "Upload an image file"}), 400
    image = request.files.get("image") or request.files.get("avatar")
    if not image or not image.filename:
        return jsonify({"error": "Upload an image file"}), 400

    original = secure_filename(image.filename)
    ext = Path(original).suffix.lower()
    if ext not in ALLOWED_AVATAR_EXT:
        return jsonify({"error": "Use a JPG, PNG, WEBP, or GIF image"}), 400

    filename = f"{request.user['id']}_{uuid4().hex}{ext}"
    avatar_dir = Config.avatar_dir()
    dest = avatar_dir / filename
    image.save(dest)

    with get_connection() as conn:
        previous = fetch_user_by_id(conn, request.user["id"])
        execute(
            conn,
            "UPDATE users SET avatar_filename = %s WHERE id = %s",
            (filename, request.user["id"]),
        )
        updated = fetch_user_by_id(conn, request.user["id"])

    old_name = (previous or {}).get("avatar_filename")
    if old_name and old_name != filename:
        old_path = avatar_dir / old_name
        if old_path.exists():
            try:
                old_path.unlink()
            except OSError:
                pass

    return jsonify(serialize_user(updated))


@app.delete("/api/profile/avatar")
@require_auth
def delete_profile_avatar():
    avatar_dir = Config.avatar_dir()
    with get_connection() as conn:
        user = fetch_user_by_id(conn, request.user["id"])
        old_name = (user or {}).get("avatar_filename")
        execute(conn, "UPDATE users SET avatar_filename = NULL WHERE id = %s", (request.user["id"],))
        updated = fetch_user_by_id(conn, request.user["id"])

    if old_name:
        old_path = avatar_dir / old_name
        if old_path.exists():
            try:
                old_path.unlink()
            except OSError:
                pass

    return jsonify(serialize_user(updated))


@app.get("/api/uploads/avatars/<path:filename>")
def serve_avatar(filename):
    safe = secure_filename(filename)
    if not safe or safe != Path(filename).name:
        return jsonify({"error": "Invalid file"}), 400
    avatar_dir = Config.avatar_dir()
    path = avatar_dir / safe
    if not path.exists():
        return jsonify({"error": "Avatar not found"}), 404
    return send_from_directory(avatar_dir, safe)


@app.post("/api/calculate-bmr")
@require_auth
def calculate_bmr_endpoint():
    data = request.get_json(force=True)
    with get_connection() as conn:
        user = query_one(
            conn,
            "SELECT age, gender, weight_kg, height_cm, activity_level FROM users WHERE id = %s",
            (request.user["id"],),
        )
        payload = {
            "age": data.get("age", user.get("age")),
            "gender": data.get("gender", user.get("gender")),
            "weight_kg": data.get("weight_kg", user.get("weight_kg")),
            "height_cm": data.get("height_cm", user.get("height_cm")),
            "activity_level": data.get("activity_level", user.get("activity_level")),
        }
        try:
            result = calculate_bmr(**payload)
        except ValueError as exc:
            return jsonify({"error": str(exc)}), 400

        execute(conn, "UPDATE users SET daily_calorie_goal = %s WHERE id = %s", (result["daily_calorie_goal"], request.user["id"]))
        if any(field in data for field in ("age", "gender", "weight_kg", "height_cm", "activity_level")):
            execute(
                conn,
                """UPDATE users SET age = %s, gender = %s, weight_kg = %s, height_cm = %s, activity_level = %s
                   WHERE id = %s""",
                (
                    payload["age"],
                    payload["gender"],
                    payload["weight_kg"],
                    payload["height_cm"],
                    payload["activity_level"],
                    request.user["id"],
                ),
            )
    return jsonify(result)


@app.post("/api/process-food")
@require_auth
def process_food():
    data = request.get_json(silent=True) or {}
    form = request.form or {}
    extracted_text = ""
    image_details = {}
    detection_method = "text"
    image_path = None

    def field(name, default=None):
        if data.get(name) not in (None, ""):
            return data.get(name)
        if form.get(name) not in (None, ""):
            return form.get(name)
        return default

    query_text = field("food_name") or field("query") or ""
    quantity = float(field("quantity") or field("quantity_grams") or 100)
    unit = field("unit")
    expiry_date = field("expiry_date")
    detection_mode = (field("detection_mode") or "auto").strip().lower()
    if detection_mode in ("image_classifier", "cnn", "vision"):
        detection_mode = "classifier"
    if detection_mode not in ("ocr", "classifier", "auto"):
        detection_mode = "auto"

    if "image" in request.files:
        image = request.files["image"]
        filename = f"{uuid4().hex}_{secure_filename(image.filename)}"
        image_path = Path(Config.UPLOAD_FOLDER) / filename
        image_path.parent.mkdir(parents=True, exist_ok=True)
        image.save(image_path)

        ocr_error = None
        extracted_text = ""
        original_name = secure_filename(image.filename or "")

        if detection_mode in ("ocr", "auto"):
            try:
                fast_ocr = any(food.lower() in original_name.lower() for food in (
                    "apple", "banana", "beef", "bread", "cheese", "chicken", "egg",
                    "lettuce", "milk", "pasta", "potato", "rice", "salmon", "shrimp", "tomato",
                ))
                extracted_text = extract_text(image_path, max_variants=1 if fast_ocr else 2)
            except RuntimeError as exc:
                ocr_error = str(exc)
                extracted_text = ""

        extracted_text_for_resolve = "" if is_ocr_noise(extracted_text) else extracted_text

        query_text, detection_method, image_details = resolve_query_from_image(
            image_path,
            extracted_text_for_resolve,
            filename_hint=filename,
            detection_mode=detection_mode,
        )
        if ocr_error:
            image_details["ocr_error"] = ocr_error
        image_details["detection_mode"] = detection_mode
        # Keep response lean — no top-guess list for UI
        image_details.pop("vision_top", None)
        image_details.pop("imagenet_hints", None)

        with get_connection() as conn:
            execute(
                conn,
                "INSERT INTO uploads (user_id, filename, extracted_text) VALUES (%s, %s, %s)",
                (request.user["id"], filename, extracted_text or query_text),
            )

        try:
            with get_connection() as conn:
                if detection_method == "ocr_recipe" and extracted_text.strip():
                    food_data, payload, detection_method, upload_details = resolve_ocr_upload(
                        extracted_text,
                        conn,
                        quantity,
                        unit,
                        expiry_date,
                    )
                elif query_text.strip():
                    food_data = resolve_food(query_text, conn)
                    payload = build_inventory_payload(food_data, quantity, unit, expiry_date)
                    if detection_method == "image_classification":
                        payload["source"] = "image_classifier"
                    upload_details = {}
                else:
                    if detection_mode == "ocr":
                        raise ValueError(
                            "OCR could not read a clear food name. "
                            "Try a clearer label photo, or switch to Image classifier."
                        )
                    if detection_mode == "classifier":
                        raise ValueError(
                            "Image classifier could not detect the food. "
                            "Try a clearer food photo, or switch to OCR for labels."
                        )
                    raise ValueError(
                        "Could not detect food from the image. "
                        "Try a clearer photo of the food or product label, or enter the food name manually."
                    )
                image_details = {**image_details, **upload_details}
                item = create_inventory_item(conn, request.user["id"], payload)
        except ValueError as exc:
            return jsonify({
                "error": str(exc),
                "extracted_text": extracted_text,
                **image_details,
            }), 400

        return jsonify({
            "food_data": food_data,
            "inventory_item": item,
            "extracted_text": extracted_text,
            "search_query": food_data["food_name"],
            "detection_method": detection_method,
            "image_analysis": image_details,
        }), 201

    if not query_text.strip():
        return jsonify({"error": "Provide food_name, query text, or a food image"}), 400

    with get_connection() as conn:
        food_data = resolve_food(query_text, conn)
        payload = build_inventory_payload(food_data, quantity, unit, expiry_date)
        item = create_inventory_item(conn, request.user["id"], payload)

    return jsonify({
        "food_data": food_data,
        "inventory_item": item,
        "extracted_text": extracted_text,
        "search_query": query_text,
        "detection_method": detection_method,
        "image_analysis": image_details,
    }), 201


@app.get("/api/expiration-alerts")
@require_auth
def expiration_alerts():
    with get_connection() as conn:
        rows = query_all(
            conn,
            """SELECT * FROM inventory
               WHERE user_id = %s AND (status = 'active' OR status IS NULL)
               ORDER BY expiry_date ASC""",
            (request.user["id"],),
        )
    alerts = []
    for row in rows:
        item = enrich_inventory_item(row)
        if item.get("expiry_alert") in ("urgent", "expired", "soon"):
            alerts.append(item)
    return jsonify(alerts)


@app.get("/api/food-items")
@require_auth
def food_items():
    return jsonify(catalog_for_api())


@app.get("/api/inventory")
@require_auth
def list_inventory():
    with get_connection() as conn:
        rows = query_all(conn, "SELECT * FROM inventory WHERE user_id = %s ORDER BY created_at DESC", (request.user["id"],))
    return jsonify([enrich_inventory_item(row) for row in rows])


@app.post("/api/inventory")
@require_auth
def add_inventory():
    data = request.get_json(force=True)
    try:
        with get_connection() as conn:
            item = create_inventory_item(conn, request.user["id"], data)
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 400
    return jsonify(item), 201


@app.patch("/api/inventory/<int:item_id>")
@require_auth
def update_inventory_status(item_id):
    data = request.get_json(force=True)
    status = data.get("status")
    if status not in ("active", "consumed", "expired"):
        return jsonify({"error": "status must be active, consumed, or expired"}), 400
    # Use server local date so UTC client clocks (toISOString) cannot shift "today".
    if status == "consumed":
        consumed_date = date.today().isoformat()
    else:
        consumed_date = None
    with get_connection() as conn:
        item = query_one(conn, "SELECT * FROM inventory WHERE id = %s AND user_id = %s", (item_id, request.user["id"]))
        if not item:
            return jsonify({"error": "Item not found"}), 404
        execute(
            conn,
            "UPDATE inventory SET status = %s, consumed_date = %s WHERE id = %s AND user_id = %s",
            (status, consumed_date, item_id, request.user["id"]),
        )
        updated = query_one(conn, "SELECT * FROM inventory WHERE id = %s", (item_id,))
    return jsonify(enrich_inventory_item(updated))


@app.delete("/api/inventory/<int:item_id>")
@require_auth
def delete_inventory(item_id):
    with get_connection() as conn:
        item = query_one(conn, "SELECT id FROM inventory WHERE id = %s AND user_id = %s", (item_id, request.user["id"]))
        if not item:
            return jsonify({"error": "Item not found"}), 404
        execute(conn, "DELETE FROM inventory WHERE id = %s AND user_id = %s", (item_id, request.user["id"]))
    return jsonify({"deleted": item_id})


@app.post("/api/uploads/analyze")
@require_auth
def analyze_upload():
    if "image" not in request.files:
        return jsonify({"error": "Upload an image file"}), 400
    image = request.files["image"]
    filename = f"{uuid4().hex}_{secure_filename(image.filename)}"
    path = Path(Config.UPLOAD_FOLDER) / filename
    path.parent.mkdir(parents=True, exist_ok=True)
    image.save(path)
    try:
        text = extract_text(path)
    except RuntimeError as exc:
        return jsonify({"error": str(exc)}), 400
    items = parse_food_items(text, image.filename)
    with get_connection() as conn:
        execute(
            conn,
            "INSERT INTO uploads (user_id, filename, extracted_text) VALUES (%s, %s, %s)",
            (request.user["id"], filename, text),
        )
    return jsonify({"filename": filename, "extracted_text": text, "items": items})


@app.post("/api/uploads/confirm")
@require_auth
def confirm_upload_items():
    data = request.get_json(force=True)
    saved = []
    with get_connection() as conn:
        for item in data.get("items", []):
            payload = dict(item)
            payload["source"] = "image_upload"
            saved.append(create_inventory_item(conn, request.user["id"], payload))
    return jsonify(saved), 201


@app.post("/api/inventory/from-receipt")
@require_auth
def inventory_from_receipt():
    """Scan a grocery receipt photo (OCR CV) and propose inventory items for confirmation."""
    if "image" not in request.files:
        return jsonify({"error": "Upload a receipt image file"}), 400
    if not tesseract_available():
        return jsonify({
            "error": "Tesseract OCR is required for receipt scanning. "
                     "Install it with: winget install UB-Mannheim.TesseractOCR"
        }), 400

    image = request.files["image"]
    default_quantity = float(request.form.get("quantity") or 250)
    expiry_date = request.form.get("expiry_date") or None
    filename = f"{uuid4().hex}_{secure_filename(image.filename)}"
    path = Path(Config.UPLOAD_FOLDER) / filename
    path.parent.mkdir(parents=True, exist_ok=True)
    image.save(path)

    try:
        analysis = analyze_receipt_image(path, default_quantity=default_quantity)
    except RuntimeError as exc:
        return jsonify({"error": str(exc)}), 400

    extracted_text = analysis.get("extracted_text") or ""
    with get_connection() as conn:
        execute(
            conn,
            "INSERT INTO uploads (user_id, filename, extracted_text) VALUES (%s, %s, %s)",
            (request.user["id"], filename, extracted_text),
        )
        proposed = []
        for item in analysis.get("items") or []:
            try:
                food_data = resolve_food(item["food_name"], conn)
                payload = build_inventory_payload(
                    food_data,
                    item.get("quantity") or default_quantity,
                    item.get("unit"),
                    expiry_date,
                )
                payload["source"] = "receipt"
                payload["selected"] = True
                payload["matched_from"] = item.get("matched_from")
                payload["storage_tip"] = item.get("storage_tip")
                proposed.append(payload)
            except ValueError:
                # Keep catalog match even if nutrition lookup is weak
                proposed.append({
                    "food_name": item["food_name"],
                    "category": item.get("category") or "Other",
                    "quantity": item.get("quantity") or default_quantity,
                    "unit": item.get("unit") or "g",
                    "carbon_kg": item.get("carbon_kg") or 1.0,
                    "expiry_date": expiry_date,
                    "status": "active",
                    "source": "receipt",
                    "selected": True,
                    "matched_from": item.get("matched_from"),
                    "storage_tip": item.get("storage_tip"),
                })

    if not proposed:
        return jsonify({
            "error": "No known foods found on this receipt. "
                     "Try a clearer photo, or enter foods manually.",
            "extracted_text": extracted_text,
            "filename": filename,
            "items": [],
            "detection_method": "receipt_ocr",
        }), 400

    return jsonify({
        "filename": filename,
        "extracted_text": extracted_text,
        "items": proposed,
        "item_count": len(proposed),
        "detection_method": "receipt_ocr",
        "message": "Review and confirm items to add them to inventory.",
    })


@app.post("/api/inventory/from-receipt/confirm")
@require_auth
def confirm_receipt_items():
    """Bulk-create inventory rows from a confirmed receipt scan."""
    data = request.get_json(force=True) or {}
    raw_items = data.get("items") or []
    expiry_date = data.get("expiry_date") or None
    selected = [
        item for item in raw_items
        if item.get("selected", True) and (item.get("food_name") or "").strip()
    ]
    if not selected:
        return jsonify({"error": "Select at least one food item to add"}), 400

    saved = []
    errors = []
    with get_connection() as conn:
        for item in selected:
            try:
                food_name = item["food_name"].strip()
                try:
                    food_data = resolve_food(food_name, conn)
                    payload = build_inventory_payload(
                        food_data,
                        item.get("quantity") or 250,
                        item.get("unit"),
                        item.get("expiry_date") or expiry_date,
                    )
                except ValueError:
                    payload = {
                        "food_name": food_name,
                        "category": item.get("category") or "Other",
                        "quantity": item.get("quantity") or 1,
                        "unit": item.get("unit") or "g",
                        "carbon_kg": item.get("carbon_kg") or item.get("carbon_total") or 1.0,
                        "calories_total": item.get("calories_total"),
                        "carbon_total": item.get("carbon_total") or item.get("carbon_kg"),
                        "expiry_date": item.get("expiry_date") or expiry_date,
                        "status": "active",
                    }
                payload["source"] = "receipt"
                saved.append(create_inventory_item(conn, request.user["id"], payload))
            except Exception as exc:
                errors.append({"food_name": item.get("food_name"), "error": str(exc)})

    return jsonify({
        "inventory_items": saved,
        "saved_count": len(saved),
        "errors": errors,
        "detection_method": "receipt_ocr",
    }), 201


@app.post("/api/barcode/lookup")
@require_auth
def barcode_lookup():
    """Resolve a scanned barcode to a draft inventory item (local CSV then OFF)."""
    data = request.get_json(force=True) or {}
    barcode = data.get("barcode") or data.get("code") or ""
    quantity = float(data.get("quantity") or 250)
    unit = data.get("unit") or None
    expiry_date = data.get("expiry_date") or None

    try:
        with get_connection() as conn:
            result = resolve_barcode(
                barcode,
                conn,
                quantity=quantity,
                unit=unit,
                expiry_date=expiry_date,
            )
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 400

    return jsonify({
        **result,
        "detection_method": "barcode",
    })


@app.post("/api/inventory/from-barcode/confirm")
@require_auth
def confirm_barcode_items():
    """Bulk-create inventory rows from confirmed barcode scans."""
    data = request.get_json(force=True) or {}
    raw_items = data.get("items") or []
    expiry_date = data.get("expiry_date") or None
    selected = [
        item for item in raw_items
        if item.get("selected", True) and (item.get("food_name") or "").strip()
    ]
    if not selected:
        return jsonify({"error": "Select at least one food item to add"}), 400

    saved = []
    errors = []
    with get_connection() as conn:
        for item in selected:
            try:
                food_name = item["food_name"].strip()
                try:
                    food_data = resolve_food(food_name, conn)
                    payload = build_inventory_payload(
                        food_data,
                        item.get("quantity") or 250,
                        item.get("unit"),
                        item.get("expiry_date") or expiry_date,
                    )
                except ValueError:
                    payload = {
                        "food_name": food_name,
                        "category": item.get("category") or "Other",
                        "quantity": item.get("quantity") or 1,
                        "unit": item.get("unit") or "g",
                        "carbon_kg": item.get("carbon_kg") or item.get("carbon_total") or 1.0,
                        "calories_total": item.get("calories_total"),
                        "carbon_total": item.get("carbon_total") or item.get("carbon_kg"),
                        "expiry_date": item.get("expiry_date") or expiry_date,
                        "status": "active",
                    }
                payload["source"] = "barcode"
                saved.append(create_inventory_item(conn, request.user["id"], payload))
            except Exception as exc:
                errors.append({"food_name": item.get("food_name"), "error": str(exc)})

    return jsonify({
        "inventory_items": saved,
        "saved_count": len(saved),
        "errors": errors,
        "detection_method": "barcode",
    }), 201


@app.route("/api/ai/recipes", methods=["GET", "POST"])
@require_auth
def ai_recipes():
    """Generate waste-reducing recipes from inventory via free Gemini API."""
    force = False
    if request.method == "POST":
        body = request.get_json(silent=True) or {}
        force = bool(body.get("force"))
    else:
        force = request.args.get("force", "").lower() in ("1", "true", "yes")

    with get_connection() as conn:
        rows = query_all(
            conn,
            """SELECT * FROM inventory
               WHERE user_id = %s AND (status = 'active' OR status IS NULL)
               ORDER BY expiry_date ASC""",
            (request.user["id"],),
        )
    items = [enrich_inventory_item(row) for row in rows]
    result = generate_recipes_and_tips(items, force=force)
    return jsonify(result), 200


@app.route("/api/ai/recommendations", methods=["GET", "POST"])
@require_auth
def ai_recommendations():
    """Gemini waste-reduction recommendations for the dashboard."""
    force = False
    if request.method == "POST":
        body = request.get_json(silent=True) or {}
        force = bool(body.get("force"))
    else:
        force = request.args.get("force", "").lower() in ("1", "true", "yes")

    with get_connection() as conn:
        rows = query_all(
            conn,
            """SELECT * FROM inventory
               WHERE user_id = %s AND (status = 'active' OR status IS NULL)
               ORDER BY expiry_date ASC""",
            (request.user["id"],),
        )
    items = [enrich_inventory_item(row) for row in rows]
    result = generate_recommendations(items, force=force)
    return jsonify(result), 200


@app.get("/api/dashboard")
@require_auth
def dashboard():
    with get_connection() as conn:
        items = query_all(conn, "SELECT * FROM inventory WHERE user_id = %s ORDER BY created_at DESC", (request.user["id"],))
        user = query_one(conn, "SELECT daily_calorie_goal FROM users WHERE id = %s", (request.user["id"],))
    items = [enrich_inventory_item(item) for item in items]
    summary = build_analytics_summary(items)
    extras = build_dashboard_extras(items, user.get("daily_calorie_goal"))
    categories = {}
    for item in items:
        categories[item["category"]] = categories.get(item["category"], 0) + float(item.get("carbon_total") or item.get("carbon_kg") or 0)

    # Fast path: rules or cached Gemini only (no live Gemini wait on page load)
    tips, tip_meta = enrich_dashboard_recommendations(items, allow_network=False)

    alerts = [
        item for item in items
        if (item.get("status") or "active") == "active"
        and item.get("expiry_alert") in ("urgent", "expired", "soon")
    ]
    alerts.sort(key=lambda row: row.get("expiry_date") or "")

    return jsonify({
        "total_items": len(items),
        "total_carbon": round(sum(float(item.get("carbon_total") or item.get("carbon_kg") or 0) for item in items), 2),
        "urgent_items": len([item for item in items if item.get("expiry_alert") in ("expired", "urgent")]),
        "saved_tree_equivalent": round(summary["total_carbon_saved"] / 21.77, 2),
        "category_carbon": [{"category": key, "carbon": round(value, 2)} for key, value in categories.items()],
        "recent_items": items[:6],
        "expiration_alerts": alerts,
        "recommendations": tips,
        "recommendation_source": tip_meta.get("source"),
        "recommendation_message": tip_meta.get("message"),
        "recommendation_model": tip_meta.get("model"),
        "gemini_api": gemini_configured(),
        "analytics_summary": summary,
        **extras,
    })


@app.get("/api/analytics")
@require_auth
def analytics_summary():
    with get_connection() as conn:
        items = query_all(conn, "SELECT * FROM inventory WHERE user_id = %s", (request.user["id"],))
    items = [enrich_inventory_item(item) for item in items]
    return jsonify(build_analytics_summary(items))


@app.get("/api/analytics/weekly")
@require_auth
def analytics_weekly():
    with get_connection() as conn:
        items = query_all(conn, "SELECT * FROM inventory WHERE user_id = %s", (request.user["id"],))
    return jsonify(build_weekly_metrics([enrich_inventory_item(item) for item in items]))


@app.get("/api/analytics/monthly")
@require_auth
def analytics_monthly():
    with get_connection() as conn:
        items = query_all(conn, "SELECT * FROM inventory WHERE user_id = %s", (request.user["id"],))
    return jsonify(build_monthly_metrics([enrich_inventory_item(item) for item in items]))


@app.get("/api/analytics/waste-categories")
@require_auth
def analytics_waste_categories():
    with get_connection() as conn:
        items = query_all(conn, "SELECT * FROM inventory WHERE user_id = %s", (request.user["id"],))
    return jsonify(build_waste_categories([enrich_inventory_item(item) for item in items]))


@app.get("/api/analytics/insights")
@require_auth
def analytics_insights():
    with get_connection() as conn:
        items = query_all(conn, "SELECT * FROM inventory WHERE user_id = %s", (request.user["id"],))
    items = [enrich_inventory_item(item) for item in items]
    summary = build_analytics_summary(items)
    monthly = build_monthly_metrics(items)
    waste = build_waste_categories(items)
    return jsonify({"insights": build_insights(summary, monthly, waste), **summary})


@app.get("/api/admin/summary")
@require_admin
def admin_summary():
    with get_connection() as conn:
        users = query_one(conn, "SELECT COUNT(*) AS count FROM users")
        admins = query_one(conn, "SELECT COUNT(*) AS count FROM users WHERE role = %s", ("admin",))
        inventory = query_one(conn, "SELECT COUNT(*) AS count FROM inventory")
        uploads = query_one(conn, "SELECT COUNT(*) AS count FROM uploads")
        items = query_all(conn, "SELECT * FROM inventory")
    enriched = [enrich_inventory_item(item) for item in items]
    summary = build_analytics_summary(enriched)
    status_counts = {"active": 0, "expired": 0, "consumed": 0}
    for item in enriched:
        status = item.get("status") or "active"
        if status in status_counts:
            status_counts[status] += 1
    return jsonify({
        "users": users["count"],
        "admin_users": admins["count"],
        "inventory_items": inventory["count"],
        "uploads": uploads["count"],
        "active_items": status_counts["active"],
        "expired_items": status_counts["expired"],
        "consumed_items": status_counts["consumed"],
        **summary,
    })


@app.get("/api/admin/users")
@require_admin
def admin_list_users():
    with get_connection() as conn:
        users = query_all(
            conn,
            """SELECT u.id, u.name, u.email, u.role, u.age, u.gender, u.weight_kg, u.height_cm,
                      u.activity_level, u.daily_calorie_goal, u.account_status, u.created_at,
                      COUNT(i.id) AS inventory_count
               FROM users u
               LEFT JOIN inventory i ON i.user_id = u.id
               GROUP BY u.id, u.name, u.email, u.role, u.age, u.gender, u.weight_kg, u.height_cm,
                        u.activity_level, u.daily_calorie_goal, u.account_status, u.created_at
               ORDER BY u.created_at DESC, u.id DESC""",
        )
    return jsonify(users)


@app.post("/api/admin/users")
@require_admin
def admin_create_user():
    data = request.get_json(force=True)
    name = data.get("name", "").strip()
    email = data.get("email", "").strip().lower()
    password = data.get("password", "")
    try:
        role = validate_role(data.get("role", "user"))
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 400
    if not name or not email or len(password) < 6:
        return jsonify({"error": "Name, email, and a 6 character password are required"}), 400
    try:
        profile_values = {
            "age": optional_int(data.get("age")),
            "gender": data.get("gender") or None,
            "weight_kg": optional_float(data.get("weight_kg")),
            "height_cm": optional_float(data.get("height_cm")),
            "activity_level": data.get("activity_level") or None,
            "daily_calorie_goal": optional_int(data.get("daily_calorie_goal")),
        }
    except ValueError:
        return jsonify({"error": "Profile numbers must be valid"}), 400
    with get_connection() as conn:
        if query_one(conn, "SELECT id FROM users WHERE email = %s", (email,)):
            return jsonify({"error": "Email is already registered"}), 409
        if query_one(conn, "SELECT id FROM users WHERE name = %s", (name,)):
            return jsonify({"error": "Name is already registered"}), 409
        cursor = execute(
            conn,
            """INSERT INTO users
               (name, email, password_hash, role, age, gender, weight_kg, height_cm, activity_level, daily_calorie_goal)
               VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)""",
            (
                name,
                email,
                generate_password_hash(password),
                role,
                profile_values["age"],
                profile_values["gender"],
                profile_values["weight_kg"],
                profile_values["height_cm"],
                profile_values["activity_level"],
                profile_values["daily_calorie_goal"],
            ),
        )
        user = admin_user_row(conn, cursor.lastrowid)
    return jsonify(user), 201


@app.put("/api/admin/users/<int:user_id>")
@require_admin
def admin_update_user(user_id):
    data = request.get_json(force=True)
    with get_connection() as conn:
        existing = query_one(conn, "SELECT id, name, email, role FROM users WHERE id = %s", (user_id,))
        if not existing:
            return jsonify({"error": "User not found"}), 404
        updates = {}
        if "name" in data:
            name = data.get("name", "").strip()
            if not name:
                return jsonify({"error": "Name is required"}), 400
            duplicate = query_one(conn, "SELECT id FROM users WHERE name = %s AND id <> %s", (name, user_id))
            if duplicate:
                return jsonify({"error": "Name is already registered"}), 409
            updates["name"] = name
        if "email" in data:
            email = data.get("email", "").strip().lower()
            if not email:
                return jsonify({"error": "Email is required"}), 400
            duplicate = query_one(conn, "SELECT id FROM users WHERE email = %s AND id <> %s", (email, user_id))
            if duplicate:
                return jsonify({"error": "Email is already registered"}), 409
            updates["email"] = email
        if "role" in data:
            try:
                role = validate_role(data.get("role"))
            except ValueError as exc:
                return jsonify({"error": str(exc)}), 400
            if existing["role"] == "admin" and role != "admin" and count_admins(conn) <= 1:
                return jsonify({"error": "At least one admin account is required"}), 400
            if user_id == request.user["id"] and role != "admin":
                return jsonify({"error": "You cannot remove your own admin role"}), 400
            updates["role"] = role
        if "account_status" in data:
            account_status = data.get("account_status")
            if account_status not in ("active", "banned"):
                return jsonify({"error": "account_status must be active or banned"}), 400
            if user_id == request.user["id"] and account_status == "banned":
                return jsonify({"error": "You cannot ban your own account"}), 400
            updates["account_status"] = account_status
        profile_fields = {
            "age": optional_int,
            "gender": lambda value: value or None,
            "weight_kg": optional_float,
            "height_cm": optional_float,
            "activity_level": lambda value: value or None,
            "daily_calorie_goal": optional_int,
        }
        for field, caster in profile_fields.items():
            if field in data:
                try:
                    updates[field] = caster(data.get(field))
                except ValueError:
                    return jsonify({"error": "Profile numbers must be valid"}), 400
        if data.get("password"):
            if len(data["password"]) < 6:
                return jsonify({"error": "Password must be at least 6 characters"}), 400
            updates["password_hash"] = generate_password_hash(data["password"])
        if updates:
            set_clause = ", ".join(f"{field} = %s" for field in updates)
            execute(conn, f"UPDATE users SET {set_clause} WHERE id = %s", list(updates.values()) + [user_id])
        user = admin_user_row(conn, user_id)
    return jsonify(user)


@app.delete("/api/admin/users/<int:user_id>")
@require_admin
def admin_delete_user(user_id):
    if user_id == request.user["id"]:
        return jsonify({"error": "You cannot delete your own admin account"}), 400
    with get_connection() as conn:
        existing = query_one(conn, "SELECT id, role FROM users WHERE id = %s", (user_id,))
        if not existing:
            return jsonify({"error": "User not found"}), 404
        if existing["role"] == "admin" and count_admins(conn) <= 1:
            return jsonify({"error": "At least one admin account is required"}), 400
        execute(conn, "DELETE FROM uploads WHERE user_id = %s", (user_id,))
        execute(conn, "DELETE FROM inventory WHERE user_id = %s", (user_id,))
        execute(conn, "DELETE FROM users WHERE id = %s", (user_id,))
    return jsonify({"deleted": user_id})


@app.get("/api/admin/items")
@require_admin
def admin_list_items():
    with get_connection() as conn:
        items = query_all(
            conn,
            """SELECT i.*, u.name AS user_name, u.email AS user_email
               FROM inventory i
               LEFT JOIN users u ON u.id = i.user_id
               ORDER BY i.created_at DESC, i.id DESC""",
        )
    return jsonify([enrich_inventory_item(item) for item in items])


@app.post("/api/admin/items")
@require_admin
def admin_create_item():
    data = request.get_json(force=True)
    try:
        user_id = int(data.get("user_id"))
    except (TypeError, ValueError):
        return jsonify({"error": "A valid user_id is required"}), 400
    try:
        with get_connection() as conn:
            if not query_one(conn, "SELECT id FROM users WHERE id = %s", (user_id,)):
                return jsonify({"error": "User not found"}), 404
            item = create_inventory_item(conn, user_id, data)
            created = admin_item_row(conn, item["id"])
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 400
    return jsonify(created), 201


@app.put("/api/admin/items/<int:item_id>")
@require_admin
def admin_update_item(item_id):
    data = request.get_json(force=True)
    with get_connection() as conn:
        existing = query_one(conn, "SELECT * FROM inventory WHERE id = %s", (item_id,))
        if not existing:
            return jsonify({"error": "Item not found"}), 404
        try:
            user_id = int(data.get("user_id", existing["user_id"]))
        except (TypeError, ValueError):
            return jsonify({"error": "A valid user_id is required"}), 400
        if not query_one(conn, "SELECT id FROM users WHERE id = %s", (user_id,)):
            return jsonify({"error": "User not found"}), 404

        food_name = (data.get("food_name", existing["food_name"]) or "").strip()
        category = data.get("category", existing["category"]) or "Uncategorized"
        if not food_name:
            return jsonify({"error": "Food name is required"}), 400
        try:
            normalized = normalize_quantity_input(
                data.get("quantity", existing["quantity"]),
                data.get("unit", existing["unit"]),
                category,
                food_name,
            )
            status = data.get("status", existing.get("status") or "active")
            if status not in ("active", "consumed", "expired"):
                return jsonify({"error": "status must be active, consumed, or expired"}), 400
            nutrition = lookup_nutrition_for_name(food_name, conn)
            if "carbon_total" in data and data.get("carbon_total") not in (None, ""):
                carbon_total = round(float(data.get("carbon_total")), 3)
                carbon_kg = carbon_total
            elif nutrition:
                carbon_kg = round((normalized["quantity_grams"] / 100) * float(nutrition["carbon_footprint_kgCO2e"]), 3)
                carbon_total = carbon_kg
            else:
                carbon_kg = round(float(existing.get("carbon_kg") or 1.0), 3)
                carbon_total = carbon_kg
            if "calories_total" in data and data.get("calories_total") not in (None, ""):
                calories_total = optional_int(data.get("calories_total"))
            else:
                calories_total = (
                    int(round(float(nutrition["calories_per_100g"]) * float(normalized["quantity_grams"]) / 100))
                    if nutrition
                    else existing.get("calories_total")
                )
        except ValueError as exc:
            return jsonify({"error": str(exc)}), 400

        execute(
            conn,
            """UPDATE inventory
               SET user_id = %s, food_name = %s, category = %s,
                   quantity = %s, unit = %s, quantity_grams = %s, carbon_kg = %s, carbon_total = %s,
                   calories_total = %s, expiry_date = %s, consumed_date = %s, status = %s, source = %s
               WHERE id = %s""",
            (
                user_id,
                food_name,
                category,
                normalized["quantity"],
                normalized["unit"],
                normalized["quantity_grams"],
                carbon_kg,
                carbon_total,
                calories_total,
                data.get("expiry_date", existing.get("expiry_date")) or None,
                data.get("consumed_date", existing.get("consumed_date")) or None,
                status,
                data.get("source", existing.get("source") or "manual") or "manual",
                item_id,
            ),
        )
        item = admin_item_row(conn, item_id)
    return jsonify(item)


@app.delete("/api/admin/items/<int:item_id>")
@require_admin
def admin_delete_item(item_id):
    with get_connection() as conn:
        existing = query_one(conn, "SELECT id FROM inventory WHERE id = %s", (item_id,))
        if not existing:
            return jsonify({"error": "Item not found"}), 404
        execute(conn, "DELETE FROM inventory WHERE id = %s", (item_id,))
    return jsonify({"deleted": item_id})


def safe_init_db():
    try:
        init_db()
    except RuntimeError as exc:
        if Config.DB_DRIVER != "mysql":
            raise
        print(f"{exc}. Falling back to SQLite preview database.")
        Config.DB_DRIVER = "sqlite"
        app.config["DB_DRIVER"] = "sqlite"
        init_db()
    try:
        Config.avatar_dir()
    except Exception:
        pass


if __name__ == "__main__":
    safe_init_db()
    app.run(host="0.0.0.0", port=5000, debug=True)
