from sqlalchemy import select

from app.models import LedgerEntry
from app.repositories.base import BaseRepository


class LedgerRepository(BaseRepository):
    """Append-only: exposes add and read, deliberately no update or delete."""

    model = LedgerEntry

    def list_for_customer(self, customer_id: int) -> list[LedgerEntry]:
        return list(
            self.session.scalars(
                select(LedgerEntry).where(LedgerEntry.customer_id == customer_id).order_by(LedgerEntry.id)
            )
        )
