from datetime import datetime, timedelta, timezone

import os

import jwt
from sqlalchemy import select
from pwdlib import PasswordHash

from .config import MINUTES, PRODUCTION, SECRET
from .models import User

passwords = PasswordHash.recommended()


def issue(user_id):
    expires = datetime.now(timezone.utc) + timedelta(minutes=MINUTES)
    return jwt.encode({"sub": str(user_id), "exp": expires}, SECRET, algorithm="HS256")


def subject(token):
    claims = jwt.decode(token, SECRET, algorithms=["HS256"], options={"require": ["exp", "sub"]})
    return int(claims["sub"])


SEED_ROLES = {"admin": "Admin", "teller1": "Teller", "teller2": "Teller"}


def seed_credentials():
    credentials = {}
    for username in SEED_ROLES:
        key = username.upper() + "_PASSWORD"
        value = os.getenv(key, "")
        if PRODUCTION:
            classes = sum(any(check(c) for c in value) for check in
                          (str.isupper, str.islower, str.isdigit, lambda c: not c.isalnum()))
            if (not 16 <= len(value) <= 128 or any(c.isspace() for c in value)
                    or classes < 3 or len(set(value)) < 8
                    or "demobank" in value.lower() or value == SECRET
                    or value in credentials.values()):
                raise RuntimeError(f"Missing, weak or reused {key}. See README for requirements.")
        else:
            value = value or "DemoBank!42"
            if not 8 <= len(value) <= 128:
                raise RuntimeError(f"{key} must be 8 to 128 characters")
        credentials[username] = value
    return credentials


def verify_production_users(db):
    """Fail closed if startup skipped seeding or the database has unexpected users."""
    credentials = seed_credentials()
    users = {user.username: user for user in db.scalars(select(User))}
    if (users.keys() != SEED_ROLES.keys()
            or any(users[name].role != role or not passwords.verify(credentials[name], users[name].password_hash)
                   for name, role in SEED_ROLES.items())):
        raise RuntimeError("Production users do not match the configured seed accounts")
