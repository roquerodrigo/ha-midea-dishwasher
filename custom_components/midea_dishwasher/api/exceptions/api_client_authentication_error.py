"""Error of a handshake the dishwasher did not accept."""

from .api_client_error import MideaDishwasherApiClientError


class MideaDishwasherApiClientAuthenticationError(MideaDishwasherApiClientError):
    """
    The handshake failed although the network did not.

    A wrong token or key ends like this, and so does a dishwasher that hung up for
    another reason. The library does not tell them apart, so a single one is not
    proof of anything.
    """
