import os
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[1]
# Never fill missing hosted secrets from a developer's .env file.
if not os.getenv("RENDER") and os.getenv("APP_ENV", "").strip().lower() != "production":
    load_dotenv(ROOT / ".env")

MODE = os.getenv("APP_ENV", "development").strip().lower()
if MODE not in {"development", "local", "test", "production"}:
    raise RuntimeError("Invalid APP_ENV")
PRODUCTION = MODE == "production"
if os.getenv("RENDER") and not PRODUCTION:
    raise RuntimeError("Set APP_ENV=production on Render")

DATABASE = ROOT / ("bank.production.db" if PRODUCTION else "bank.db")
SECRET = os.getenv("JWT_SECRET", "")
if PRODUCTION and len(set(SECRET)) < 12:
    raise RuntimeError("Supply a randomly generated JWT_SECRET")
MINUTES = int(os.getenv("TOKEN_MINUTES", "60"))
if len(SECRET.strip()) < 32 or MINUTES <= 0:
    raise RuntimeError("Configure JWT_SECRET (32+ characters) and positive TOKEN_MINUTES")

