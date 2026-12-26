"""Number platform for midea_dishwasher."""

from typing import TYPE_CHECKING

from .bright_number import MideaDishwasherBrightNumber

if TYPE_CHECKING:
    from homeassistant.core import HomeAssistant
    from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

    from ..models import MideaDishwasherConfigEntry

PARALLEL_UPDATES = 1


async def async_setup_entry(
    hass: HomeAssistant,  # noqa: ARG001 -- part of the signature Home Assistant calls
    entry: MideaDishwasherConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up the numbers of an entry."""
    async_add_entities([MideaDishwasherBrightNumber(entry.runtime_data.coordinator)])
