from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from sqlalchemy import select
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError
from starlette.exceptions import HTTPException

from .config import DATABASE, PRODUCTION
from .database import Base, connect
from .dependencies import DB
from .routers import auth, banking
from .schemas import Error


def create_app(path):
    @asynccontextmanager
    async def lifespan(app):
        app.state.engine = connect(path)
        try:
            Base.metadata.create_all(app.state.engine)
            if PRODUCTION:
                from .security import verify_production_users
                with Session(app.state.engine) as db:
                    verify_production_users(db)
            yield
        finally:
            app.state.engine.dispose()

    api = FastAPI(title="BankAPI", version="1.0", lifespan=lifespan,
                  description="Educational INR sandbox. Login and paste the JWT into Authorize.")

    @api.exception_handler(RequestValidationError)
    async def validation(request, exc):
        messages = [f"{'.'.join(map(str, e['loc']))}: {e['msg']}" for e in exc.errors()]
        return JSONResponse({"detail": " | ".join(messages)}, 422)

    @api.exception_handler(HTTPException)
    async def http_error(request, exc):
        return JSONResponse({"detail": exc.detail}, exc.status_code, headers=exc.headers)

    @api.exception_handler(IntegrityError)
    async def conflict(request, exc):
        return JSONResponse({"detail": "Duplicate value or database constraint conflict"}, 409)

    @api.exception_handler(Exception)
    async def unexpected(request, exc):
        return JSONResponse({"detail": "Internal server error"}, 500)

    @api.get("/")
    def root() -> dict[str, str]:
        """Show service metadata."""
        return {"name": "BankAPI", "version": "1.0", "docs": "/docs"}

    @api.get("/health")
    def health(db: DB) -> dict[str, str]:
        """Check database connectivity."""
        db.scalar(select(1))
        return {"status": "ok"}

    for router in (auth.router, banking.router):
        api.include_router(router, prefix="/api/v1",
                           responses={code: {"model": Error} for code in (400, 401, 403, 404, 409, 422, 500)})
    return api


app = create_app(DATABASE)
