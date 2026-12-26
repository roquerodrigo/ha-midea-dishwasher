import pytest
from homeassistant.core import State
from pytest_homeassistant.common import mock_restore_cache

from ..dishwasher import status_body

ENTITY_ID = "sensor.dishwasher_cycle_progress"


@pytest.fixture
def progress(hass, poll):
    async def _progress(**changes: int) -> tuple[str, int | None]:
        await poll(**changes)
        state = hass.states.get(ENTITY_ID)
        return state.state, state.attributes.get("cycle_total_minutes")

    return _progress


async def test_it_follows_the_time_left(progress):
    assert await progress(left_time=42) == ("0", 42)
    assert await progress(left_time=21) == ("50", 42)
    assert await progress(left_time=20) == ("52", 42)
    assert await progress(left_time=0) == ("100", 42)


async def test_a_longer_time_left_is_the_new_length(progress):
    assert await progress(left_time=60) == ("0", 60)


async def test_the_length_is_dropped_when_the_cycle_ends(progress):
    assert await progress(cycle_state=1) == ("unknown", None)
    assert await progress(left_time=20) == ("0", 20)


async def test_an_unknown_state_keeps_the_length(progress):
    assert await progress(cycle_state=0x63) == ("unknown", 42)
    assert await progress(left_time=21) == ("50", 42)


async def test_a_missing_time_left_keeps_the_length(hass, poll, dishwasher):
    dishwasher.status = status_body()[:4]
    await poll()
    state = hass.states.get(ENTITY_ID)
    assert (state.state, state.attributes["cycle_total_minutes"]) == ("unknown", 42)


async def test_a_cycle_without_a_length_has_no_progress(progress):
    await progress(cycle_state=1)
    assert await progress(left_time=0) == ("unknown", 0)


@pytest.mark.parametrize(
    ("stored", "expected"),
    [
        ({"cycle_total_minutes": 84}, ("50", 84)),
        # Shorter than the time left, so it belongs to another cycle.
        ({"cycle_total_minutes": 20}, ("0", 42)),
        ({"cycle_total_minutes": "84"}, ("0", 42)),
        ({"cycle_total_minutes": 0}, ("0", 42)),
        ({}, ("0", 42)),
    ],
)
async def test_the_length_survives_a_restart(hass, config_entry, stored, expected):
    mock_restore_cache(hass, [State(ENTITY_ID, "50", stored)])
    await hass.config_entries.async_setup(config_entry.entry_id)
    await hass.async_block_till_done()
    state = hass.states.get(ENTITY_ID)
    assert (state.state, state.attributes["cycle_total_minutes"]) == expected
