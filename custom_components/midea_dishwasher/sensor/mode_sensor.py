"""Sensor of the program."""

from homeassistant.components.sensor import SensorDeviceClass, SensorEntity

from ..api import MODE_LABELS
from ..entities import MideaDishwasherEntity


class MideaDishwasherModeSensor(MideaDishwasherEntity, SensorEntity):
    """Program selected on the dishwasher."""

    _attr_device_class = SensorDeviceClass.ENUM
    _attr_icon = "mdi:auto-mode"
    _attr_options = MODE_LABELS
    _attr_translation_key = "mode"

    @property
    def unique_id(self) -> str:
        """Return a unique id derived from the config entry id."""
        return f"{self.coordinator.config_entry.entry_id}_mode"

    @property
    def native_value(self) -> str | None:
        """Return the program, or None when none is selected."""
        return self.coordinator.data.mode
