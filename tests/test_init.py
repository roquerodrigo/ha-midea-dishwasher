import asyncio
from datetime import timedelta
from importlib import import_module
from unittest.mock import patch

import pytest
from homeassistant.config_entries import ConfigEntryState
from homeassistant.const import STATE_UNAVAILABLE


async def test_setup_and_unload(hass, loaded_entry):
    assert loaded_entry.state is ConfigEntryState.LOADED
    assert await hass.config_entries.async_unload(loaded_entry.entry_id)
    await hass.async_block_till_done()
    assert loaded_entry.state is ConfigEntryState.NOT_LOADED
    assert {state.state for state in hass.states.async_all()} == {STATE_UNAVAILABLE}


async def test_the_default_polling_interval(loaded_entry):
    coordinator = loaded_entry.runtime_data.coordinator
    assert coordinator.update_interval == timedelta(seconds=30)


async def test_setup_retries_while_the_dishwasher_is_unreachable(
    hass, config_entry, dishwasher
):
    dishwasher.unreachable = OSError(113, "No route to host")
    await hass.config_entries.async_setup(config_entry.entry_id)
    assert config_entry.state is ConfigEntryState.SETUP_RETRY


@pytest.fixture
def impatient_home_assistant():
    """Make Home Assistant wait 10 ms, not 10 s, for what an entry leaves running."""
    wait = asyncio.wait

    async def _wait(futures, **options):
        if options.get("timeout") == 10:
            options["timeout"] = 0.01
        return await wait(futures, **options)

    with patch("homeassistant.config_entries.asyncio.wait", _wait):
        yield


async def test_a_reload_waits_for_the_connection_in_flight(
    hass, loaded_entry, dishwasher, impatient_home_assistant
):
    dishwasher.was_asked.clear()
    dishwasher.may_answer.clear()
    poll = hass.async_create_task(loaded_entry.runtime_data.coordinator.async_refresh())
    assert await hass.async_add_executor_job(dishwasher.was_asked.wait, 5)
    reload = hass.async_create_task(
        hass.config_entries.async_reload(loaded_entry.entry_id)
    )
    await asyncio.sleep(0.2)
    dishwasher.may_answer.set()
    await asyncio.gather(poll, reload)
    assert loaded_entry.state is ConfigEntryState.LOADED
    assert len(dishwasher.connections) == 3
    assert dishwasher.most_open_connections == 1


async def test_a_setup_that_failed_closes_its_client(hass, config_entry, dishwasher):
    dishwasher.unreachable = OSError(113, "No route to host")
    with patch(
        "custom_components.midea_dishwasher.MideaDishwasherApiClient.async_close",
        autospec=True,
    ) as close:
        await hass.config_entries.async_setup(config_entry.entry_id)
    assert config_entry.state is ConfigEntryState.SETUP_RETRY
    close.assert_awaited_once()


async def test_polls_buttons_and_actions_never_overlap(hass, loaded_entry, dishwasher):
    dishwasher.was_asked.clear()
    dishwasher.may_answer.clear()
    operations = asyncio.gather(
        loaded_entry.runtime_data.coordinator.async_refresh(),
        hass.services.async_call(
            "button",
            "press",
            {"entity_id": "button.dishwasher_cancel_cycle"},
            blocking=True,
        ),
        hass.services.async_call(
            "switch",
            "turn_on",
            {"entity_id": "switch.dishwasher_power"},
            blocking=True,
        ),
        hass.services.async_call(
            "midea_dishwasher",
            "start_cycle",
            {"config_entry_id": loaded_entry.entry_id, "mode": "eco"},
            blocking=True,
        ),
    )
    assert await hass.async_add_executor_job(dishwasher.was_asked.wait, 5)
    await asyncio.sleep(0.1)
    dishwasher.may_answer.set()
    await operations
    await hass.async_block_till_done()
    assert len(dishwasher.commands) == 3
    assert dishwasher.most_open_connections == 1


@pytest.mark.parametrize(
    ("platform", "updates"),
    [("binary_sensor", 0), ("button", 1), ("number", 1), ("sensor", 0), ("switch", 1)],
)
def test_platforms_send_their_commands_one_by_one(platform, updates):
    module = import_module(f"custom_components.midea_dishwasher.{platform}")
    assert updates == module.PARALLEL_UPDATES
