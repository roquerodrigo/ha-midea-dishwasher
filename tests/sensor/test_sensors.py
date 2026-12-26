import pytest


@pytest.mark.parametrize(
    ("entity", "changes", "state"),
    [
        ("status", {"cycle_state": 0}, "power_off"),
        ("status", {"cycle_state": 1}, "idle"),
        ("program", {"mode": 7}, "rapid"),
        ("program", {"mode": 0}, "unknown"),
        ("progress", {"wash_stage": 5}, "finish"),
        ("error_code", {"error_code": 1}, "water_supply"),
        ("temperature", {"temperature": 55}, "55"),
        ("time_remaining", {"left_time": 90}, "1.5"),
        ("time_remaining", {"cycle_state": 1}, "unknown"),
    ],
)
async def test_states(hass, poll, entity, changes, state):
    await poll(**changes)
    assert hass.states.get(f"sensor.dishwasher_{entity}").state == state


@pytest.mark.parametrize("entity", ["status", "program", "progress", "error_code"])
async def test_a_value_the_library_does_not_know_is_unknown(hass, poll, entity):
    await poll(cycle_state=0x63, mode=0x63, wash_stage=0x63, error_code=0x63)
    assert hass.states.get(f"sensor.dishwasher_{entity}").state == "unknown"
