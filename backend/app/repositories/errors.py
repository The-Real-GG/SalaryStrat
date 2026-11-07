class RepositoryError(Exception):
    """Base class for data-layer errors the UI can show to a user."""


class NotFoundError(RepositoryError):
    """Row doesn't exist OR belongs to a different user (deliberately indistinguishable)."""


class ValidationError(RepositoryError):
    """Input failed validation (bad enum value, negative amount, unknown field, ...)."""


class ConflictError(RepositoryError):
    """Operation conflicts with existing data (e.g. email already linked to another account)."""
