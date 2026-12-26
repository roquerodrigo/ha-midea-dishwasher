"""Handler for the ``midea_dishwasher.start_cycle`` action."""

from typing import TYPE_CHECKING, cast

import probatio
from homeassistant.config_entries import ConfigEntryState
from homeassistant.exceptions import ServiceValidationError
from homeassistant.helpers import config_validation as cv

from ..api import MODE_LABELS
from ..const import DOMAIN
from ..coordinators import async_run_command

if TYPE_CHECKING:
    from homeassistant.core import HomeAssistant, ServiceCall

    from ..models import MideaDishwasherData

SERVICE_START_CYCLE = "start_cycle"

ATTR_CONFIG_ENTRY_ID = "config_entry_id"
ATTR_MODE = "mode"
ATTR_EXTRA_DRYING = "extra_drying"

START_CYCLE_SCHEMA: probatio.Schema = probatio.Schema(
    {
        probatio.Required(ATTR_CONFIG_ENTRY_ID): cv.string,
        probatio.Required(ATTR_MODE): probatio.In(MODE_LABELS),
        probatio.Optional(ATTR_EXTRA_DRYING, default=False): cv.boolean,
    },
)


class MideaDishwasherStartCycleService:
    """Start a program on the dishwasher of an entry."""

    def __init__(self, hass: HomeAssistant) -> None:
        """Store the hass instance used to resolve the targeted config entry."""
        self._hass = hass

    async def async_handle(self, call: ServiceCall) -> None:
        """Start the requested cycle on the targeted dishwasher."""
        data = self._loaded_entry_data(call.data[ATTR_CONFIG_ENTRY_ID])
        await async_run_command(
            data.coordinator,
            data.client.async_start_cycle(
                mode=call.data[ATTR_MODE],
                extra_drying=call.data[ATTR_EXTRA_DRYING],
            ),
        )

    def _loaded_entry_data(self, entry_id: str) -> MideaDishwasherData:
        """Return the runtime data of a loaded entry, or raise for the user."""
        entry = self._hass.config_entries.async_get_entry(entry_id)
        if entry is None or entry.domain != DOMAIN:
            raise ServiceValidationError(
                translation_domain=DOMAIN,
                translation_key="entry_not_found",
                translation_placeholders={"entry_id": entry_id},
            )
        if entry.state is not ConfigEntryState.LOADED:
            raise ServiceValidationError(
                translation_domain=DOMAIN,
                translation_key="entry_not_loaded",
                translation_placeholders={"entry_id": entry_id},
            )
        return cast("MideaDishwasherData", entry.runtime_data)
