"""Integration-level actions for midea_dishwasher."""

from typing import TYPE_CHECKING

from ..const import DOMAIN
from .start_cycle import (
    SERVICE_START_CYCLE,
    START_CYCLE_SCHEMA,
    MideaDishwasherStartCycleService,
)

if TYPE_CHECKING:
    from homeassistant.core import HomeAssistant


def async_register_services(hass: HomeAssistant) -> None:
    """Register the integration-level actions."""
    hass.services.async_register(
        DOMAIN,
        SERVICE_START_CYCLE,
        MideaDishwasherStartCycleService(hass).async_handle,
        schema=START_CYCLE_SCHEMA,
    )
