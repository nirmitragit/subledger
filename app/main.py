from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from app import models  # noqa: F401  (registers ORM models on Base.metadata)
from app.config import settings
from app.db import Base, engine
from app.exceptions import DomainError
from app.routes import customers, invoices, payments, plans, subscriptions


@asynccontextmanager
async def lifespan(_: FastAPI) -> AsyncIterator[None]:
    # Convenient for local runs. Use Alembic migrations in production.
    if settings.auto_create_tables:
        Base.metadata.create_all(bind=engine)
    yield


def create_app() -> FastAPI:
    app = FastAPI(title="SubLedger", version="0.1.0", lifespan=lifespan)

    app.include_router(customers.router)
    app.include_router(plans.router)
    app.include_router(subscriptions.router)
    app.include_router(invoices.router)
    app.include_router(payments.router)

    @app.exception_handler(DomainError)
    async def domain_error_handler(_: Request, exc: DomainError) -> JSONResponse:
        return JSONResponse(status_code=exc.status_code, content={"detail": exc.message})

    @app.get("/health", tags=["system"])
    def health() -> dict[str, str]:
        return {"status": "ok"}

    return app


app = create_app()
