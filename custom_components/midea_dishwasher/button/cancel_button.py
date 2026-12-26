"""Button that cancels the cycle."""

from homeassistant.components.button import ButtonEntity

from ..coordinators import async_run_command
from ..entities import MideaDishwasherEntity


class MideaDishwasherCancelButton(MideaDishwasherEntity, ButtonEntity):
    """Cancel the running cycle."""

    _attr_icon = "mdi:stop-circle-outline"
    _attr_translation_key = "cancel"

    @property
    def unique_id(self) -> str:
        """Return a unique id derived from the config entry id."""
        return f"{self.coordinator.config_entry.entry_id}_cancel"

    async def async_press(self) -> None:
        """Cancel the running cycle."""
        client = self.coordinator.config_entry.runtime_data.client
        await async_run_command(self.coordinator, client.async_cancel_work())
