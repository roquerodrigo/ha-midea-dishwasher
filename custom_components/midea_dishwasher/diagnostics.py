"""Diagnostics support for midea_dishwasher."""

from dataclasses import asdict
from typing import TYPE_CHECKING

from homeassistant.components.diagnostics import async_redact_data
from homeassistant.const import CONF_DEVICE_ID, CONF_TOKEN

from .const import CONF_KEY

if TYPE_CHECKING:
    from homeassistant.core import HomeAssistant

    from .models import MideaDishwasherConfigEntry, MideaDishwasherDiagnosticsPayload

TO_REDACT: frozenset[str] = frozenset({CONF_DEVICE_ID, CONF_KEY, CONF_TOKEN})


async def async_get_config_entry_diagnostics(
    hass: HomeAssistant,  # noqa: ARG001 -- part of the signature Home Assistant calls
    entry: MideaDishwasherConfigEntry,
) -> MideaDishwasherDiagnosticsPayload:
    """Return diagnostics for a config entry."""
    return {
        "entry": {
            "title": entry.title,
            "version": entry.version,
            "domain": entry.domain,
            "data": async_redact_data(entry.data, TO_REDACT),
            "options": async_redact_data(entry.options, TO_REDACT),
        },
        "coordinator_data": asdict(entry.runtime_data.coordinator.data),
    }
