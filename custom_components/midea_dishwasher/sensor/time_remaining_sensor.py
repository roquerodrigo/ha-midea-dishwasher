"""Sensor of the time left in the cycle."""

from homeassistant.components.sensor import SensorDeviceClass, SensorEntity
from homeassistant.const import UnitOfTime

from ..entities import MideaDishwasherEntity


class MideaDishwasherTimeRemainingSensor(MideaDishwasherEntity, SensorEntity):
    """Time left in the running cycle."""

    _attr_device_class = SensorDeviceClass.DURATION
    _attr_icon = "mdi:timer-sand"
    _attr_native_unit_of_measurement = UnitOfTime.MINUTES
    _attr_suggested_unit_of_measurement = UnitOfTime.HOURS
    _attr_translation_key = "time_remaining"

    @property
    def unique_id(self) -> str:
        """Return a unique id derived from the config entry id."""
        return f"{self.coordinator.config_entry.entry_id}_time_remaining"

    @property
    def native_value(self) -> int | None:
        """Return the minutes left, or None when no cycle is running."""
        return self.coordinator.data.left_time
