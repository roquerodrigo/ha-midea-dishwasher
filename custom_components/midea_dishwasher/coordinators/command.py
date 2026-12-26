"""Send a command to the dishwasher on behalf of an entity or an action."""

from typing import TYPE_CHECKING

from homeassistant.exceptions import HomeAssistantError

from ..api import MideaDishwasherApiClientError
from ..const import DOMAIN

if TYPE_CHECKING:
    from collections.abc import Awaitable

    from .status_coordinator import MideaDishwasherStatusCoordinator


async def async_run_command(
    coordinator: MideaDishwasherStatusCoordinator,
    command: Awaitable[None],
) -> None:
    """
    Await a command and refresh, translating a failure of the client.

    A command that failed or was cancelled may still have reached the dishwasher,
    so the status is read again, in the background for the person not to wait for
    a dishwasher that does not answer.
    """
    try:
        await command
    except BaseException as exception:
        coordinator.config_entry.async_create_background_task(
            coordinator.hass,
            coordinator.async_request_refresh(),
            name="midea_dishwasher refresh after a failed command",
        )
        if not isinstance(exception, MideaDishwasherApiClientError):
            raise
        raise HomeAssistantError(
            translation_domain=DOMAIN,
            translation_key="command_failed",
            translation_placeholders={"error": str(exception)},
        ) from exception
    await coordinator.async_request_refresh()
