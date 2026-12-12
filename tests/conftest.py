import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.db import Base, get_db, make_get_db
from app.main import create_app


@pytest.fixture()
def client():
    """Fresh in-memory SQLite database per test, with the same transaction behaviour as production."""
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(bind=engine)
    factory = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)

    app = create_app()
    app.dependency_overrides[get_db] = make_get_db(factory)

    # Not used as a context manager, so the lifespan (create_all on the real DB) does not run.
    yield TestClient(app)
    engine.dispose()
