from dataclasses import asdict

import pytest
from midea_dishwasher_api.protocol import assemble_frame
from midea_dishwasher_api.state import decode_response

from custom_components.midea_dishwasher.api import MideaDishwasherApiClientError
from custom_components.midea_dishwasher.api.parsers import parse_status

from ...dishwasher import ACKNOWLEDGEMENT, QUERY, RINSE_AID_LACK, SALT_LACK, status_body


def _parse(body):
    return parse_status(decode_response(assemble_frame(body, QUERY)))


def test_a_running_cycle():
    assert asdict(_parse(status_body())) == {
        "machine_state": "power_on",
        "cycle_state": "work",
        "mode": "eco",
        "extra_drying": True,
        "wash_stage": "main_wash",
        "error_code": "none",
        "left_time": 42,
        "door_closed": True,
        "bright_lack": False,
        "bright": 3,
        "softwater_lack": False,
        "temperature": 21,
    }


def test_a_dishwasher_that_is_off():
    status = _parse(status_body(cycle_state=0, mode=0))
    assert (status.machine_state, status.cycle_state) == ("power_off", "power_off")
    assert (status.mode, status.left_time) == (None, None)


def test_the_flags():
    status = _parse(status_body(flags=RINSE_AID_LACK | SALT_LACK))
    assert status.door_closed is False
    assert status.bright_lack is True
    assert status.softwater_lack is True


@pytest.mark.parametrize(
    ("byte", "field"),
    [
        ("cycle_state", "cycle_state"),
        ("mode", "mode"),
        ("wash_stage", "wash_stage"),
        ("error_code", "error_code"),
    ],
)
def test_a_value_the_library_does_not_know_is_none(byte, field):
    assert getattr(_parse(status_body(**{byte: 0x63})), field) is None


@pytest.mark.parametrize("body", [ACKNOWLEDGEMENT, b"\x08", b""])
def test_an_answer_without_a_status_is_an_error(body):
    with pytest.raises(MideaDishwasherApiClientError):
        _parse(body)


@pytest.mark.parametrize("length", range(2, 12))
def test_a_short_answer_leaves_nothing_that_looks_real(length):
    """The body is all ones, so that only a default of the library is falsy."""
    status = asdict(_parse((b"\x08" + b"\x03" + b"\x01" * 44)[:length]))
    assert not [field for field, value in status.items() if value in {False, "none"}]
    assert status["door_closed"] is None
    assert status["error_code"] is None


def test_the_shortest_complete_answer():
    status = _parse(status_body()[:12])
    assert status.door_closed is True
    assert status.error_code == "none"
    assert status.bright is None
