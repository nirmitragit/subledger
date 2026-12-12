from sqlalchemy import select

from app.models import PaymentAttempt
from app.repositories.base import BaseRepository


class PaymentAttemptRepository(BaseRepository):
    model = PaymentAttempt

    def get_by_provider_reference(self, provider_reference: str) -> PaymentAttempt | None:
        return self.session.scalar(
            select(PaymentAttempt).where(PaymentAttempt.provider_reference == provider_reference)
        )
