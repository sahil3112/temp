class URLValidationError(ValueError):
    """Raised when a user-supplied URL is not safe to fetch."""


ALLOWED_SCHEMES = set()   # TODO
ALLOWED_HOSTS = set()     # TODO
BLOCKED_NETWORKS = []     # TODO


def validate_url(url: str) -> None:
    raise NotImplementedError("TODO: implement validate_url()")
