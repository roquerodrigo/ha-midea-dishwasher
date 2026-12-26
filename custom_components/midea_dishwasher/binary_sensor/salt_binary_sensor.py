"""Binary sensor of the salt."""

from homeassistant.components.binary_sensor import (
    BinarySensorDeviceClass,
    BinarySensorEntity,
)
from homeassistant.const import EntityCategory

from ..entities import MideaDishwasherEntity


class MideaDishwasherSaltBinarySensor(MideaDishwasherEntity, BinarySensorEntity):
    """Whether the salt of the water softener ran out."""

    _attr_device_class = BinarySensorDeviceClass.PROBLEM
    _attr_entity_category = EntityCategory.DIAGNOSTIC
    _attr_icon = "mdi:shaker-outline"
    _attr_translation_key = "salt"

    @property
    def unique_id(self) -> str:
        """Return a unique id derived from the config entry id."""
        return f"{self.coordinator.config_entry.entry_id}_salt"

    @property
    def is_on(self) -> bool | None:
        """Return whether the dishwasher lacks salt."""
        return self.coordinator.data.softwater_lack
