"""Switch of the power of the dishwasher."""

from homeassistant.components.switch import SwitchDeviceClass, SwitchEntity
from midea_dishwasher_api import MachineState

from ..coordinators import async_run_command
from ..entities import MideaDishwasherEntity


class MideaDishwasherPowerSwitch(MideaDishwasherEntity, SwitchEntity):
    """Turn the dishwasher on and off."""

    _attr_device_class = SwitchDeviceClass.SWITCH
    _attr_icon = "mdi:power"
    _attr_translation_key = "power"

    @property
    def unique_id(self) -> str:
        """Return a unique id derived from the config entry id."""
        return f"{self.coordinator.config_entry.entry_id}_power"

    @property
    def is_on(self) -> bool | None:
        """Return whether the dishwasher is on."""
        return self.coordinator.data.machine_state == MachineState.POWER_ON

    async def async_turn_on(self, **kwargs: bool) -> None:  # noqa: ARG002 -- part of the signature Home Assistant calls
        """Turn the dishwasher on."""
        client = self.coordinator.config_entry.runtime_data.client
        await async_run_command(self.coordinator, client.async_power_on())

    async def async_turn_off(self, **kwargs: bool) -> None:  # noqa: ARG002 -- part of the signature Home Assistant calls
        """Turn the dishwasher off."""
        client = self.coordinator.config_entry.runtime_data.client
        await async_run_command(self.coordinator, client.async_power_off())
