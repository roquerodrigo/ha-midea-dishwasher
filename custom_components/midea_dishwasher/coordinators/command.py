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
    """Await a command and refresh, translating a failure of the client."""
    try:
        await command
    except MideaDishwasherApiClientError as exception:
        raise HomeAssistantError(
            translation_domain=DOMAIN,
            translation_key="command_failed",
            translation_placeholders={"error": str(exception)},
        ) from exception
    await coordinator.async_request_refresh()
