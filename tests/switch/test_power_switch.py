import pytest


@pytest.mark.parametrize(("cycle_state", "state"), [(0, "off"), (1, "on"), (3, "on")])
async def test_state(hass, poll, cycle_state, state):
    await poll(cycle_state=cycle_state)
    assert hass.states.get("switch.dishwasher_power").state == state
