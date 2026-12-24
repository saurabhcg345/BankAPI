import os
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[1]
load_dotenv(ROOT / ".env")
SECRET = os.getenv("JWT_SECRET", "")
MINUTES = int(os.getenv("TOKEN_MINUTES", "60"))
if len(SECRET) < 32 or MINUTES <= 0:
    raise RuntimeError("Configure JWT_SECRET (32+ characters) and positive TOKEN_MINUTES in .env")

