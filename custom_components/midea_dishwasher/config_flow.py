"""Config flow for midea_dishwasher."""

from contextlib import nullcontext
from typing import TYPE_CHECKING, cast

from homeassistant.config_entries import ConfigEntryState, ConfigFlow, ConfigFlowResult
from homeassistant.core import callback

from .api import (
    MideaDishwasherApiClient,
    MideaDishwasherApiClientAuthenticationError,
    MideaDishwasherApiClientCommunicationError,
    MideaDishwasherApiClientError,
)
from .const import DOMAIN, KEY_HEX_LENGTH, LOGGER, TOKEN_HEX_LENGTH
from .flows import MideaDishwasherOptionsFlow, build_credentials_schema

if TYPE_CHECKING:
    from collections.abc import Mapping

    from .models import MideaDishwasherConfigData, MideaDishwasherConfigEntry


class MideaDishwasherFlowHandler(ConfigFlow, domain=DOMAIN):
    """Config flow for Midea Dishwasher."""

    VERSION = 1

    @staticmethod
    @callback
    def async_get_options_flow(
        config_entry: MideaDishwasherConfigEntry,  # noqa: ARG004 -- part of the signature Home Assistant calls
    ) -> MideaDishwasherOptionsFlow:
        """Return the options flow handler."""
        return MideaDishwasherOptionsFlow()

    # Home Assistant declares ``dict[str, Any] | None`` for the input of the
    # steps; the narrower type is what the form schema guarantees.
    async def async_step_user(  # type: ignore[override]
        self,
        user_input: MideaDishwasherConfigData | None = None,
    ) -> ConfigFlowResult:
        """Handle the initial step."""
        errors: dict[str, str] = {}
        config: MideaDishwasherConfigData | None = None
        if user_input is not None:
            config = _normalize(user_input)
            errors = await self._async_validate(config)
            if not errors:
                await self.async_set_unique_id(str(config["device_id"]))
                self._abort_if_unique_id_configured()
                return self.async_create_entry(
                    title=f"Midea Dishwasher ({config['host']})",
                    data=config,
                )
        return self.async_show_form(
            step_id="user",
            data_schema=build_credentials_schema(config),
            errors=errors,
        )

    async def async_step_reauth(
        self,
        entry_data: Mapping[str, str],  # noqa: ARG002 -- part of the signature Home Assistant calls
    ) -> ConfigFlowResult:
        """Start reauthentication after the dishwasher rejected the credentials."""
        return await self.async_step_reauth_confirm()

    async def async_step_reauth_confirm(
        self,
        user_input: MideaDishwasherConfigData | None = None,
    ) -> ConfigFlowResult:
        """Ask for new credentials of the same dishwasher."""
        return await self._async_update_credentials(
            "reauth_confirm", self._get_reauth_entry(), user_input
        )

    async def async_step_reconfigure(
        self,
        user_input: MideaDishwasherConfigData | None = None,
    ) -> ConfigFlowResult:
        """Edit the address and the credentials of an existing entry."""
        return await self._async_update_credentials(
            "reconfigure", self._get_reconfigure_entry(), user_input
        )

    async def _async_update_credentials(
        self,
        step_id: str,
        entry: MideaDishwasherConfigEntry,
        user_input: MideaDishwasherConfigData | None,
    ) -> ConfigFlowResult:
        """Show the form filled in and update the entry once the input works."""
        errors: dict[str, str] = {}
        config = cast("MideaDishwasherConfigData", entry.data)
        if user_input is not None:
            config = _normalize(user_input)
            is_loaded = entry.state is ConfigEntryState.LOADED
            async with (
                entry.runtime_data.client.async_paused() if is_loaded else nullcontext()
            ):
                errors = await self._async_validate(config)
            if not errors:
                await self.async_set_unique_id(str(config["device_id"]))
                self._abort_if_unique_id_mismatch(reason="wrong_device")
                return self.async_update_reload_and_abort(entry, data_updates=config)
        return self.async_show_form(
            step_id=step_id,
            data_schema=build_credentials_schema(config),
            errors=errors,
        )

    async def _async_validate(
        self,
        config: MideaDishwasherConfigData,
    ) -> dict[str, str]:
        """Read the status and return the form errors, empty on success."""
        try:
            token = bytes.fromhex(config["token"])
            key = bytes.fromhex(config["key"])
        except ValueError:
            return {"base": "invalid_credentials"}
        if len(token) * 2 != TOKEN_HEX_LENGTH or len(key) * 2 != KEY_HEX_LENGTH:
            return {"base": "invalid_credentials"}
        try:
            await MideaDishwasherApiClient(
                hass=self.hass,
                host=config["host"],
                port=config["port"],
                device_id=config["device_id"],
                token=token,
                key=key,
            ).async_get_status()
        except MideaDishwasherApiClientAuthenticationError as exception:
            LOGGER.debug("Credentials rejected: %s", exception)
            return {"base": "auth"}
        except MideaDishwasherApiClientCommunicationError as exception:
            LOGGER.debug("Dishwasher unreachable: %s", exception)
            return {"base": "connection"}
        except MideaDishwasherApiClientError:
            LOGGER.exception("Failed to validate the credentials")
            return {"base": "unknown"}
        return {}


def _normalize(user_input: MideaDishwasherConfigData) -> MideaDishwasherConfigData:
    """Return the input as it is stored; the number selectors return floats."""
    return {
        "host": user_input["host"].strip(),
        "port": int(user_input["port"]),
        "device_id": int(user_input["device_id"]),
        "token": user_input["token"].strip().lower(),
        "key": user_input["key"].strip().lower(),
    }
