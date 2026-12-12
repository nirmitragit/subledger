from app.exceptions import ConflictError, NotFoundError
from app.models import Customer
from app.repositories.customer_repository import CustomerRepository
from app.schemas import CustomerCreate


class CustomerService:
    """Owns: customer email uniqueness (case-insensitive, emails stored lowercased)."""

    def __init__(self, customer_repo: CustomerRepository):
        self.customer_repo = customer_repo

    def create_customer(self, data: CustomerCreate) -> Customer:
        email = data.email.lower()
        if self.customer_repo.get_by_email(email):
            raise ConflictError("A customer with this email already exists")
        return self.customer_repo.add(Customer(email=email, name=data.name))

    def get_customer(self, customer_id: int) -> Customer:
        customer = self.customer_repo.get(customer_id)
        if customer is None:
            raise NotFoundError("Customer not found")
        return customer
