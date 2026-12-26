from typing import TYPE_CHECKING

import pytest
from pytest_homeassistant.common import MockConfigEntry

from custom_components.midea_dishwasher.const import DOMAIN

from .dishwasher import FakeDishwasher, status_body

if TYPE_CHECKING:
    from collections.abc import Awaitable, Callable, Generator

VALID_TOKEN = "ab" * 64
VALID_KEY = "cd" * 32
USER_INPUT = {
    "host": "192.168.5.100",
    "port": 6444,
    "device_id": 151732606394621,
    "token": VALID_TOKEN,
    "key": VALID_KEY,
}


@pytest.fixture(autouse=True)
def fail_on_deprecated_usage(caplog) -> Generator:
    yield
    assert not [
        record.getMessage()
        for phase in ("setup", "call")
        for record in caplog.get_records(phase)
        if record.name == "homeassistant.helpers.frame"
    ]


@pytest.fixture(autouse=True)
def dishwasher() -> Generator[FakeDishwasher]:
    """Stand in for the network, so that no test reaches a real dishwasher."""
    with FakeDishwasher().on_the_network() as dishwasher:
        yield dishwasher
        dishwasher.may_answer.set()
        dishwasher.may_shake_hands.set()


@pytest.fixture
def config_entry(hass) -> MockConfigEntry:
    entry = MockConfigEntry(
        domain=DOMAIN,
        title=f"Midea Dishwasher ({USER_INPUT['host']})",
        data=USER_INPUT,
        unique_id=str(USER_INPUT["device_id"]),
    )
    entry.add_to_hass(hass)
    return entry


@pytest.fixture
async def loaded_entry(hass, config_entry) -> MockConfigEntry:
    assert await hass.config_entries.async_setup(config_entry.entry_id)
    await hass.async_block_till_done()
    return config_entry


@pytest.fixture
def poll(hass, loaded_entry, dishwasher) -> Callable[..., Awaitable[None]]:
    """Return how to poll, optionally after some fields of the status changed."""

    async def _poll(**changes: int) -> None:
        if changes:
            dishwasher.status = status_body(**changes)
        await loaded_entry.runtime_data.coordinator.async_refresh()
        await hass.async_block_till_done()

    return _poll
