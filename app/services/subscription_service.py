from app.exceptions import BusinessRuleError, ConflictError, NotFoundError
from app.models import Subscription, utcnow
from app.repositories.customer_repository import CustomerRepository
from app.repositories.plan_repository import PlanRepository
from app.repositories.subscription_repository import SubscriptionRepository
from app.schemas import SubscriptionCreate


class SubscriptionService:
    """Owns: subscribe-only-to-active-plans and one-active-subscription-per-plan-per-customer."""

    def __init__(
        self,
        customer_repo: CustomerRepository,
        plan_repo: PlanRepository,
        subscription_repo: SubscriptionRepository,
    ):
        self.customer_repo = customer_repo
        self.plan_repo = plan_repo
        self.subscription_repo = subscription_repo

    def create_subscription(self, data: SubscriptionCreate) -> Subscription:
        if self.customer_repo.get(data.customer_id) is None:
            raise NotFoundError("Customer not found")
        plan = self.plan_repo.get(data.plan_id)
        if plan is None:
            raise NotFoundError("Plan not found")
        if not plan.active:
            raise BusinessRuleError("Cannot subscribe to an inactive plan")
        if self.subscription_repo.find_active(data.customer_id, data.plan_id):
            raise ConflictError("Customer already has an active subscription to this plan")
        return self.subscription_repo.add(
            Subscription(customer_id=data.customer_id, plan_id=data.plan_id, status="active")
        )

    def get_subscription(self, subscription_id: int) -> Subscription:
        subscription = self.subscription_repo.get(subscription_id)
        if subscription is None:
            raise NotFoundError("Subscription not found")
        return subscription

    def cancel_subscription(self, subscription_id: int) -> Subscription:
        subscription = self.get_subscription(subscription_id)
        if subscription.status != "active":
            raise BusinessRuleError("Subscription is already canceled")
        subscription.status = "canceled"
        subscription.canceled_at = utcnow()
        return subscription
