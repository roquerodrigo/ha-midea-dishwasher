"""Number that sets the rinse aid level."""

from homeassistant.components.number import NumberEntity, NumberMode

from ..coordinators import async_run_command
from ..entities import MideaDishwasherEntity


class MideaDishwasherBrightNumber(MideaDishwasherEntity, NumberEntity):
    """Rinse aid the dishwasher uses per cycle, from 1 to 5."""

    _attr_icon = "mdi:bottle-tonic-plus"
    _attr_mode = NumberMode.SLIDER
    _attr_native_max_value = 5
    _attr_native_min_value = 1
    _attr_native_step = 1
    _attr_translation_key = "bright"

    @property
    def unique_id(self) -> str:
        """Return a unique id derived from the config entry id."""
        return f"{self.coordinator.config_entry.entry_id}_bright"

    @property
    def native_value(self) -> int | None:
        """Return the rinse aid level."""
        return self.coordinator.data.bright

    async def async_set_native_value(self, value: float) -> None:
        """Set the rinse aid level."""
        client = self.coordinator.config_entry.runtime_data.client
        await async_run_command(self.coordinator, client.async_set_bright(int(value)))
