from datetime import timedelta
from unittest.mock import Mock

import pytest
from homeassistant.config_entries import SOURCE_REAUTH, ConfigEntryState
from homeassistant.const import STATE_UNAVAILABLE
from homeassistant.helpers import issue_registry as ir
from pytest_homeassistant.common import MockConfigEntry, async_fire_time_changed

from custom_components.midea_dishwasher.api import MideaDishwasherApiClient
from custom_components.midea_dishwasher.const import (
    DOMAIN,
    REFUSED_HANDSHAKES_BEFORE_REAUTH,
)
from custom_components.midea_dishwasher.coordinators import (
    MideaDishwasherStatusCoordinator,
)
from custom_components.midea_dishwasher.coordinators.refused_handshakes import (
    REFUSED_HANDSHAKES,
)

from ..conftest import USER_INPUT
from ..dishwasher import (
    BROKEN_ANSWERS,
    DEVICE_ID,
    HOST,
    KEY,
    NOT_A_FRAME,
    PORT,
    REJECTED_HANDSHAKE,
    TOKEN,
)

STATUS = "sensor.dishwasher_status"
UNREACHABLE = OSError(113, "No route to host")


def _reauth_flows(hass) -> list[str]:
    return [
        flow["flow_id"]
        for flow in hass.config_entries.flow.async_progress()
        if flow["context"]["source"] == SOURCE_REAUTH
    ]


async def _retry_setup(hass, freezer) -> None:
    """Let Home Assistant repeat a setup that failed."""
    freezer.tick(timedelta(minutes=15))
    async_fire_time_changed(hass)
    await hass.async_block_till_done(wait_background_tasks=True)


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
    dishwasher.unreachable = UNREACHABLE
    await poll()
    assert hass.states.get(STATUS).state == STATE_UNAVAILABLE
    dishwasher.unreachable = None
    await poll()
    assert hass.states.get(STATUS).state == "work"


@pytest.mark.parametrize("answer", BROKEN_ANSWERS)
async def test_a_broken_answer_never_asks_for_credentials(
    hass, poll, dishwasher, answer
):
    dishwasher.answer = answer
    for _ in range(REFUSED_HANDSHAKES_BEFORE_REAUTH + 1):
        await poll()
    assert hass.states.get(STATUS).state == STATE_UNAVAILABLE
    assert not _reauth_flows(hass)
    dishwasher.answer = None
    await poll()
    assert hass.states.get(STATUS).state == "work"


def test_how_many_refused_handshakes_ask_for_credentials():
    assert REFUSED_HANDSHAKES_BEFORE_REAUTH == 3


async def test_handshakes_refused_in_a_row_ask_for_credentials_once(
    hass, poll, dishwasher
):
    dishwasher.handshake = REJECTED_HANDSHAKE
    for _ in range(REFUSED_HANDSHAKES_BEFORE_REAUTH - 1):
        await poll()
        assert hass.states.get(STATUS).state == STATE_UNAVAILABLE
        assert not _reauth_flows(hass)
    await poll()
    flows = _reauth_flows(hass)
    assert len(flows) == 1
    await poll()
    assert _reauth_flows(hass) == flows


async def test_the_polling_goes_on_while_the_credentials_are_asked_for(
    hass, freezer, loaded_entry, poll, dishwasher
):
    dishwasher.handshake = REJECTED_HANDSHAKE
    for _ in range(REFUSED_HANDSHAKES_BEFORE_REAUTH):
        await poll()
    assert _reauth_flows(hass)
    dishwasher.handshake = None
    freezer.tick(loaded_entry.runtime_data.coordinator.update_interval * 1.1)
    async_fire_time_changed(hass)
    await hass.async_block_till_done(wait_background_tasks=True)
    assert hass.states.get(STATUS).state == "work"
    assert not _reauth_flows(hass)
    assert not ir.async_get(hass).issues


@pytest.mark.parametrize(
    "between",
    [{}, {"unreachable": UNREACHABLE}, {"packet": NOT_A_FRAME}],
    ids=["a good poll", "nobody", "a malformed answer"],
)
async def test_handshakes_refused_now_and_then_do_not(hass, poll, dishwasher, between):
    for _ in range(2):
        dishwasher.handshake = REJECTED_HANDSHAKE
        for _ in range(REFUSED_HANDSHAKES_BEFORE_REAUTH - 1):
            await poll()
        assert not _reauth_flows(hass)
        dishwasher.handshake = None
        for attribute, value in between.items():
            setattr(dishwasher, attribute, value)
        await poll()
        for attribute in between:
            setattr(dishwasher, attribute, None)


async def test_the_setup_is_never_held_by_a_refused_handshake(
    hass, freezer, config_entry, dishwasher
):
    dishwasher.handshake = REJECTED_HANDSHAKE
    await hass.config_entries.async_setup(config_entry.entry_id)
    assert config_entry.state is ConfigEntryState.SETUP_RETRY
    assert len(dishwasher.connections) == 1
    dishwasher.handshake = None
    await _retry_setup(hass, freezer)
    assert config_entry.state is ConfigEntryState.LOADED


async def test_the_retries_of_the_setup_count_together(
    hass, freezer, config_entry, dishwasher
):
    dishwasher.handshake = REJECTED_HANDSHAKE
    await hass.config_entries.async_setup(config_entry.entry_id)
    for _ in range(REFUSED_HANDSHAKES_BEFORE_REAUTH - 2):
        await _retry_setup(hass, freezer)
        assert not _reauth_flows(hass)
    await _retry_setup(hass, freezer)
    assert len(_reauth_flows(hass)) == 1
    assert config_entry.state is ConfigEntryState.SETUP_RETRY

    dishwasher.handshake = None
    await _retry_setup(hass, freezer)
    assert config_entry.state is ConfigEntryState.LOADED
    assert not _reauth_flows(hass)


async def test_each_entry_has_its_own_count(hass, freezer, config_entry, dishwasher):
    other = MockConfigEntry(
        domain=DOMAIN, data=USER_INPUT | {"device_id": 2}, unique_id="2"
    )
    other.add_to_hass(hass)
    dishwasher.handshake = REJECTED_HANDSHAKE
    await hass.config_entries.async_setup(config_entry.entry_id)
    await _retry_setup(hass, freezer)
    assert hass.data[REFUSED_HANDSHAKES] == {
        config_entry.entry_id: 2,
        other.entry_id: 2,
    }
    assert not _reauth_flows(hass)


async def test_a_removed_entry_leaves_no_count_behind(hass, config_entry, dishwasher):
    dishwasher.handshake = REJECTED_HANDSHAKE
    await hass.config_entries.async_setup(config_entry.entry_id)
    assert hass.data[REFUSED_HANDSHAKES] == {config_entry.entry_id: 1}
    await hass.config_entries.async_remove(config_entry.entry_id)
    assert hass.data[REFUSED_HANDSHAKES] == {}


async def test_an_equal_status_updates_no_entity(loaded_entry, poll):
    listener = Mock()
    loaded_entry.runtime_data.coordinator.async_add_listener(listener)
    await poll()
    listener.assert_not_called()
    await poll(temperature=55)
    listener.assert_called_once_with()


@pytest.mark.parametrize(
    ("failure", "level"),
    [
        ({"unreachable": UNREACHABLE}, "INFO"),
        ({"packet": NOT_A_FRAME}, "ERROR"),
        ({"handshake": REJECTED_HANDSHAKE}, "ERROR"),
    ],
)
async def test_a_failure_is_logged_once(poll, dishwasher, caplog, failure, level):
    [(attribute, value)] = failure.items()
    setattr(dishwasher, attribute, value)
    caplog.clear()
    await poll()
    await poll()
    [record] = [
        record
        for record in caplog.records
        if record.name == "custom_components.midea_dishwasher"
        and "Failed to read the dishwasher" in record.getMessage()
        and record.levelname != "DEBUG"
    ]
    assert record.levelname == level
