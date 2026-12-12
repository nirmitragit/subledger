from fastapi import APIRouter, Depends, status

from app.dependencies import get_payment_service
from app.schemas import InvoiceOut, PaymentAttemptOut, PaymentCreate, PaymentResult
from app.services.payment_service import PaymentService

router = APIRouter(prefix="/invoices", tags=["payments"])


@router.post("/{invoice_id}/payments", status_code=status.HTTP_201_CREATED, response_model=PaymentResult)
def record_payment(
    invoice_id: int,
    data: PaymentCreate,
    service: PaymentService = Depends(get_payment_service),
):
    attempt, invoice = service.record_payment(invoice_id, data)
    return PaymentResult(
        payment_attempt=PaymentAttemptOut.model_validate(attempt),
        invoice=InvoiceOut.model_validate(invoice),
    )
