from app.exceptions import BusinessRuleError, ConflictError, NotFoundError
from app.models import Plan
from app.repositories.plan_repository import PlanRepository
from app.schemas import PlanCreate


class PlanService:
    """Owns: plan price > 0 (service-level check, independent of the API schema),
    plan code uniqueness, and plan activation state."""

    def __init__(self, plan_repo: PlanRepository):
        self.plan_repo = plan_repo

    def create_plan(self, data: PlanCreate) -> Plan:
        if data.price <= 0:
            raise BusinessRuleError("Plan price must be greater than 0")
        if self.plan_repo.get_by_code(data.code):
            raise ConflictError("A plan with this code already exists")
        return self.plan_repo.add(Plan(**data.model_dump(), active=True))

    def get_plan(self, plan_id: int) -> Plan:
        plan = self.plan_repo.get(plan_id)
        if plan is None:
            raise NotFoundError("Plan not found")
        return plan

    def list_plans(self) -> list[Plan]:
        return self.plan_repo.list_all()

    def deactivate_plan(self, plan_id: int) -> Plan:
        plan = self.get_plan(plan_id)
        plan.active = False  # existing subscriptions and invoices are unaffected
        return plan
