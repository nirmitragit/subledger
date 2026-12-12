from sqlalchemy import select

from app.models import Subscription
from app.repositories.base import BaseRepository


class SubscriptionRepository(BaseRepository):
    model = Subscription

    def find_active(self, customer_id: int, plan_id: int) -> Subscription | None:
        return self.session.scalar(
            select(Subscription).where(
                Subscription.customer_id == customer_id,
                Subscription.plan_id == plan_id,
                Subscription.status == "active",
            )
        )
