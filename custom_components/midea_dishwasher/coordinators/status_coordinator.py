"""Coordinator that polls the status of the dishwasher."""

from typing import TYPE_CHECKING

from homeassistant.exceptions import ConfigEntryAuthFailed
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from ..api import (
    MideaDishwasherApiClientAuthenticationError,
    MideaDishwasherApiClientCommunicationError,
    MideaDishwasherApiClientError,
)
from ..const import DOMAIN, LOGGER, UNREACHABLE_POLLS_BEFORE_ISSUE
from ..repairs import (
    async_clear_unreachable_device_issue,
    async_raise_unreachable_device_issue,
)

if TYPE_CHECKING:
    from datetime import timedelta

    from homeassistant.core import HomeAssistant

    from ..api import MideaDishwasherApiClient
    from ..models import MideaDishwasherConfigEntry, MideaDishwasherStatus


class MideaDishwasherStatusCoordinator(DataUpdateCoordinator["MideaDishwasherStatus"]):
    """Poll the status of one dishwasher."""

    config_entry: MideaDishwasherConfigEntry

    def __init__(
        self,
        hass: HomeAssistant,
        config_entry: MideaDishwasherConfigEntry,
        client: MideaDishwasherApiClient,
        scan_interval: timedelta,
    ) -> None:
        """Initialize the coordinator with the polling interval of the entry."""
        super().__init__(
            hass=hass,
            logger=LOGGER,
            config_entry=config_entry,
            name=DOMAIN,
            update_interval=scan_interval,
            always_update=False,
        )
        self._client = client
        self._unreachable_polls = 0

    async def _async_update_data(self) -> MideaDishwasherStatus:
        """Read the status of the dishwasher."""
        try:
            status = await self._client.async_get_status()
        except MideaDishwasherApiClientAuthenticationError as exception:
            raise ConfigEntryAuthFailed(exception) from exception
        except MideaDishwasherApiClientCommunicationError as exception:
            self._register_unreachable_poll()
            raise UpdateFailed(exception) from exception
        except MideaDishwasherApiClientError as exception:
            raise UpdateFailed(exception) from exception
        self._unreachable_polls = 0
        async_clear_unreachable_device_issue(self.hass)
        return status

    def _register_unreachable_poll(self) -> None:
        """Count a poll nobody answered, raising the repair issue once persistent."""
        self._unreachable_polls += 1
        if self._unreachable_polls >= UNREACHABLE_POLLS_BEFORE_ISSUE:
            async_raise_unreachable_device_issue(self.hass)
