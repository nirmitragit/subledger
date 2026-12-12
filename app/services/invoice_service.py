import calendar
from datetime import date, timedelta
from decimal import Decimal

from app.exceptions import BusinessRuleError, ConflictError, NotFoundError
from app.models import Invoice
from app.repositories.invoice_repository import InvoiceRepository
from app.repositories.plan_repository import PlanRepository
from app.repositories.subscription_repository import SubscriptionRepository
from app.services.ledger_service import LedgerService

BILLING_PERIOD_MONTHS = 1
DUE_IN_DAYS = 14


def add_months(d: date, months: int) -> date:
    """Add calendar months, clamping the day to the target month's length (Jan 31 + 1 -> Feb 28/29)."""
    index = d.month - 1 + months
    year = d.year + index // 12
    month = index % 12 + 1
    day = min(d.day, calendar.monthrange(year, month)[1])
    return date(year, month, day)


class InvoiceService:
    """Owns: invoice amount calculation (plan price snapshot), billing period,
    the active-subscription requirement for invoicing, and invoice_created ledger events."""

    def __init__(
        self,
        subscription_repo: SubscriptionRepository,
        plan_repo: PlanRepository,
        invoice_repo: InvoiceRepository,
        ledger_service: LedgerService,
    ):
        self.subscription_repo = subscription_repo
        self.plan_repo = plan_repo
        self.invoice_repo = invoice_repo
        self.ledger_service = ledger_service

    def generate_invoice(self, subscription_id: int, period_start: date | None = None) -> Invoice:
        subscription = self.subscription_repo.get(subscription_id)
        if subscription is None:
            raise NotFoundError("Subscription not found")
        if subscription.status != "active":
            raise BusinessRuleError("Invoices can only be generated for active subscriptions")

        plan = self.plan_repo.get(subscription.plan_id)
        start = period_start or date.today()
        if self.invoice_repo.find_by_subscription_period(subscription.id, start):
            raise ConflictError("An invoice for this billing period already exists")

        # amount_due copies the plan price now, so later plan price changes do not alter this invoice.
        invoice = self.invoice_repo.add(
            Invoice(
                subscription_id=subscription.id,
                customer_id=subscription.customer_id,
                amount_due=plan.price,
                amount_paid=Decimal("0.00"),
                currency=plan.currency,
                status="open",
                period_start=start,
                period_end=add_months(start, BILLING_PERIOD_MONTHS),
                due_date=start + timedelta(days=DUE_IN_DAYS),
            )
        )
        self.ledger_service.record(
            event_type="invoice_created",
            customer_id=invoice.customer_id,
            invoice_id=invoice.id,
            amount=invoice.amount_due,
            currency=invoice.currency,
            reference_id=f"invoice:{invoice.id}",
        )
        return invoice

    def get_invoice(self, invoice_id: int) -> Invoice:
        invoice = self.invoice_repo.get(invoice_id)
        if invoice is None:
            raise NotFoundError("Invoice not found")
        return invoice
