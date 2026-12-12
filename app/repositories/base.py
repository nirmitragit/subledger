"""Shared repository helpers. Repositories only touch the database; no business logic."""

from typing import Any

from sqlalchemy.orm import Session


class BaseRepository:
    model: type

    def __init__(self, session: Session):
        self.session = session

    def add(self, obj: Any) -> Any:
        self.session.add(obj)
        self.session.flush()  # assigns primary keys; commit is owned by the request dependency
        return obj

    def get(self, entity_id: int) -> Any | None:
        return self.session.get(self.model, entity_id)
