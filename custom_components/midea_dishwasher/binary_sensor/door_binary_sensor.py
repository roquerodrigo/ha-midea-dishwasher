"""Binary sensor of the door."""

from homeassistant.components.binary_sensor import (
    BinarySensorDeviceClass,
    BinarySensorEntity,
)

from ..entities import MideaDishwasherEntity


class MideaDishwasherDoorBinarySensor(MideaDishwasherEntity, BinarySensorEntity):
    """Whether the door is open."""

    _attr_device_class = BinarySensorDeviceClass.DOOR
    _attr_icon = "mdi:door"
    _attr_translation_key = "door"

    @property
    def unique_id(self) -> str:
        """Return a unique id derived from the config entry id."""
        return f"{self.coordinator.config_entry.entry_id}_door"

    @property
    def is_on(self) -> bool | None:
        """Return whether the door is open, or None when the answer left it out."""
        door_closed = self.coordinator.data.door_closed
        return None if door_closed is None else not door_closed
