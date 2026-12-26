import json

from custom_components.midea_dishwasher.diagnostics import (
    async_get_config_entry_diagnostics,
)

from .conftest import USER_INPUT


async def test_diagnostics_hold_no_identifier(hass, loaded_entry):
    diagnostics = await async_get_config_entry_diagnostics(hass, loaded_entry)
    assert diagnostics["entry"]["data"]["port"] == USER_INPUT["port"]
    assert diagnostics["coordinator_data"]["machine_state"] == "power_on"
    dump = json.dumps(diagnostics)
    identifiers = [str(USER_INPUT[key]) for key in USER_INPUT if key != "port"]
    assert not [value for value in identifiers if value in dump]


async def test_diagnostics_of_an_entry_that_failed_to_load(
    hass, config_entry, dishwasher
):
    dishwasher.unreachable = OSError(113, "No route to host")
    await hass.config_entries.async_setup(config_entry.entry_id)
    diagnostics = await async_get_config_entry_diagnostics(hass, config_entry)
    assert diagnostics["coordinator_data"] is None
