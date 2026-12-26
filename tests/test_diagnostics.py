from custom_components.midea_dishwasher.diagnostics import (
    async_get_config_entry_diagnostics,
)


async def test_diagnostics_hold_the_status(hass, loaded_entry):
    diagnostics = await async_get_config_entry_diagnostics(hass, loaded_entry)
    assert diagnostics["coordinator_data"]["machine_state"] == "power_on"
