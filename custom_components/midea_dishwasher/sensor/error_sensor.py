"""Sensor of the fault code."""

from homeassistant.components.sensor import SensorDeviceClass, SensorEntity
from homeassistant.const import EntityCategory

from ..api import ERROR_CODE_LABELS
from ..entities import MideaDishwasherEntity


class MideaDishwasherErrorSensor(MideaDishwasherEntity, SensorEntity):
    """Fault the dishwasher reports."""

    _attr_device_class = SensorDeviceClass.ENUM
    _attr_entity_category = EntityCategory.DIAGNOSTIC
    _attr_icon = "mdi:alert-circle-outline"
    _attr_options = ERROR_CODE_LABELS
    _attr_translation_key = "error"

    @property
    def unique_id(self) -> str:
        """Return a unique id derived from the config entry id."""
        return f"{self.coordinator.config_entry.entry_id}_error"

    @property
    def native_value(self) -> str | None:
        """Return the fault, which is also a value when there is none."""
        return self.coordinator.data.error_code
