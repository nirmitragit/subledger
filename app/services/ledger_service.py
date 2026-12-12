from decimal import Decimal

from app.exceptions import NotFoundError
from app.models import LedgerEntry
from app.repositories.customer_repository import CustomerRepository
from app.repositories.ledger_repository import LedgerRepository


class LedgerService:
    """Owns: writing append-only ledger events and reading a customer's ledger.

    Other services call `record`; nothing updates or deletes ledger rows.
    """

    def __init__(self, ledger_repo: LedgerRepository, customer_repo: CustomerRepository):
        self.ledger_repo = ledger_repo
        self.customer_repo = customer_repo

    def record(
        self,
        *,
        event_type: str,
        customer_id: int,
        amount: Decimal,
        currency: str,
        reference_id: str,
        invoice_id: int | None = None,
    ) -> LedgerEntry:
        return self.ledger_repo.add(
            LedgerEntry(
                customer_id=customer_id,
                invoice_id=invoice_id,
                event_type=event_type,
                amount=amount,
                currency=currency,
                reference_id=reference_id,
            )
        )

    def list_for_customer(self, customer_id: int) -> list[LedgerEntry]:
        if self.customer_repo.get(customer_id) is None:
            raise NotFoundError("Customer not found")
        return self.ledger_repo.list_for_customer(customer_id)
