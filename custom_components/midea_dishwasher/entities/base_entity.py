"""Base entity for midea_dishwasher."""

from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from ..const import ATTRIBUTION, DOMAIN
from ..coordinators import MideaDishwasherStatusCoordinator


class MideaDishwasherEntity(CoordinatorEntity[MideaDishwasherStatusCoordinator]):
    """Base entity for Midea Dishwasher."""

    _attr_attribution = ATTRIBUTION
    _attr_has_entity_name = True

    @property
    def device_info(self) -> DeviceInfo:
        """Return the dishwasher of the entry as the device."""
        return DeviceInfo(
            identifiers={(DOMAIN, self.coordinator.config_entry.entry_id)},
            translation_key="dishwasher",
            manufacturer="Midea",
        )
