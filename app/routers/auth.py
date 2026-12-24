from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select

from ..config import PRODUCTION
from ..dependencies import DB, current, save
from ..models import User
from ..schemas import Login, Profile, Token
from ..security import issue, passwords

router = APIRouter(prefix="/auth", tags=["Authentication"])


def register(data: Login, db: DB):
    """Create a Teller. Usernames are case insensitive."""
    return save(db, User(username=data.username.lower(), password_hash=passwords.hash(data.password)))


if not PRODUCTION:
    router.add_api_route("/register", register, methods=["POST"], response_model=Profile, status_code=201)


@router.post("/login", response_model=Token)
def login(data: Login, db: DB):
    """Exchange JSON credentials for a bearer JWT."""
    user = db.scalar(select(User).where(User.username == data.username.lower()))
    if not user or not passwords.verify(data.password, user.password_hash):
        raise HTTPException(401, "Invalid credentials", headers={"WWW-Authenticate": "Bearer"})
    return Token(access_token=issue(user.id))


@router.get("/me", response_model=Profile)
def me(user=Depends(current)):
    """Read the signed-in user's current role."""
    return user
