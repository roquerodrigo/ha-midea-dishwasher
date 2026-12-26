import pytest
from homeassistant.exceptions import HomeAssistantError, ServiceValidationError
from homeassistant.setup import async_setup_component
from probatio import Invalid
from pytest_homeassistant.common import MockConfigEntry

from custom_components.midea_dishwasher.const import DOMAIN


async def _start(hass, entry_id, mode="eco", **data):
    await hass.services.async_call(
        DOMAIN,
        "start_cycle",
        {"config_entry_id": entry_id, "mode": mode, **data},
        blocking=True,
    )


async def test_the_action_exists_without_an_entry(hass):
    assert await async_setup_component(hass, DOMAIN, {})
    assert hass.services.has_service(DOMAIN, "start_cycle")


@pytest.mark.parametrize(("data", "byte"), [({}, 0), ({"extra_drying": True}, 1)])
async def test_it_starts_the_program(hass, loaded_entry, dishwasher, data, byte):
    await _start(hass, loaded_entry.entry_id, "rapid", **data)
    [command] = dishwasher.commands
    assert command[:4] == bytes([0x08, 0x03, 0x07, byte])


async def test_an_unknown_program_is_refused(hass, loaded_entry, dishwasher):
    with pytest.raises(Invalid):
        await _start(hass, loaded_entry.entry_id, "not-a-program")
    assert not dishwasher.commands


async def test_an_unknown_entry_is_refused(hass, loaded_entry):
    other = MockConfigEntry(domain="another_domain")
    other.add_to_hass(hass)
    for entry_id in ("does-not-exist", other.entry_id):
        with pytest.raises(ServiceValidationError) as error:
            await _start(hass, entry_id)
        assert error.value.translation_key == "entry_not_found"


async def test_an_unloaded_entry_is_refused(hass, loaded_entry):
    await hass.config_entries.async_unload(loaded_entry.entry_id)
    with pytest.raises(ServiceValidationError) as error:
        await _start(hass, loaded_entry.entry_id)
    assert error.value.translation_key == "entry_not_loaded"


async def test_a_failure_reaches_the_user_translated(hass, loaded_entry, dishwasher):
    dishwasher.unreachable = OSError(113, "No route to host")
    with pytest.raises(HomeAssistantError) as error:
        await _start(hass, loaded_entry.entry_id)
    assert error.value.translation_key == "command_failed"
    assert "No route to host" in error.value.translation_placeholders["error"]
