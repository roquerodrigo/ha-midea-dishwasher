from datetime import timedelta

from homeassistant.const import STATE_UNAVAILABLE
from pytest_homeassistant.common import async_fire_time_changed

from custom_components.midea_dishwasher.api import MideaDishwasherApiClient
from custom_components.midea_dishwasher.const import DOMAIN
from custom_components.midea_dishwasher.coordinators import (
    MideaDishwasherStatusCoordinator,
)

from ..dishwasher import DEVICE_ID, HOST, KEY, PORT, TOKEN

STATUS = "sensor.dishwasher_status"


def test_the_coordinator_belongs_to_the_entry(hass, config_entry):
    """Inside a setup, Home Assistant fills the entry in from the context."""
    coordinator = MideaDishwasherStatusCoordinator(
        hass=hass,
        config_entry=config_entry,
        client=MideaDishwasherApiClient(
            hass, HOST, PORT, DEVICE_ID, bytes.fromhex(TOKEN), bytes.fromhex(KEY)
        ),
        scan_interval=timedelta(seconds=30),
    )
    assert coordinator.config_entry is config_entry
    assert coordinator.name == DOMAIN


async def test_the_entry_polls_on_its_interval(hass, freezer, loaded_entry, dishwasher):
    polls = len(dishwasher.connections)
    freezer.tick(loaded_entry.runtime_data.coordinator.update_interval * 1.1)
    async_fire_time_changed(hass)
    await hass.async_block_till_done(wait_background_tasks=True)
    assert len(dishwasher.connections) == polls + 1


async def test_the_poll_after_a_failed_one_recovers(hass, poll, dishwasher):
    dishwasher.unreachable = OSError(113, "No route to host")
    await poll()
    assert hass.states.get(STATUS).state == STATE_UNAVAILABLE
    dishwasher.unreachable = None
    await poll()
    assert hass.states.get(STATUS).state == "work"
