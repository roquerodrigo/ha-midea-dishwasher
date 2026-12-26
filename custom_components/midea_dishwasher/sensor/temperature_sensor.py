"""Sensor of the water temperature."""

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorStateClass,
)
from homeassistant.const import UnitOfTemperature

from ..entities import MideaDishwasherEntity


class MideaDishwasherTemperatureSensor(MideaDishwasherEntity, SensorEntity):
    """Temperature of the water in the tub."""

    _attr_device_class = SensorDeviceClass.TEMPERATURE
    _attr_native_unit_of_measurement = UnitOfTemperature.CELSIUS
    _attr_state_class = SensorStateClass.MEASUREMENT
    _attr_translation_key = "temperature"

    @property
    def unique_id(self) -> str:
        """Return a unique id derived from the config entry id."""
        return f"{self.coordinator.config_entry.entry_id}_temperature"

    @property
    def native_value(self) -> int | None:
        """Return the temperature of the water."""
        return self.coordinator.data.temperature
