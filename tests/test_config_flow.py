import asyncio

import pytest
from homeassistant.config_entries import SOURCE_USER, ConfigEntryState
from homeassistant.data_entry_flow import FlowResultType

from custom_components.midea_dishwasher.const import DOMAIN

from .conftest import USER_INPUT
from .dishwasher import NOT_A_FRAME, REJECTED_HANDSHAKE

NEW_INPUT = {**USER_INPUT, "host": "192.168.5.101"}
OTHER_DISHWASHER = {**USER_INPUT, "device_id": 999}
UPDATES = pytest.mark.parametrize(
    ("start", "reason"),
    [
        ("start_reauth_flow", "reauth_successful"),
        ("start_reconfigure_flow", "reconfigure_successful"),
    ],
)
ERRORS = pytest.mark.parametrize(
    ("failure", "error"),
    [
        ({"handshake": REJECTED_HANDSHAKE}, "auth"),
        ({"unreachable": OSError(113, "No route to host")}, "connection"),
        ({"unreachable": ConnectionRefusedError()}, "connection"),
        ({"answer": b""}, "connection"),
        ({"packet": NOT_A_FRAME}, "unknown"),
    ],
)
MALFORMED = pytest.mark.parametrize(
    "changes",
    [{"token": "not-hex"}, {"token": "ab" * 4}, {"key": "not-hex"}, {"key": "ab" * 4}],
)


async def _start_user_flow(hass):
    return await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": SOURCE_USER}
    )


async def _submit(hass, flow, user_input):
    result = await hass.config_entries.flow.async_configure(flow["flow_id"], user_input)
    await hass.async_block_till_done()
    return result


def _fail(dishwasher, failure):
    for attribute, value in failure.items():
        setattr(dishwasher, attribute, value)


async def test_user_creates_the_entry(hass):
    flow = await _start_user_flow(hass)
    assert (flow["type"], flow["step_id"]) == (FlowResultType.FORM, "user")
    result = await _submit(hass, flow, USER_INPUT)
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["title"] == "Midea Dishwasher (192.168.5.100)"
    assert result["data"] == USER_INPUT
    assert result["result"].unique_id == str(USER_INPUT["device_id"])
    assert result["result"].state is ConfigEntryState.LOADED


async def test_user_stores_the_input_clean(hass):
    typed = {
        "host": " 192.168.5.100 ",
        "port": 6444.0,
        "device_id": float(USER_INPUT["device_id"]),
        "token": f" {USER_INPUT['token'].upper()} ",
        "key": f" {USER_INPUT['key'].upper()} ",
    }
    result = await _submit(hass, await _start_user_flow(hass), typed)
    assert result["data"] == USER_INPUT
    assert isinstance(result["data"]["port"], int)
    assert isinstance(result["data"]["device_id"], int)


@ERRORS
async def test_user_recovers_from_an_error(hass, dishwasher, failure, error):
    flow = await _start_user_flow(hass)
    _fail(dishwasher, failure)
    result = await _submit(hass, flow, USER_INPUT)
    assert result["errors"] == {"base": error}
    _fail(dishwasher, dict.fromkeys(failure))
    result = await _submit(hass, flow, USER_INPUT)
    assert result["type"] is FlowResultType.CREATE_ENTRY


@MALFORMED
async def test_malformed_credentials_are_never_sent(hass, dishwasher, changes):
    flow = await _start_user_flow(hass)
    result = await _submit(hass, flow, USER_INPUT | changes)
    assert result["errors"] == {"base": "invalid_credentials"}
    assert not dishwasher.connections


async def test_user_aborts_on_a_configured_dishwasher(hass, config_entry):
    result = await _submit(hass, await _start_user_flow(hass), USER_INPUT)
    assert result["reason"] == "already_configured"


@UPDATES
async def test_new_data_reloads_a_loaded_entry_once(
    hass, loaded_entry, dishwasher, start, reason
):
    flow = await getattr(loaded_entry, start)(hass)
    dishwasher.connections.clear()
    result = await _submit(hass, flow, NEW_INPUT)
    assert result["reason"] == reason
    assert loaded_entry.data == NEW_INPUT
    assert loaded_entry.state is ConfigEntryState.LOADED
    validation, *setups = dishwasher.connections
    assert validation is not None
    assert len(setups) == 1


@UPDATES
async def test_another_dishwasher_is_refused(hass, loaded_entry, start, reason):
    flow = await getattr(loaded_entry, start)(hass)
    result = await _submit(hass, flow, OTHER_DISHWASHER)
    assert result["reason"] == "wrong_device"
    assert loaded_entry.data == USER_INPUT


@ERRORS
async def test_reauth_recovers_from_an_error(
    hass, loaded_entry, dishwasher, failure, error
):
    flow = await loaded_entry.start_reauth_flow(hass)
    _fail(dishwasher, failure)
    result = await _submit(hass, flow, NEW_INPUT)
    assert result["errors"] == {"base": error}
    _fail(dishwasher, dict.fromkeys(failure))
    result = await _submit(hass, flow, NEW_INPUT)
    assert result["reason"] == "reauth_successful"


async def test_the_form_waits_for_the_poll_in_flight(hass, loaded_entry, dishwasher):
    flow = await loaded_entry.start_reconfigure_flow(hass)
    dishwasher.was_asked.clear()
    dishwasher.may_answer.clear()
    poll = hass.async_create_task(loaded_entry.runtime_data.coordinator.async_refresh())
    assert await hass.async_add_executor_job(dishwasher.was_asked.wait, 5)
    submission = hass.async_create_task(
        hass.config_entries.flow.async_configure(flow["flow_id"], NEW_INPUT)
    )
    await asyncio.wait({submission}, timeout=0.2)
    dishwasher.may_answer.set()
    await poll
    assert (await submission)["reason"] == "reconfigure_successful"
    await hass.async_block_till_done()
    assert dishwasher.most_open_connections == 1
