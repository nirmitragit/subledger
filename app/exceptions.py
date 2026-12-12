"""Domain exceptions. Services raise these; main.py maps them to HTTP responses."""


class DomainError(Exception):
    status_code = 400

    def __init__(self, message: str):
        super().__init__(message)
        self.message = message


class NotFoundError(DomainError):
    status_code = 404


class ConflictError(DomainError):
    """Uniqueness or duplicate-request violations."""

    status_code = 409


class BusinessRuleError(DomainError):
    """A business rule was violated (inactive plan, overpayment, ...)."""

    status_code = 422
