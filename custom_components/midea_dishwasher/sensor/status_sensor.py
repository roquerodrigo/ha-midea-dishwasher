"""Sensor of the state of the cycle."""

from homeassistant.components.sensor import SensorDeviceClass, SensorEntity

from ..api import CYCLE_STATE_LABELS
from ..entities import MideaDishwasherEntity


class MideaDishwasherStatusSensor(MideaDishwasherEntity, SensorEntity):
    """What the dishwasher is doing."""

    _attr_device_class = SensorDeviceClass.ENUM
    _attr_icon = "mdi:dishwasher"
    _attr_options = CYCLE_STATE_LABELS
    _attr_translation_key = "status"

    @property
    def unique_id(self) -> str:
        """Return a unique id derived from the config entry id."""
        return f"{self.coordinator.config_entry.entry_id}_status"

    @property
    def native_value(self) -> str | None:
        """Return the state of the cycle, or None for one the library does not know."""
        return self.coordinator.data.cycle_state
