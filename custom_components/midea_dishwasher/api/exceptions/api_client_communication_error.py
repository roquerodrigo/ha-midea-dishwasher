"""Communication error raised by the API client."""

from .api_client_error import MideaDishwasherApiClientError


class MideaDishwasherApiClientCommunicationError(
    MideaDishwasherApiClientError,
):
    """Exception to indicate a communication error."""
