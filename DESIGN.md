# SubLedger: Low-Level Design

SubLedger is a simplified billing backend: plans, customers, subscriptions, invoices, payments, and an append-only ledger. It is a foundation for learning and extension, not a payment processor.

## 1. Layers

```
HTTP request
   │
   ▼
routes/        HTTP only: parse, call service, shape response, status codes
   │  (Depends)
   ▼
dependencies.py   composition root: builds repos + services per request
   │
   ▼
services/      business rules, orchestration, transaction-independent logic
   │
   ▼
repositories/  data access: queries and inserts, no rules
   │
   ▼
models.py (ORM)  ──  db.py (engine, session, request transaction)
schemas.py       API contract (format validation), separate from ORM
config.py        settings from environment
exceptions.py    domain errors → HTTP mapping in main.py
```

Dependency direction is one-way: routes → services → repositories → models. Services never import FastAPI. Repositories never raise business errors.

## 2. ERD

```mermaid
erDiagram
    CUSTOMERS ||--o{ SUBSCRIPTIONS : has
    PLANS ||--o{ SUBSCRIPTIONS : "is subscribed via"
    SUBSCRIPTIONS ||--o{ INVOICES : billed_by
    CUSTOMERS ||--o{ INVOICES : owns
    INVOICES ||--o{ PAYMENT_ATTEMPTS : has
    CUSTOMERS ||--o{ LEDGER_ENTRIES : has
    INVOICES ||--o{ LEDGER_ENTRIES : "referenced by"

    CUSTOMERS { int id PK  string email UK  string name  timestamptz created_at }
    PLANS { int id PK  string code UK  string name  numeric price  char3 currency  bool active  timestamptz created_at }
    SUBSCRIPTIONS { int id PK  int customer_id FK  int plan_id FK  string status  timestamptz created_at  timestamptz canceled_at }
    INVOICES { int id PK  int subscription_id FK  int customer_id FK  numeric amount_due  numeric amount_paid  char3 currency  string status  date period_start  date period_end  date due_date  timestamptz created_at }
    PAYMENT_ATTEMPTS { int id PK  int invoice_id FK  numeric amount  char3 currency  string status  string provider_reference UK  text failure_reason  timestamptz created_at }
    LEDGER_ENTRIES { int id PK  int customer_id FK  int invoice_id FK  string event_type  numeric amount  char3 currency  string reference_id  timestamptz created_at }
```

Constraints beyond keys:

| Table | Constraint | Purpose |
|---|---|---|
| plans | `price > 0` | Price rule backstop |
| subscriptions | partial unique `(customer_id, plan_id) WHERE status='active'` | One active subscription per plan per customer |
| invoices | `amount_due > 0`; `0 <= amount_paid <= amount_due` | Money integrity |
| payment_attempts | unique `provider_reference` | Idempotency of provider callbacks |
| ledger_entries | unique `(event_type, reference_id)` | Each event recorded once |

Money is `NUMERIC(12,2)` and `Decimal` in Python. Floats are never used for money.

Status values:
- Subscription: `active`, `canceled`
- Invoice: `open` (issued, unpaid), `partially_paid`, `paid`
- PaymentAttempt: `succeeded`, `failed`

Invoice `open` is the issued state. There is no draft state in the base version.

## 3. Service responsibilities

| Service | Responsibility | Depends on |
|---|---|---|
| `CustomerService` | Create/read customers; email uniqueness (case-insensitive) | CustomerRepository |
| `PlanService` | Create/read/list/deactivate plans; price > 0; code uniqueness | PlanRepository |
| `SubscriptionService` | Subscribe and cancel; reject inactive plans; reject duplicate active subscription | CustomerRepository, PlanRepository, SubscriptionRepository |
| `InvoiceService` | Generate invoice: active-subscription check, plan price snapshot, billing period, duplicate-period check, `invoice_created` event | SubscriptionRepository, PlanRepository, InvoiceRepository, LedgerService |
| `PaymentService` | Record attempts: validate amount/currency/status, prevent overpayment, duplicate reference check, update `amount_paid` and status on success, `payment_success` / `payment_failure` event | InvoiceRepository, PaymentAttemptRepository, LedgerService |
| `LedgerService` | Append events; read a customer's ledger | LedgerRepository, CustomerRepository |

## 4. Repository responsibilities

| Repository | Methods | Notes |
|---|---|---|
| `BaseRepository` | `add`, `get` | `add` flushes to assign IDs; it does not commit |
| `CustomerRepository` | `get_by_email` | |
| `PlanRepository` | `get_by_code`, `list_all` | |
| `SubscriptionRepository` | `find_active` | |
| `InvoiceRepository` | `find_by_subscription_period` | |
| `PaymentAttemptRepository` | `get_by_provider_reference` | |
| `LedgerRepository` | `list_for_customer` (+ inherited `add`) | Append-only: no update or delete methods |

## 5. Business-rule ownership

| Rule | Owner | Enforcement layers |
|---|---|---|
| Plan price > 0 | PlanService | Schema (`gt=0`), service check, DB `CHECK` |
| Customer email unique | CustomerService | Service check (lowercased), DB unique index |
| Cannot subscribe to inactive plan | SubscriptionService | Service check (422) |
| One active subscription per customer per plan | SubscriptionService | Service check (409), DB partial unique index |
| Invoice amount = plan price at generation | InvoiceService | Snapshot copied into `amount_due` |
| Invoice only for active subscriptions | InvoiceService | Service check (422) |
| Payment ≤ remaining unpaid | PaymentService | Service check (422), DB `CHECK` on `amount_paid` |
| Full payment → `paid`; partial → `partially_paid` | PaymentService | Service transition |
| Failed payment never increases `amount_paid` | PaymentService | Branch on status; test-covered |
| Currency must match invoice | PaymentService | Service check (422) |
| Duplicate provider reference rejected | PaymentService | Service check (409), DB unique index |
| Ledger is append-only and traceable | LedgerService + LedgerRepository | No mutating methods; `reference_id` and unique `(event_type, reference_id)` |

Rule: a rule lives in exactly one service. Other layers may repeat it as a backstop but never own it.

## 6. Design patterns

- **Layered architecture**: routes, services, repositories, and models are separate. Each layer can be tested or swapped alone.
- **Repository pattern**: queries are isolated in `repositories/`. Services receive repositories through their constructors, so tests can substitute them.
- **Dependency injection** (FastAPI `Depends`): `dependencies.py` is the composition root. Routes receive ready services and never build repositories.
- **Unit of work per request**: `db.py` `get_db` commits once when the handler succeeds and rolls back on any exception. Repositories flush; they never commit. A rejected payment therefore leaves no partial writes.
- **Snapshot**: the invoice copies the plan price, so later plan changes do not alter past invoices.
- **Append-only ledger / event log**: entries are only inserted. Corrections are new entries, never edits.
- **Domain exceptions**: services raise `NotFoundError`, `ConflictError`, or `BusinessRuleError`. `main.py` maps them to HTTP status codes in one place.

## 7. Invoice generation flow

1. `POST /subscriptions/{id}/invoices` with optional `period_start` (defaults to today).
2. Route calls `InvoiceService.generate_invoice`.
3. `SubscriptionRepository.get` loads the subscription. Missing → 404.
4. Subscription must be `active`. Otherwise → 422.
5. `PlanRepository.get` loads the plan. Price and currency are read here.
6. Period: `period_start` = given or today; `period_end` = `period_start` + 1 calendar month (day clamped to month length); `due_date` = `period_start` + 14 days.
7. `InvoiceRepository.find_by_subscription_period` rejects a second invoice for the same period → 409.
8. `InvoiceRepository.add` inserts the invoice with `amount_due = plan.price`, `amount_paid = 0`, `status = open`.
9. `LedgerService.record("invoice_created", reference_id="invoice:{id}")`.
10. Request commits. Route returns 201 with the invoice.

## 8. Payment recording flow

1. `POST /invoices/{id}/payments` with amount, currency, status (`succeeded`|`failed`), provider_reference, optional failure_reason.
2. `PaymentService.record_payment` loads the invoice. Missing → 404.
3. Validate: amount > 0; currency equals invoice currency; invoice not already `paid`; provider_reference not seen before (409).
4. If `succeeded` and amount > `amount_due − amount_paid` → 422. Nothing is written.
5. `PaymentAttemptRepository.add` stores the attempt. Failed attempts keep `failure_reason`.
6. Failed: `amount_paid` is unchanged, status unchanged. Event `payment_failure`.
   Succeeded: `amount_paid += amount`. Status becomes `paid` if equal to `amount_due`, else `partially_paid`. Event `payment_success`.
7. `LedgerService.record(..., reference_id="payment_attempt:{id}")`.
8. Request commits. Route returns 201 with `{payment_attempt, invoice}`.

## 9. Trade-offs and extension points

- **Synchronous transactions**: no outbox or background jobs. Adding a webhook or email means a new service subscribing to events, not changes in existing services.
- **Concurrency**: two simultaneous payments could both pass the remaining-amount check. Production should lock the invoice row (`SELECT ... FOR UPDATE`) in `InvoiceRepository.get_for_update`. Not in the base version.
- **Schema management**: `create_all` on startup for convenience; Alembic is the production path.
- **Currency**: one currency per invoice, no conversion, no multi-currency ledger balancing.
