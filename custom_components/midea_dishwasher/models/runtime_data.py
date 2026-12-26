"""Runtime data stored on the config entry."""

from dataclasses import dataclass
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from homeassistant.config_entries import ConfigEntry

    from ..api import MideaDishwasherApiClient
    from ..coordinators import MideaDishwasherStatusCoordinator


@dataclass(frozen=True, slots=True)
class MideaDishwasherData:
    """What a loaded entry of a dishwasher holds."""

    client: MideaDishwasherApiClient
    coordinator: MideaDishwasherStatusCoordinator


type MideaDishwasherConfigEntry = ConfigEntry[MideaDishwasherData]
