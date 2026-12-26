import asyncio
from unittest.mock import patch

import pytest
from homeassistant.exceptions import HomeAssistantError

from ..dishwasher import status_body

POWER = "switch.dishwasher_power"
COMMANDS = [
    ("button.press", "button.dishwasher_cancel_cycle", {}),
    ("button.press", "button.dishwasher_start_eco_cycle", {}),
    ("button.press", "button.dishwasher_start_intensive_cycle", {}),
    ("number.set_value", "number.dishwasher_rinse_aid_level", {"value": 5}),
    ("switch.turn_on", POWER, {}),
    ("switch.turn_off", POWER, {}),
]


async def _call(hass, action, entity_id, data):
    await hass.services.async_call(
        *action.split("."), {"entity_id": entity_id, **data}, blocking=True
    )


@pytest.mark.parametrize("command", COMMANDS)
async def test_every_command_fails_with_a_translated_error(
    hass, loaded_entry, dishwasher, command
):
    dishwasher.unreachable = OSError(113, "No route to host")
    with pytest.raises(HomeAssistantError) as error:
        await _call(hass, *command)
    assert error.value.translation_key == "command_failed"
    assert "No route to host" in error.value.translation_placeholders["error"]


async def test_a_command_shows_its_effect(hass, loaded_entry, dishwasher):
    dishwasher.status = status_body(cycle_state=0)
    await _call(hass, "switch.turn_off", POWER, {})
    assert hass.states.get(POWER).state == "off"


async def test_a_command_whose_answer_was_lost_reads_the_status(
    hass, loaded_entry, dishwasher
):
    dishwasher.status = status_body(cycle_state=0)
    dishwasher.answers = [b""]
    with pytest.raises(HomeAssistantError):
        await _call(hass, "switch.turn_off", POWER, {})
    await hass.async_block_till_done(wait_background_tasks=True)
    assert len(dishwasher.commands) == 1
    assert hass.states.get(POWER).state == "off"


async def test_a_cancelled_command_reads_the_status(hass, loaded_entry, dishwasher):
    dishwasher.was_asked.clear()
    dishwasher.may_answer.clear()
    call = asyncio.create_task(_call(hass, "switch.turn_off", POWER, {}))
    assert await hass.async_add_executor_job(dishwasher.was_asked.wait, 5)
    call.cancel()
    await asyncio.wait({call}, timeout=1)
    assert call.cancelled()
    dishwasher.status = status_body(cycle_state=0)
    dishwasher.may_answer.set()
    await hass.async_block_till_done(wait_background_tasks=True)
    assert hass.states.get(POWER).state == "off"


async def test_the_refresh_after_a_failure_ends_with_the_entry(
    hass, loaded_entry, dishwasher
):
    has_ended = asyncio.Event()

    async def _endless_refresh():
        try:
            await asyncio.Event().wait()
        finally:
            has_ended.set()

    dishwasher.answers = [b""]
    coordinator = loaded_entry.runtime_data.coordinator
    with patch.object(coordinator, "async_request_refresh", _endless_refresh):
        with pytest.raises(HomeAssistantError):
            await _call(hass, "switch.turn_off", POWER, {})
        await hass.config_entries.async_unload(loaded_entry.entry_id)
    assert has_ended.is_set()
