"""Error of a dishwasher that cannot be reached or stopped answering."""

from .api_client_error import MideaDishwasherApiClientError


class MideaDishwasherApiClientCommunicationError(MideaDishwasherApiClientError):
    """The network failed, or the connection broke after the handshake."""
