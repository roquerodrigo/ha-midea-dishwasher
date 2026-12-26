"""Authentication error raised by the API client."""

from .api_client_error import MideaDishwasherApiClientError


class MideaDishwasherApiClientAuthenticationError(
    MideaDishwasherApiClientError,
):
    """Exception to indicate an authentication error."""
