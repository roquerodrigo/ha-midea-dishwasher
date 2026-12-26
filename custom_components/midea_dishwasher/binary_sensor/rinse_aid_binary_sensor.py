"""Binary sensor of the rinse aid."""

from homeassistant.components.binary_sensor import (
    BinarySensorDeviceClass,
    BinarySensorEntity,
)
from homeassistant.const import EntityCategory

from ..entities import MideaDishwasherEntity


class MideaDishwasherRinseAidBinarySensor(MideaDishwasherEntity, BinarySensorEntity):
    """Whether the rinse aid ran out."""

    _attr_device_class = BinarySensorDeviceClass.PROBLEM
    _attr_entity_category = EntityCategory.DIAGNOSTIC
    _attr_icon = "mdi:bottle-tonic-outline"
    _attr_translation_key = "rinse_aid"

    @property
    def unique_id(self) -> str:
        """Return a unique id derived from the config entry id."""
        return f"{self.coordinator.config_entry.entry_id}_rinse_aid"

    @property
    def is_on(self) -> bool | None:
        """Return whether the dishwasher lacks rinse aid."""
        return self.coordinator.data.bright_lack
