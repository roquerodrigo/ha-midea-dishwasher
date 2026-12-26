"""Address and credentials stored in the config entry."""

from typing import TypedDict


class MideaDishwasherConfigData(TypedDict):
    """Address and credentials stored in the config entry."""

    host: str
    port: int
    device_id: int
    token: str
    key: str
