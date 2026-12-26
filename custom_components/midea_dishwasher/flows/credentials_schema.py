"""Form schema of the address and the credentials."""

from typing import TYPE_CHECKING

import probatio
from homeassistant.const import CONF_DEVICE_ID, CONF_HOST, CONF_PORT, CONF_TOKEN
from homeassistant.helpers import selector

from ..const import CONF_KEY, DEFAULT_PORT

if TYPE_CHECKING:
    from ..models import MideaDishwasherConfigData


def build_credentials_schema(
    defaults: MideaDishwasherConfigData | None = None,
) -> probatio.Schema:
    """Return the form of the dishwasher, optionally filled in."""
    password = selector.TextSelector(
        selector.TextSelectorConfig(type=selector.TextSelectorType.PASSWORD),
    )
    return probatio.Schema(
        {
            probatio.Required(
                CONF_HOST,
                default=defaults["host"] if defaults else probatio.UNDEFINED,
            ): selector.TextSelector(),
            probatio.Required(
                CONF_PORT,
                default=defaults["port"] if defaults else DEFAULT_PORT,
            ): selector.NumberSelector(
                selector.NumberSelectorConfig(
                    min=1,
                    max=65535,
                    step=1,
                    mode=selector.NumberSelectorMode.BOX,
                ),
            ),
            probatio.Required(
                CONF_DEVICE_ID,
                default=defaults["device_id"] if defaults else probatio.UNDEFINED,
            ): selector.NumberSelector(
                selector.NumberSelectorConfig(
                    min=1,
                    step=1,
                    mode=selector.NumberSelectorMode.BOX,
                ),
            ),
            probatio.Required(
                CONF_TOKEN,
                default=defaults["token"] if defaults else probatio.UNDEFINED,
            ): password,
            probatio.Required(
                CONF_KEY,
                default=defaults["key"] if defaults else probatio.UNDEFINED,
            ): password,
        },
    )
