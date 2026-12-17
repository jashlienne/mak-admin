class DomainError(Exception):
    """A business rule was broken. The API turns this into a 400 with the message."""


class InvalidTransition(DomainError):
    """An asset was asked to move to a status it can't reach from where it is."""
