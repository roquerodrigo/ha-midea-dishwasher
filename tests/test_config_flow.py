import pytest
from homeassistant.config_entries import SOURCE_USER, ConfigEntryState
from homeassistant.data_entry_flow import FlowResultType

from custom_components.midea_dishwasher.const import DOMAIN

from .conftest import USER_INPUT
from .dishwasher import REJECTED_HANDSHAKE

OTHER_DISHWASHER = {**USER_INPUT, "device_id": 999}
UPDATES = pytest.mark.parametrize(
    ("start", "step", "reason"),
    [
        ("start_reauth_flow", "reauth_confirm", "reauth_successful"),
        ("start_reconfigure_flow", "reconfigure", "reconfigure_successful"),
    ],
)
ERRORS = pytest.mark.parametrize(
    ("failure", "error"),
    [
        ({"handshake": REJECTED_HANDSHAKE}, "auth"),
        ({"unreachable": OSError(113, "No route to host")}, "connection"),
        ({"unreachable": ConnectionRefusedError()}, "connection"),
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
async def test_another_dishwasher_is_refused(hass, loaded_entry, start, step, reason):
    flow = await getattr(loaded_entry, start)(hass)
    result = await _submit(hass, flow, OTHER_DISHWASHER)
    assert result["reason"] == "wrong_device"
    assert loaded_entry.data == USER_INPUT
