"""Switch platform for midea_dishwasher."""

from typing import TYPE_CHECKING

from .power_switch import MideaDishwasherPowerSwitch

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
    """Set up the switches of an entry."""
    async_add_entities([MideaDishwasherPowerSwitch(entry.runtime_data.coordinator)])
