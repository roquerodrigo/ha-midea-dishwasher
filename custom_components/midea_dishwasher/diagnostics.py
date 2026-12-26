"""Diagnostics support for midea_dishwasher."""

from dataclasses import asdict
from typing import TYPE_CHECKING

from homeassistant.components.diagnostics import async_redact_data
from homeassistant.config_entries import ConfigEntryState
from homeassistant.const import CONF_DEVICE_ID, CONF_HOST, CONF_TOKEN

from .const import CONF_KEY

if TYPE_CHECKING:
    from homeassistant.core import HomeAssistant

    from .models import MideaDishwasherConfigEntry, MideaDishwasherDiagnosticsPayload

TO_REDACT: frozenset[str] = frozenset({CONF_DEVICE_ID, CONF_HOST, CONF_KEY, CONF_TOKEN})


async def async_get_config_entry_diagnostics(
    hass: HomeAssistant,  # noqa: ARG001 -- part of the signature Home Assistant calls
    entry: MideaDishwasherConfigEntry,
) -> MideaDishwasherDiagnosticsPayload:
    """
    Return diagnostics without the entry title, which holds the address.

    They are also asked for when the setup failed, and the runtime data only
    exists on a loaded entry.
    """
    status = None
    if entry.state is ConfigEntryState.LOADED:
        status = asdict(entry.runtime_data.coordinator.data)
    return {
        "entry": {
            "version": entry.version,
            "domain": entry.domain,
            "data": async_redact_data(entry.data, TO_REDACT),
            "options": async_redact_data(entry.options, TO_REDACT),
        },
        "coordinator_data": status,
    }
