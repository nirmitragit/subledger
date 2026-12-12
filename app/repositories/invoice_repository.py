from datetime import date

from sqlalchemy import select

from app.models import Invoice
from app.repositories.base import BaseRepository


class InvoiceRepository(BaseRepository):
    model = Invoice

    def find_by_subscription_period(self, subscription_id: int, period_start: date) -> Invoice | None:
        return self.session.scalar(
            select(Invoice).where(
                Invoice.subscription_id == subscription_id,
                Invoice.period_start == period_start,
            )
        )
