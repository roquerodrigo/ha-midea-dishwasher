import pytest

from ..dishwasher import DOOR_CLOSED, RINSE_AID_LACK, SALT_LACK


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
