# Eco Tech Backend

Python Flask API for the Eco Tech household food inventory and carbon footprint system.

## Stack

- Python backend
- MySQL database
- Uploaded image OCR with `pytesseract`
- No Gemini API
- No camera input endpoint

## Setup

Create a MySQL database/user, then set environment variables as needed:

```powershell
$env:MYSQL_HOST="localhost"
$env:MYSQL_USER="root"
$env:MYSQL_PASSWORD="your-password"
$env:MYSQL_DATABASE="ecotech"
```

Run:

```powershell
python -m pip install -r requirements.txt
python app.py
```

For local testing without MySQL, set `ECOTECH_DB_DRIVER=sqlite`. If MySQL is not available during development, `app.py` falls back to SQLite preview mode so the backend can still run.
