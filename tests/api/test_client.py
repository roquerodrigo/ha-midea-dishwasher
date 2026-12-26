import asyncio
import gc
import threading
from types import SimpleNamespace
from unittest.mock import Mock, patch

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
    with pytest.raises(MideaDishwasherApiClientCommunicationError, match="timed out"):
        await client.async_get_status()
    assert dishwasher.open_connections == 0


async def test_a_dishwasher_that_never_answers_the_question(client):
    """The library fails with a cause that has no text once the time is over."""
    clock = SimpleNamespace(monotonic=Mock(side_effect=[0, 100]))
    with (
        patch("midea_dishwasher_api.transport.v3_transport.time", clock),
        pytest.raises(MideaDishwasherApiClientCommunicationError, match="in time"),
    ):
        await client.async_get_status()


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


async def _wait_until_asked(hass, dishwasher):
    assert await hass.async_add_executor_job(dishwasher.was_asked.wait, 5)


async def test_operations_never_overlap(hass, client, dishwasher):
    dishwasher.may_answer.clear()
    operations = asyncio.gather(
        client.async_get_status(),
        client.async_power_on(),
        client.async_start_cycle("eco"),
        client.async_get_status(),
    )
    await _wait_until_asked(hass, dishwasher)
    await asyncio.sleep(0.1)
    dishwasher.may_answer.set()
    await operations
    assert len(dishwasher.connections) == 4
    assert dishwasher.most_open_connections == 1


async def test_a_cancelled_operation_holds_the_dishwasher_until_it_ends(
    hass, client, dishwasher, caplog
):
    dishwasher.may_answer.clear()
    cancelled = asyncio.create_task(client.async_get_status())
    await _wait_until_asked(hass, dishwasher)
    cancelled.cancel()
    await asyncio.wait({cancelled}, timeout=1)
    assert cancelled.cancelled()

    following = asyncio.create_task(client.async_get_status())
    await asyncio.wait({following}, timeout=0.1)
    assert len(dishwasher.connections) == 1

    dishwasher.answers = [b""]
    dishwasher.may_answer.set()
    assert (await following).cycle_state == "work"
    assert dishwasher.most_open_connections == 1
    del cancelled
    gc.collect()
    await asyncio.sleep(0)
    assert "never retrieved" not in caplog.text


@pytest.fixture
async def busy_executor(hass):
    """Take every thread of the executor until the returned event is set."""
    is_free = threading.Event()
    threads = hass.loop._default_executor._max_workers
    jobs = [hass.async_add_executor_job(is_free.wait, 10) for _ in range(threads)]
    yield is_free
    is_free.set()
    await asyncio.gather(*jobs)


@pytest.mark.parametrize(
    ("method", "arguments"),
    [
        ("async_get_status", ()),
        ("async_power_on", ()),
        ("async_power_off", ()),
        ("async_cancel_work", ()),
        ("async_set_bright", (3,)),
        ("async_start_cycle", ("eco",)),
    ],
)
async def test_an_operation_cancelled_in_the_queue_never_connects(
    client, dishwasher, busy_executor, method, arguments
):
    cancelled = asyncio.create_task(getattr(client, method)(*arguments))
    await asyncio.sleep(0)
    cancelled.cancel()
    await asyncio.wait({cancelled}, timeout=1)
    assert cancelled.cancelled()
    following = asyncio.create_task(client.async_power_on())
    busy_executor.set()
    await following
    assert len(dishwasher.connections) == 1
    assert [command[:2] for command in dishwasher.commands] == [b"\x08\x01"]


async def test_a_command_cancelled_during_the_handshake_is_never_sent(
    hass, client, dishwasher
):
    dishwasher.may_shake_hands.clear()
    cancelled = asyncio.create_task(client.async_start_cycle("eco"))
    assert await hass.async_add_executor_job(dishwasher.was_reached.wait, 5)
    cancelled.cancel()
    await asyncio.wait({cancelled}, timeout=1)
    dishwasher.may_shake_hands.set()
    await client.async_get_status()
    assert not dishwasher.commands
    assert dishwasher.most_open_connections == 1


async def test_a_job_home_assistant_cancels_leaves_no_error_behind(
    hass, client, dishwasher, busy_executor, caplog
):
    before = hass._background_tasks | hass._tasks
    operation = asyncio.create_task(client.async_power_on())
    await asyncio.sleep(0)
    [job] = (hass._background_tasks | hass._tasks) - before - {operation}
    job.cancel()
    await asyncio.wait({operation}, timeout=1)
    assert operation.cancelled()
    assert "Error doing job" not in caplog.text
    busy_executor.set()
    await client.async_get_status()
    assert not dishwasher.commands


async def test_closing_waits_for_the_operation_in_flight(hass, client, dishwasher):
    dishwasher.may_answer.clear()
    in_flight = asyncio.create_task(client.async_power_on())
    await _wait_until_asked(hass, dishwasher)
    waiting = asyncio.create_task(client.async_power_off())
    closing = asyncio.create_task(client.async_close())
    await asyncio.wait({closing}, timeout=0.1)
    assert not closing.done()

    dishwasher.may_answer.set()
    await in_flight
    await closing
    assert dishwasher.open_connections == 0
    with pytest.raises(MideaDishwasherApiClientCommunicationError, match="closed"):
        await waiting
    with pytest.raises(MideaDishwasherApiClientCommunicationError, match="closed"):
        await client.async_get_status()
    assert len(dishwasher.connections) == 1
