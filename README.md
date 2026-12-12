# SubLedger

A simplified billing backend: plans, customers, subscriptions, invoices, payments, and an append-only ledger. Built with FastAPI, SQLAlchemy 2.0, and Pydantic v2.

See [DESIGN.md](DESIGN.md) for the ERD, service and repository tables, business-rule ownership, and the invoice and payment flows.

## Setup

### Option A: Docker Compose (Postgres)

```bash
docker compose up --build
```

API: http://localhost:8000 · Swagger UI: http://localhost:8000/docs

### Option B: local Python (SQLite)

Requires Python 3.10+.

```bash
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env               # optional; SQLite is the default
uvicorn app.main:app --reload
```

### Running tests

```bash
python -m pytest
```

Tests use an in-memory SQLite database and do not need Postgres.

## API

| Method | Path | Purpose | Success |
|---|---|---|---|
| POST | `/customers` | Create customer (unique email) | 201 |
| GET | `/customers/{id}` | Get customer | 200 |
| GET | `/customers/{id}/ledger` | Customer's ledger entries, oldest first | 200 |
| POST | `/plans` | Create plan (price > 0) | 201 |
| GET | `/plans` | List plans | 200 |
| GET | `/plans/{id}` | Get plan | 200 |
| PATCH | `/plans/{id}/deactivate` | Stop new subscriptions to a plan | 200 |
| POST | `/subscriptions` | Subscribe customer to an active plan | 201 |
| GET | `/subscriptions/{id}` | Get subscription | 200 |
| POST | `/subscriptions/{id}/cancel` | Cancel subscription | 200 |
| POST | `/subscriptions/{id}/invoices` | Generate invoice (optional `period_start`) | 201 |
| GET | `/invoices/{id}` | Get invoice | 200 |
| POST | `/invoices/{id}/payments` | Record payment attempt (succeeded or failed) | 201 |
| GET | `/health` | Liveness check | 200 |

Business-rule errors return `{"detail": "..."}`. Status codes: 404 not found, 409 conflict (duplicate email, duplicate active subscription, duplicate period invoice, duplicate provider_reference), 422 business-rule violation or schema validation failure (FastAPI's standard validation body).

### Example session

```bash
curl -X POST localhost:8000/customers -H 'content-type: application/json' \
  -d '{"email":"asha@example.com","name":"Asha"}'

curl -X POST localhost:8000/plans -H 'content-type: application/json' \
  -d '{"code":"pro","name":"Pro","price":"100.00","currency":"USD"}'

curl -X POST localhost:8000/subscriptions -H 'content-type: application/json' \
  -d '{"customer_id":1,"plan_id":1}'

curl -X POST localhost:8000/subscriptions/1/invoices -H 'content-type: application/json' \
  -d '{"period_start":"2026-01-01"}'

curl -X POST localhost:8000/invoices/1/payments -H 'content-type: application/json' \
  -d '{"amount":"40.00","currency":"USD","status":"succeeded","provider_reference":"pay_001"}'
```

## Project layout

```
app/
  main.py            app factory, exception mapping, /health
  config.py          settings (DATABASE_URL, AUTO_CREATE_TABLES)
  db.py              engine, session factory, per-request transaction
  models.py          SQLAlchemy ORM models
  schemas.py         Pydantic request/response schemas
  exceptions.py      domain exceptions
  dependencies.py    composition root (builds services per request)
  routes/            HTTP layer
  services/          business rules
  repositories/      data access
tests/
  conftest.py        in-memory DB + client fixture
  test_business_rules.py
```

## Assumptions

- Amounts are in a single currency per invoice. Currency codes are 3 uppercase letters; no conversion.
- Plans are monthly. `period_end` is `period_start` plus one calendar month.
- `due_date` is 14 days after `period_start`.
- Invoice `period_start` defaults to today when omitted.
- Customer emails are compared case-insensitively and stored lowercased.
- Invoice status `open` means issued and unpaid. There is no draft state.
- A plan's price is copied into each invoice at generation time.
- Deactivating a plan blocks new subscriptions only. Existing subscriptions and invoices are unaffected.
- A failed payment attempt does not change the invoice's status or `amount_paid`.
- Payment `provider_reference` is unique across all attempts. Re-sending the same reference returns 409, so provider retries are not double-counted.

## Limitations

- No authentication or authorization.
- No concurrency locking on invoices. Two simultaneous successful payments could both pass the remaining-amount check. Production should use `SELECT ... FOR UPDATE`.
- No plan price update endpoint. Price snapshotting is tested by the invoice amount rule, but changing a plan's price is not exposed.
- No subscription renewal scheduler. Invoices are generated on request.
- No refunds, credits, proration, taxes, discounts, or dunning.
- The ledger is append-only by design (no update or delete methods), but the database does not enforce this with triggers.
- Schema is created with `create_all` on startup. Use Alembic for real migrations.
- No pagination on list endpoints.
