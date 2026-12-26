"""Sensor platform for midea_dishwasher."""

from typing import TYPE_CHECKING

from .cycle_progress_sensor import MideaDishwasherCycleProgressSensor
from .error_sensor import MideaDishwasherErrorSensor
from .mode_sensor import MideaDishwasherModeSensor
from .progress_sensor import MideaDishwasherProgressSensor
from .status_sensor import MideaDishwasherStatusSensor
from .temperature_sensor import MideaDishwasherTemperatureSensor
from .time_remaining_sensor import MideaDishwasherTimeRemainingSensor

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
    """Set up the sensors of an entry."""
    coordinator = entry.runtime_data.coordinator
    async_add_entities(
        [
            MideaDishwasherCycleProgressSensor(coordinator),
            MideaDishwasherErrorSensor(coordinator),
            MideaDishwasherModeSensor(coordinator),
            MideaDishwasherProgressSensor(coordinator),
            MideaDishwasherStatusSensor(coordinator),
            MideaDishwasherTemperatureSensor(coordinator),
            MideaDishwasherTimeRemainingSensor(coordinator),
        ]
    )
