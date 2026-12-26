"""Midea Dishwasher integration for Home Assistant."""

from datetime import timedelta
from typing import TYPE_CHECKING, cast

from homeassistant.const import CONF_SCAN_INTERVAL, Platform
from homeassistant.helpers import config_validation as cv

from .api import MideaDishwasherApiClient
from .const import DEFAULT_SCAN_INTERVAL_SECONDS, DOMAIN
from .coordinators import (
    MideaDishwasherStatusCoordinator,
    async_forget_refused_handshakes,
)
from .models import MideaDishwasherData
from .services import async_register_services

if TYPE_CHECKING:
    from homeassistant.core import HomeAssistant
    from homeassistant.helpers.typing import ConfigType

    from .models import (
        MideaDishwasherConfigData,
        MideaDishwasherConfigEntry,
        MideaDishwasherOptionsData,
    )

PLATFORMS: tuple[Platform, ...] = (
    Platform.BINARY_SENSOR,
    Platform.BUTTON,
    Platform.NUMBER,
    Platform.SENSOR,
    Platform.SWITCH,
)

CONFIG_SCHEMA = cv.config_entry_only_config_schema(DOMAIN)


async def async_setup(
    hass: HomeAssistant,
    config: ConfigType,  # noqa: ARG001 -- part of the signature Home Assistant calls
) -> bool:
    """Register the integration-level actions."""
    async_register_services(hass)
    return True


async def async_setup_entry(
    hass: HomeAssistant,
    entry: MideaDishwasherConfigEntry,
) -> bool:
    """Set up a dishwasher from a config entry."""
    config = cast("MideaDishwasherConfigData", entry.data)
    options = cast("MideaDishwasherOptionsData", entry.options)
    client = MideaDishwasherApiClient(
        hass=hass,
        host=config["host"],
        port=config["port"],
        device_id=config["device_id"],
        token=bytes.fromhex(config["token"]),
        key=bytes.fromhex(config["key"]),
    )
    coordinator = MideaDishwasherStatusCoordinator(
        hass=hass,
        config_entry=entry,
        client=client,
        scan_interval=timedelta(
            seconds=options.get(CONF_SCAN_INTERVAL, DEFAULT_SCAN_INTERVAL_SECONDS),
        ),
    )
    await coordinator.async_config_entry_first_refresh()
    entry.runtime_data = MideaDishwasherData(client=client, coordinator=coordinator)

    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


async def async_unload_entry(
    hass: HomeAssistant,
    entry: MideaDishwasherConfigEntry,
) -> bool:
    """Unload a config entry."""
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)


async def async_remove_entry(
    hass: HomeAssistant,
    entry: MideaDishwasherConfigEntry,
) -> None:
    """Forget what outlives an entry that was never loaded or failed to unload."""
    async_forget_refused_handshakes(hass, entry.entry_id)
