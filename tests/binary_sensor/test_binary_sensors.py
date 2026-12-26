import pytest
from homeassistant.const import STATE_UNAVAILABLE, STATE_UNKNOWN

from ..dishwasher import (
    ACKNOWLEDGEMENT,
    DOOR_CLOSED,
    RINSE_AID_LACK,
    SALT_LACK,
    status_body,
)


@pytest.mark.parametrize(
    ("entity", "changes", "state"),
    [
        ("door", {"flags": DOOR_CLOSED}, "off"),
        ("door", {"flags": 0}, "on"),
        ("extra_drying", {"extra_drying": 1}, "on"),
        ("extra_drying", {"extra_drying": 0}, "off"),
        ("rinse_aid", {"flags": RINSE_AID_LACK}, "on"),
        ("rinse_aid", {"flags": 0}, "off"),
        ("salt", {"flags": SALT_LACK}, "on"),
        ("salt", {"flags": 0}, "off"),
    ],
)
async def test_states(hass, poll, entity, changes, state):
    await poll(**changes)
    assert hass.states.get(f"binary_sensor.dishwasher_{entity}").state == state


@pytest.mark.parametrize(
    ("body", "state"),
    [(ACKNOWLEDGEMENT, STATE_UNAVAILABLE), (status_body()[:4], STATE_UNKNOWN)],
    ids=["no status", "short status"],
)
async def test_what_the_dishwasher_did_not_say_is_not_a_state(
    hass, poll, dishwasher, body, state
):
    dishwasher.status = body
    await poll()
    states = {entity.state for entity in hass.states.async_all("binary_sensor")}
    assert states == {state}
