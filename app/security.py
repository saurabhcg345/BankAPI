from datetime import datetime, timedelta, timezone

import jwt
from pwdlib import PasswordHash

from .config import MINUTES, SECRET

passwords = PasswordHash.recommended()


def issue(user_id):
    expires = datetime.now(timezone.utc) + timedelta(minutes=MINUTES)
    return jwt.encode({"sub": str(user_id), "exp": expires}, SECRET, algorithm="HS256")


def subject(token):
    claims = jwt.decode(token, SECRET, algorithms=["HS256"], options={"require": ["exp", "sub"]})
    return int(claims["sub"])
