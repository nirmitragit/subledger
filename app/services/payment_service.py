from app.exceptions import BusinessRuleError, ConflictError, NotFoundError
from app.models import Invoice, PaymentAttempt
from app.repositories.invoice_repository import InvoiceRepository
from app.repositories.payment_attempt_repository import PaymentAttemptRepository
from app.schemas import PaymentCreate
from app.services.ledger_service import LedgerService


class PaymentService:
    """Owns: payment validation, amount_paid accounting, invoice status transitions,
    duplicate provider_reference protection, and payment_success / payment_failure events.

    Invariant: amount_paid only increases on a succeeded attempt, and never exceeds amount_due.
    """

    def __init__(
        self,
        invoice_repo: InvoiceRepository,
        payment_attempt_repo: PaymentAttemptRepository,
        ledger_service: LedgerService,
    ):
        self.invoice_repo = invoice_repo
        self.payment_attempt_repo = payment_attempt_repo
        self.ledger_service = ledger_service

    def record_payment(self, invoice_id: int, data: PaymentCreate) -> tuple[PaymentAttempt, Invoice]:
        invoice = self.invoice_repo.get(invoice_id)
        if invoice is None:
            raise NotFoundError("Invoice not found")

        if data.amount <= 0:
            raise BusinessRuleError("Payment amount must be greater than 0")
        if data.currency != invoice.currency:
            raise BusinessRuleError("Payment currency must match the invoice currency")
        if invoice.status == "paid":
            raise BusinessRuleError("Invoice is already fully paid")
        if self.payment_attempt_repo.get_by_provider_reference(data.provider_reference):
            raise ConflictError("This provider_reference has already been recorded")

        remaining = invoice.amount_due - invoice.amount_paid
        if data.status == "succeeded" and data.amount > remaining:
            raise BusinessRuleError(f"Payment exceeds the remaining unpaid amount of {remaining}")

        failed = data.status == "failed"
        attempt = self.payment_attempt_repo.add(
            PaymentAttempt(
                invoice_id=invoice.id,
                amount=data.amount,
                currency=data.currency,
                status=data.status,
                provider_reference=data.provider_reference,
                failure_reason=data.failure_reason if failed else None,
            )
        )

        if failed:
            event_type = "payment_failure"  # amount_paid is deliberately left untouched
        else:
            invoice.amount_paid += data.amount
            invoice.status = "paid" if invoice.amount_paid == invoice.amount_due else "partially_paid"
            event_type = "payment_success"

        self.ledger_service.record(
            event_type=event_type,
            customer_id=invoice.customer_id,
            invoice_id=invoice.id,
            amount=data.amount,
            currency=data.currency,
            reference_id=f"payment_attempt:{attempt.id}",
        )
        return attempt, invoice
