"""Request and response schemas (API contract). Format validation only; business rules are in services."""

from datetime import date, datetime
from decimal import Decimal
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, EmailStr, Field

Money = Annotated[Decimal, Field(gt=0, max_digits=12, decimal_places=2)]
Currency = Annotated[str, Field(min_length=3, max_length=3, pattern=r"^[A-Z]{3}$")]


class ORMModel(BaseModel):
    model_config = ConfigDict(from_attributes=True)


# Customers
class CustomerCreate(BaseModel):
    email: EmailStr
    name: str = Field(min_length=1, max_length=255)


class CustomerOut(ORMModel):
    id: int
    email: str
    name: str
    created_at: datetime


# Plans
class PlanCreate(BaseModel):
    code: str = Field(min_length=1, max_length=50)
    name: str = Field(min_length=1, max_length=255)
    price: Money
    currency: Currency


class PlanOut(ORMModel):
    id: int
    code: str
    name: str
    price: Decimal
    currency: str
    active: bool
    created_at: datetime


# Subscriptions
class SubscriptionCreate(BaseModel):
    customer_id: int
    plan_id: int


class SubscriptionOut(ORMModel):
    id: int
    customer_id: int
    plan_id: int
    status: str
    created_at: datetime
    canceled_at: datetime | None


# Invoices
class InvoiceGenerate(BaseModel):
    period_start: date | None = Field(
        default=None, description="Start of the billing period. Defaults to today."
    )


class InvoiceOut(ORMModel):
    id: int
    subscription_id: int
    customer_id: int
    amount_due: Decimal
    amount_paid: Decimal
    currency: str
    status: str
    period_start: date
    period_end: date
    due_date: date
    created_at: datetime


# Payments
class PaymentCreate(BaseModel):
    amount: Money
    currency: Currency
    status: Literal["succeeded", "failed"]
    provider_reference: str = Field(min_length=1, max_length=255)
    failure_reason: str | None = Field(default=None, max_length=500)


class PaymentAttemptOut(ORMModel):
    id: int
    invoice_id: int
    amount: Decimal
    currency: str
    status: str
    provider_reference: str
    failure_reason: str | None
    created_at: datetime


class PaymentResult(BaseModel):
    payment_attempt: PaymentAttemptOut
    invoice: InvoiceOut


# Ledger
class LedgerEntryOut(ORMModel):
    id: int
    customer_id: int
    invoice_id: int | None
    event_type: str
    amount: Decimal
    currency: str
    reference_id: str
    created_at: datetime
