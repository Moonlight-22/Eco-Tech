import os
from pathlib import Path


def _load_dotenv():
    """Load ecotech_backend/.env into os.environ if present (no extra dependency)."""
    env_path = Path(__file__).resolve().parent / ".env"
    if not env_path.exists():
        return
    for raw in env_path.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        key = key.strip()
        value = value.strip().strip('"').strip("'")
        if key and key not in os.environ:
            os.environ[key] = value


_load_dotenv()


class Config:
    SECRET_KEY = os.getenv("ECOTECH_SECRET_KEY", "dev-secret-change-me")
    FRONTEND_ORIGIN = os.getenv("ECOTECH_FRONTEND_ORIGIN", "http://localhost:5173")
    DB_DRIVER = os.getenv("ECOTECH_DB_DRIVER", "mysql").lower()
    MYSQL_HOST = os.getenv("MYSQL_HOST", "localhost")
    MYSQL_PORT = int(os.getenv("MYSQL_PORT", "3306"))
    MYSQL_USER = os.getenv("MYSQL_USER", "root")
    MYSQL_PASSWORD = os.getenv("MYSQL_PASSWORD", "")
    MYSQL_DATABASE = os.getenv("MYSQL_DATABASE", "ecotech")
    SQLITE_PATH = os.getenv("ECOTECH_SQLITE_PATH", "ecotech_dev.sqlite3")
    UPLOAD_FOLDER = os.getenv("ECOTECH_UPLOAD_FOLDER", "uploads")
    AVATAR_FOLDER = os.getenv("ECOTECH_AVATAR_FOLDER", "")
    TESSERACT_CMD = os.getenv("TESSERACT_CMD", "")
    MAX_CONTENT_LENGTH = 8 * 1024 * 1024
    # Free Google AI Studio key: https://aistudio.google.com/apikey
    GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")
    GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-flash-lite-latest")

    @staticmethod
    def avatar_dir():
        base = Config.AVATAR_FOLDER or str(Path(Config.UPLOAD_FOLDER) / "avatars")
        path = Path(base)
        path.mkdir(parents=True, exist_ok=True)
        return path
