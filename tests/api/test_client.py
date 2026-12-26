import pytest

from custom_components.midea_dishwasher.api import (
    MideaDishwasherApiClient,
    MideaDishwasherApiClientAuthenticationError,
    MideaDishwasherApiClientCommunicationError,
    MideaDishwasherApiClientError,
)

from ..dishwasher import (
    BROKEN_ANSWERS,
    DEVICE_ID,
    HOST,
    KEY,
    NOT_A_FRAME,
    PORT,
    REFUSED_HANDSHAKES,
    TOKEN,
    UNALIGNED_PACKET,
)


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


@pytest.mark.parametrize("handshake", REFUSED_HANDSHAKES)
async def test_a_refused_handshake_may_be_the_credentials(
    client, dishwasher, handshake
):
    dishwasher.handshake = handshake
    with pytest.raises(MideaDishwasherApiClientAuthenticationError):
        await client.async_get_status()
    assert dishwasher.open_connections == 0


async def test_a_wrong_key_may_be_the_credentials(client, dishwasher):
    dishwasher.key = b"\x01" * 32
    with pytest.raises(MideaDishwasherApiClientAuthenticationError):
        await client.async_get_status()


@pytest.mark.parametrize("answer", BROKEN_ANSWERS)
async def test_what_breaks_after_the_handshake_is_the_connection(
    client, dishwasher, answer
):
    dishwasher.answer = answer
    with pytest.raises(MideaDishwasherApiClientCommunicationError):
        await client.async_get_status()
    assert dishwasher.open_connections == 0


@pytest.mark.parametrize("failing", ["handshake", "answer"])
async def test_a_dishwasher_that_keeps_quiet(client, dishwasher, failing):
    dishwasher.is_silent = True
    setattr(dishwasher, failing, b"")
    with pytest.raises(MideaDishwasherApiClientCommunicationError, match="Failed to"):
        await client.async_get_status()
    assert dishwasher.open_connections == 0


async def test_an_unreachable_dishwasher_without_its_address(client, dishwasher):
    dishwasher.unreachable = OSError(113, "No route to host")
    with pytest.raises(MideaDishwasherApiClientCommunicationError) as error:
        await client.async_get_status()
    assert "No route to host" in str(error.value)
    assert HOST not in str(error.value)


@pytest.mark.parametrize("packet", [NOT_A_FRAME, UNALIGNED_PACKET])
async def test_a_packet_that_makes_no_sense(client, dishwasher, packet):
    dishwasher.packet = packet
    with pytest.raises(MideaDishwasherApiClientError) as error:
        await client.async_get_status()
    assert type(error.value) is MideaDishwasherApiClientError


async def test_a_device_id_too_long_for_the_protocol(hass):
    client = MideaDishwasherApiClient(
        hass, HOST, PORT, 2**64, bytes.fromhex(TOKEN), bytes.fromhex(KEY)
    )
    with pytest.raises(MideaDishwasherApiClientError):
        await client.async_get_status()
