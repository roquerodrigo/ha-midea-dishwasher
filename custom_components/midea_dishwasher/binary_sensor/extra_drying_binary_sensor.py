"""Binary sensor of the extra drying."""

from homeassistant.components.binary_sensor import BinarySensorEntity

from ..entities import MideaDishwasherEntity


class MideaDishwasherExtraDryingBinarySensor(MideaDishwasherEntity, BinarySensorEntity):
    """Whether the current cycle has extra drying."""

    _attr_icon = "mdi:weather-sunny"
    _attr_translation_key = "extra_drying"

    @property
    def unique_id(self) -> str:
        """Return a unique id derived from the config entry id."""
        return f"{self.coordinator.config_entry.entry_id}_extra_drying"

    @property
    def is_on(self) -> bool | None:
        """Return whether the cycle has extra drying."""
        return self.coordinator.data.extra_drying
