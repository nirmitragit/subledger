from fastapi import APIRouter, Depends, status

from app.dependencies import get_customer_service, get_ledger_service
from app.schemas import CustomerCreate, CustomerOut, LedgerEntryOut
from app.services.customer_service import CustomerService
from app.services.ledger_service import LedgerService

router = APIRouter(prefix="/customers", tags=["customers"])


@router.post("", status_code=status.HTTP_201_CREATED, response_model=CustomerOut)
def create_customer(data: CustomerCreate, service: CustomerService = Depends(get_customer_service)):
    return service.create_customer(data)


@router.get("/{customer_id}", response_model=CustomerOut)
def get_customer(customer_id: int, service: CustomerService = Depends(get_customer_service)):
    return service.get_customer(customer_id)


@router.get("/{customer_id}/ledger", response_model=list[LedgerEntryOut])
def get_customer_ledger(customer_id: int, service: LedgerService = Depends(get_ledger_service)):
    return service.list_for_customer(customer_id)
