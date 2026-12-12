from fastapi import APIRouter, Depends, status

from app.dependencies import get_invoice_service
from app.schemas import InvoiceGenerate, InvoiceOut
from app.services.invoice_service import InvoiceService

router = APIRouter(tags=["invoices"])


@router.post(
    "/subscriptions/{subscription_id}/invoices",
    status_code=status.HTTP_201_CREATED,
    response_model=InvoiceOut,
)
def generate_invoice(
    subscription_id: int,
    data: InvoiceGenerate | None = None,
    service: InvoiceService = Depends(get_invoice_service),
):
    period_start = data.period_start if data else None
    return service.generate_invoice(subscription_id, period_start)


@router.get("/invoices/{invoice_id}", response_model=InvoiceOut)
def get_invoice(invoice_id: int, service: InvoiceService = Depends(get_invoice_service)):
    return service.get_invoice(invoice_id)
