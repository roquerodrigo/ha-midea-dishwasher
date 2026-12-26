"""Sensor of the wash stage."""

from homeassistant.components.sensor import SensorDeviceClass, SensorEntity

from ..api import WASH_STAGE_LABELS
from ..entities import MideaDishwasherEntity


class MideaDishwasherProgressSensor(MideaDishwasherEntity, SensorEntity):
    """Stage of the running cycle."""

    _attr_device_class = SensorDeviceClass.ENUM
    _attr_icon = "mdi:progress-clock"
    _attr_options = WASH_STAGE_LABELS
    _attr_translation_key = "progress"

    @property
    def unique_id(self) -> str:
        """Return a unique id derived from the config entry id."""
        return f"{self.coordinator.config_entry.entry_id}_progress"

    @property
    def native_value(self) -> str | None:
        """Return the wash stage."""
        return self.coordinator.data.wash_stage
