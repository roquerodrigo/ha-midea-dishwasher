import pytest

from custom_components.midea_dishwasher.api import MideaDishwasherApiClient

from ..dishwasher import DEVICE_ID, HOST, KEY, PORT, TOKEN


@pytest.fixture
def client(hass) -> MideaDishwasherApiClient:
    return MideaDishwasherApiClient(
        hass=hass,
        host=HOST,
        port=PORT,
        device_id=DEVICE_ID,
        token=bytes.fromhex(TOKEN),
        key=bytes.fromhex(KEY),
    )


async def test_it_reads_the_status_and_closes_the_connection(client, dishwasher):
    status = await client.async_get_status()
    assert status.cycle_state == "work"
    assert len(dishwasher.connections) == 1
    assert dishwasher.open_connections == 0


@pytest.mark.parametrize(
    ("method", "arguments", "command"),
    [
        ("async_power_on", (), "0801"),
        ("async_power_off", (), "0800"),
        ("async_cancel_work", (), "0801"),
        ("async_set_bright", (3,), "8403"),
        ("async_start_cycle", ("eco",), "080304"),
    ],
)
async def test_what_each_command_sends(client, dishwasher, method, arguments, command):
    await getattr(client, method)(*arguments)
    assert dishwasher.commands == [bytes.fromhex(command).ljust(38, b"\x00")]


async def test_a_level_out_of_range_is_never_sent(client, dishwasher):
    with pytest.raises(ValueError, match="not a valid"):
        await client.async_set_bright(6)
    assert not dishwasher.connections


async def test_an_unknown_program_is_never_sent(client, dishwasher):
    with pytest.raises(ValueError, match="not a valid"):
        await client.async_start_cycle("not-a-program")
    assert not dishwasher.connections
