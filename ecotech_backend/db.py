import sqlite3
from contextlib import contextmanager
from datetime import date, datetime
from decimal import Decimal
from pathlib import Path

import mysql.connector
from werkzeug.security import generate_password_hash

from config import Config


def mysql_config():
    return {
        "host": Config.MYSQL_HOST,
        "port": Config.MYSQL_PORT,
        "user": Config.MYSQL_USER,
        "password": Config.MYSQL_PASSWORD,
        "database": Config.MYSQL_DATABASE,
    }


@contextmanager
def get_connection():
    if Config.DB_DRIVER == "sqlite":
        conn = sqlite3.connect(Config.SQLITE_PATH)
        conn.row_factory = sqlite3.Row
    else:
        conn = mysql.connector.connect(**mysql_config())
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()


def execute(conn, query, params=()):
    cursor = conn.cursor(dictionary=True) if Config.DB_DRIVER == "mysql" else conn.cursor()
    cursor.execute(query.replace("%s", "?") if Config.DB_DRIVER == "sqlite" else query, params)
    return cursor


def query_all(conn, query, params=()):
    cursor = execute(conn, query, params)
    rows = cursor.fetchall()
    return [normalize_row(dict(row)) for row in rows]


def query_one(conn, query, params=()):
    cursor = execute(conn, query, params)
    row = cursor.fetchone()
    return normalize_row(dict(row)) if row else None


def normalize_row(row):
    for key, value in list(row.items()):
        if isinstance(value, Decimal):
            row[key] = float(value)
        elif isinstance(value, (date, datetime)):
            row[key] = value.isoformat()
    return row


def init_db():
    Path(Config.UPLOAD_FOLDER).mkdir(parents=True, exist_ok=True)
    if Config.DB_DRIVER == "sqlite":
        with get_connection() as conn:
            execute(conn, """
                CREATE TABLE IF NOT EXISTS users (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT NOT NULL UNIQUE,
                    email TEXT NOT NULL UNIQUE,
                    password_hash TEXT NOT NULL,
                    role TEXT NOT NULL DEFAULT 'user',
                    age INTEGER,
                    gender TEXT,
                    weight_kg REAL,
                    height_cm REAL,
                    activity_level TEXT,
                    daily_calorie_goal INTEGER,
                    account_status TEXT NOT NULL DEFAULT 'active',
                    avatar_filename TEXT,
                    created_at TEXT DEFAULT CURRENT_TIMESTAMP
                )
            """)
            execute(conn, """
                CREATE TABLE IF NOT EXISTS inventory (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
                    food_name TEXT NOT NULL,
                    category TEXT NOT NULL,
                    quantity REAL NOT NULL DEFAULT 1,
                    unit TEXT NOT NULL DEFAULT 'item',
                    quantity_grams REAL,
                    carbon_kg REAL NOT NULL DEFAULT 0,
                    carbon_total REAL,
                    calories_total INTEGER,
                    expiry_date TEXT,
                    consumed_date TEXT,
                    status TEXT NOT NULL DEFAULT 'active',
                    source TEXT NOT NULL DEFAULT 'manual',
                    created_at TEXT DEFAULT CURRENT_TIMESTAMP
                )
            """)
            execute(conn, """
                CREATE TABLE IF NOT EXISTS uploads (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id INTEGER NOT NULL,
                    filename TEXT NOT NULL,
                    extracted_text TEXT,
                    created_at TEXT DEFAULT CURRENT_TIMESTAMP
                )
            """)
            upgrade_sqlite_schema(conn)
            ensure_single_admin(conn)
    else:
        try:
            mysql.connector.connect(
                host=Config.MYSQL_HOST,
                port=Config.MYSQL_PORT,
                user=Config.MYSQL_USER,
                password=Config.MYSQL_PASSWORD,
            ).close()
        except mysql.connector.Error as exc:
            raise RuntimeError(f"MySQL connection failed: {exc}") from exc

        with mysql.connector.connect(
            host=Config.MYSQL_HOST,
            port=Config.MYSQL_PORT,
            user=Config.MYSQL_USER,
            password=Config.MYSQL_PASSWORD,
        ) as root:
            cur = root.cursor()
            cur.execute(f"CREATE DATABASE IF NOT EXISTS {Config.MYSQL_DATABASE}")
            root.commit()

        schema_path = Path(__file__).resolve().parent / "schema.sql"
        with get_connection() as conn:
            for statement in schema_path.read_text().split(";"):
                statement = statement.strip()
                if statement and not statement.upper().startswith("CREATE DATABASE") and not statement.upper().startswith("USE"):
                    execute(conn, statement)
            upgrade_mysql_schema(conn)
            ensure_single_admin(conn)


def upgrade_sqlite_schema(conn):
    columns = {
        "users": [
            ("age", "INTEGER"),
            ("gender", "TEXT"),
            ("weight_kg", "REAL"),
            ("height_cm", "REAL"),
            ("activity_level", "TEXT"),
            ("daily_calorie_goal", "INTEGER"),
            ("account_status", "TEXT NOT NULL DEFAULT 'active'"),
            ("avatar_filename", "TEXT"),
        ],
        "inventory": [
            ("quantity_grams", "REAL"),
            ("carbon_total", "REAL"),
            ("calories_total", "INTEGER"),
            ("consumed_date", "TEXT"),
            ("status", "TEXT DEFAULT 'active'"),
        ],
    }
    for table, defs in columns.items():
        existing = {row[1] for row in execute(conn, f"PRAGMA table_info({table})").fetchall()}
        for name, ddl in defs:
            if name not in existing:
                execute(conn, f"ALTER TABLE {table} ADD COLUMN {name} {ddl}")


def upgrade_mysql_schema(conn):
    """Add missing columns on MySQL without failing if they already exist."""
    columns = {
        "users": [
            ("avatar_filename", "VARCHAR(255) NULL"),
        ],
    }
    for table, defs in columns.items():
        for name, ddl in defs:
            try:
                execute(conn, f"ALTER TABLE {table} ADD COLUMN {name} {ddl}")
            except Exception:
                pass


def ensure_single_admin(conn):
    admin = query_one(conn, "SELECT id FROM users WHERE name = %s", ("admin",))
    password_hash = generate_password_hash("admin")
    if admin:
        execute(
            conn,
            "UPDATE users SET email = %s, password_hash = %s, role = %s WHERE id = %s",
            ("admin@ecotech.local", password_hash, "admin", admin["id"]),
        )
    else:
        execute(
            conn,
            "INSERT INTO users (name, email, password_hash, role) VALUES (%s, %s, %s, %s)",
            ("admin", "admin@ecotech.local", password_hash, "admin"),
        )
