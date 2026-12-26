"""Button that starts the intensive program."""

from homeassistant.components.button import ButtonEntity
from midea_dishwasher_api import Mode

from ..coordinators import async_run_command
from ..entities import MideaDishwasherEntity


class MideaDishwasherStartIntensiveButton(MideaDishwasherEntity, ButtonEntity):
    """Start the intensive program with extra drying."""

    _attr_icon = "mdi:lightning-bolt"
    _attr_translation_key = "start_intensive"

    @property
    def unique_id(self) -> str:
        """Return a unique id derived from the config entry id."""
        return f"{self.coordinator.config_entry.entry_id}_start_intensive"

    async def async_press(self) -> None:
        """Start the cycle."""
        client = self.coordinator.config_entry.runtime_data.client
        await async_run_command(
            self.coordinator,
            client.async_start_cycle(Mode.INTENSIVE.value, extra_drying=True),
        )
