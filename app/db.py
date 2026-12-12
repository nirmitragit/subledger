"""Database engine, session factory and the request-scoped session dependency."""

from collections.abc import Callable, Iterator

from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from app.config import settings


class Base(DeclarativeBase):
    """Declarative base shared by all ORM models."""


def _engine_kwargs(url: str) -> dict:
    if url.startswith("sqlite"):
        return {"connect_args": {"check_same_thread": False}}
    return {}


engine = create_engine(settings.database_url, pool_pre_ping=True, **_engine_kwargs(settings.database_url))
SessionLocal = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)


def make_get_db(session_factory: sessionmaker) -> Callable[[], Iterator[Session]]:
    """Build a request-scoped session dependency.

    One transaction per request: commit when the handler succeeds, roll back when
    anything raises. Services never call commit themselves.
    """

    def _get_db() -> Iterator[Session]:
        db = session_factory()
        try:
            yield db
            db.commit()
        except Exception:
            db.rollback()
            raise
        finally:
            db.close()

    return _get_db


get_db = make_get_db(SessionLocal)
