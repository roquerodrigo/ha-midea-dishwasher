"""Coordinator that polls the status of the dishwasher."""

from typing import TYPE_CHECKING

from homeassistant.config_entries import SOURCE_REAUTH, ConfigEntryState
from homeassistant.helpers.update_coordinator import (
    DataUpdateCoordinator,
    UpdateFailed,
    UpdateFailedUnreachable,
)

from ..api import (
    MideaDishwasherApiClientAuthenticationError,
    MideaDishwasherApiClientCommunicationError,
    MideaDishwasherApiClientError,
)
from ..const import (
    DOMAIN,
    LOGGER,
    REFUSED_HANDSHAKES_BEFORE_REAUTH,
    UNREACHABLE_POLLS_BEFORE_ISSUE,
)
from ..issues import (
    async_create_unreachable_device_issue,
    async_delete_unreachable_device_issue,
)
from .refused_handshakes import (
    async_count_refused_handshake,
    async_forget_refused_handshakes,
)

if TYPE_CHECKING:
    from datetime import timedelta

    from homeassistant.core import HomeAssistant

    from ..api import MideaDishwasherApiClient
    from ..models import MideaDishwasherConfigEntry, MideaDishwasherStatus


class MideaDishwasherStatusCoordinator(DataUpdateCoordinator["MideaDishwasherStatus"]):
    """
    Poll the status of one dishwasher.

    A failed poll makes the entities unavailable at once, with no grace period: a
    dishwasher that left the network is itself the news.
    """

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
            self._register_refused_handshake()
            raise _failed(UpdateFailed, exception) from exception
        except MideaDishwasherApiClientError as exception:
            async_forget_refused_handshakes(self.hass, self.config_entry.entry_id)
            if isinstance(exception, MideaDishwasherApiClientCommunicationError):
                self._register_unreachable_poll()
                raise _failed(UpdateFailedUnreachable, exception) from exception
            raise _failed(UpdateFailed, exception) from exception
        self._unreachable_polls = 0
        async_delete_unreachable_device_issue(self.hass, self.config_entry)
        async_forget_refused_handshakes(self.hass, self.config_entry.entry_id)
        self._withdraw_reauth()
        return status

    def _register_refused_handshake(self) -> None:
        """
        Count a refused handshake, asking for credentials once there are several.

        A wrong token looks like a dishwasher that is busy or starting. So the
        failure is never ``ConfigEntryAuthFailed``, which would stop the polling
        and the retries of the setup, and an entry with good credentials recovers
        on its own. Home Assistant opens no second form for the same entry.
        """
        count = async_count_refused_handshake(self.hass, self.config_entry.entry_id)
        if count >= REFUSED_HANDSHAKES_BEFORE_REAUTH:
            self.config_entry.async_start_reauth(self.hass)

    def _withdraw_reauth(self) -> None:
        """Close the request for credentials, since the current ones work."""
        flows = self.config_entry.async_get_active_flows(self.hass, {SOURCE_REAUTH})
        for flow in list(flows):
            self.hass.config_entries.flow.async_abort(flow["flow_id"])

    def _register_unreachable_poll(self) -> None:
        """
        Count a poll nobody answered, creating the issue once there are several.

        A poll that ends while the entry unloads would leave the issue behind.
        """
        self._unreachable_polls += 1
        if (
            self._unreachable_polls >= UNREACHABLE_POLLS_BEFORE_ISSUE
            and self.config_entry.state is ConfigEntryState.LOADED
        ):
            async_create_unreachable_device_issue(self.hass, self.config_entry)


def _failed[Failure: UpdateFailed](
    failure: type[Failure], exception: MideaDishwasherApiClientError
) -> Failure:
    """Return the failure of a poll with its reason, translated."""
    return failure(
        translation_domain=DOMAIN,
        translation_key="update_failed",
        translation_placeholders={"error": str(exception)},
    )
