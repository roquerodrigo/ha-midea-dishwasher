"""Client that talks to the dishwasher over the LAN."""

import asyncio
import threading
from contextlib import asynccontextmanager
from typing import TYPE_CHECKING

from midea_dishwasher_api import BrightLevel, Client, Mode, V3Error, V3Transport

from ..const import LOGGER
from .exceptions import (
    MideaDishwasherApiClientAuthenticationError,
    MideaDishwasherApiClientCommunicationError,
    MideaDishwasherApiClientError,
)
from .parsers import parse_status

if TYPE_CHECKING:
    from collections.abc import AsyncIterator, Callable

    from homeassistant.core import HomeAssistant

    from ..models import MideaDishwasherStatus


class MideaDishwasherApiClient:
    """
    Run the operations of the synchronous library in the executor, one at a time.

    Each operation opens its own session and closes it, which survives what a
    long-lived connection would not, such as a router that forgets it. The lock
    keeps them from overlapping, because the dishwasher accepts one connection.
    """

    def __init__(  # noqa: PLR0913, PLR0917 -- the address and the credentials are one bundle
        self,
        hass: HomeAssistant,
        host: str,
        port: int,
        device_id: int,
        token: bytes,
        key: bytes,
    ) -> None:
        """Initialize the client without connecting."""
        self._hass = hass
        self._host = host
        self._port = port
        self._device_id = device_id
        self._token = token
        self._key = key
        self._lock = asyncio.Lock()
        self._is_closed = False

    async def async_get_status(self) -> MideaDishwasherStatus:
        """Read the status of the dishwasher."""
        return await self._async_run(
            lambda client: parse_status(client.query_status()),
        )

    async def async_power_on(self) -> None:
        """Turn the dishwasher on."""
        await self._async_run(lambda client: client.power_on())

    async def async_power_off(self) -> None:
        """Turn the dishwasher off."""
        await self._async_run(lambda client: client.power_off())

    async def async_cancel_work(self) -> None:
        """Cancel the running cycle."""
        await self._async_run(lambda client: client.cancel_work())

    async def async_set_bright(self, level: int) -> None:
        """Set the rinse aid level, from 1 to 5."""
        bright = BrightLevel(level)
        await self._async_run(lambda client: client.set_bright(bright))

    async def async_start_cycle(self, mode: str, *, extra_drying: bool = False) -> None:
        """Start a wash cycle with the given program."""
        program = Mode(mode)
        await self._async_run(
            lambda client: client.start_to_work(program, extra_drying=extra_drying),
        )

    @asynccontextmanager
    async def async_paused(self) -> AsyncIterator[None]:
        """Leave the only connection of the dishwasher to somebody else meanwhile."""
        async with self._lock:
            yield

    async def async_close(self) -> None:
        """
        Refuse any other operation and wait for the one in flight.

        The library has no way to interrupt it. Its socket gives up after 10 s
        without data at each step, so against a dishwasher that goes quiet this
        takes about a minute at most. Once it returns, no connection is left.
        """
        self._is_closed = True
        async with self._lock:
            LOGGER.debug("Closed the client of the dishwasher")

    async def _async_run[Result](self, operation: Callable[[Client], Result]) -> Result:
        """
        Run an operation in the executor.

        A cancelled caller leaves at once, but its job does not: it may wait for a
        free thread, and then it sends nothing, or already have a connection. So
        the lock is released by the job, and no other connection opens until then.
        """
        await self._lock.acquire()
        if self._is_closed:
            self._lock.release()
            msg = "Failed to reach the dishwasher: the client is closed"
            raise MideaDishwasherApiClientCommunicationError(msg)
        is_cancelled = threading.Event()
        job = self._hass.async_add_executor_job(self._run, operation, is_cancelled)
        job.add_done_callback(self._async_finish)
        try:
            await asyncio.wait({job})
            return job.result()
        except asyncio.CancelledError:
            is_cancelled.set()
            raise

    def _async_finish[Result](self, job: asyncio.Future[Result]) -> None:
        """Let the next operation run."""
        self._lock.release()
        if not job.cancelled():
            # Nobody else reads the error of a job whose caller was cancelled.
            job.exception()

    def _run[Result](
        self, operation: Callable[[Client], Result], is_cancelled: threading.Event
    ) -> Result:
        """Open a session, run the operation and close the session."""
        transport = V3Transport(
            host=self._host,
            port=self._port,
            device_id=self._device_id,
            token=self._token,
            key=self._key,
        )
        try:
            _raise_if_cancelled(is_cancelled)
            _connect(transport)
            _raise_if_cancelled(is_cancelled)
            return operation(Client(send=transport))
        except V3Error as exception:
            # The handshake proved the credentials, so what fails after it is
            # the connection.
            msg = _describe(exception)
            raise MideaDishwasherApiClientCommunicationError(msg) from exception
        except (ValueError, OverflowError) as exception:
            # A malformed frame, or what the cryptography raises for one.
            msg = f"Failed to talk to the dishwasher: {exception}"
            raise MideaDishwasherApiClientError(msg) from exception
        finally:
            # The library leaves the socket open when the handshake fails.
            transport.close()


def _raise_if_cancelled(is_cancelled: threading.Event) -> None:
    """Stop before the next step of an operation nobody waits for any more."""
    if is_cancelled.is_set():
        msg = "Failed to reach the dishwasher: the operation was cancelled"
        raise MideaDishwasherApiClientError(msg)


def _connect(transport: V3Transport) -> None:
    """Open the session, telling a refused handshake from a network failure."""
    try:
        transport.connect()
    except V3Error as exception:
        msg = _describe(exception)
        if isinstance(exception.__cause__, OSError):
            raise MideaDishwasherApiClientCommunicationError(msg) from exception
        raise MideaDishwasherApiClientAuthenticationError(msg) from exception


def _describe(exception: V3Error) -> str:
    """Return the reason of a failure without the address the library adds to it."""
    cause = str(exception.__cause__ or "")
    return f"Failed to reach the dishwasher: {cause}" if cause else str(exception)
