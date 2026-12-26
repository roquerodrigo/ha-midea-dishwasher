"""Binary sensor platform for midea_dishwasher."""

from typing import TYPE_CHECKING

from .door_binary_sensor import MideaDishwasherDoorBinarySensor
from .extra_drying_binary_sensor import MideaDishwasherExtraDryingBinarySensor
from .rinse_aid_binary_sensor import MideaDishwasherRinseAidBinarySensor
from .salt_binary_sensor import MideaDishwasherSaltBinarySensor

if TYPE_CHECKING:
    from homeassistant.core import HomeAssistant
    from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

    from ..models import MideaDishwasherConfigEntry

PARALLEL_UPDATES = 0


async def async_setup_entry(
    hass: HomeAssistant,  # noqa: ARG001 -- part of the signature Home Assistant calls
    entry: MideaDishwasherConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up the binary sensors of an entry."""
    coordinator = entry.runtime_data.coordinator
    async_add_entities(
        [
            MideaDishwasherDoorBinarySensor(coordinator),
            MideaDishwasherExtraDryingBinarySensor(coordinator),
            MideaDishwasherRinseAidBinarySensor(coordinator),
            MideaDishwasherSaltBinarySensor(coordinator),
        ]
    )
