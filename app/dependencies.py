from typing import Annotated

import jwt
from fastapi import Depends, HTTPException, Query, Request
from fastapi.security import HTTPBearer
from sqlalchemy.orm import Session

from .database import writer
from .models import User
from .security import subject


def session(request: Request):
    engine = request.app.state.engine
    with (Session(engine) if request.method == "GET" else writer(engine)) as db:
        yield db


DB = Annotated[Session, Depends(session)]


def current(db: DB, credentials=Depends(HTTPBearer(auto_error=False))):
    if credentials:
        try:
            user = db.get(User, subject(credentials.credentials))
            if user:
                return user
        except (jwt.InvalidTokenError, ValueError):
            pass
    raise HTTPException(401, "Missing, invalid or expired token", headers={"WWW-Authenticate": "Bearer"})


def admin(user=Depends(current)):
    if user.role != "Admin":
        raise HTTPException(403, "Admin role required")


def get(db, model, key):
    obj = db.get(model, key)
    if obj is None:
        raise HTTPException(404, f"{model.__name__} not found")
    return obj


def save(db, obj):
    db.add(obj)
    db.commit()
    return obj


def pagination(page: int = Query(1, ge=1, le=100000000), size: int = Query(20, ge=1, le=100)):
    return slice((page - 1) * size, page * size)


Page = Annotated[slice, Depends(pagination)]


def listing(db, query, page):
    return db.scalars(query.slice(page.start, page.stop)).all()
