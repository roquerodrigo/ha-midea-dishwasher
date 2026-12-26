"""Issue of a dishwasher that stopped answering."""

from typing import TYPE_CHECKING

from homeassistant.core import callback
from homeassistant.helpers import issue_registry as ir

from ..const import DOMAIN

if TYPE_CHECKING:
    from homeassistant.core import HomeAssistant

    from ..models import MideaDishwasherConfigEntry


@callback
def async_create_unreachable_device_issue(
    hass: HomeAssistant, entry: MideaDishwasherConfigEntry
) -> None:
    """Tell the user that the dishwasher of an entry does not answer."""
    ir.async_create_issue(
        hass,
        DOMAIN,
        _issue_id(entry),
        is_fixable=False,
        severity=ir.IssueSeverity.WARNING,
        translation_key="unreachable_device",
        translation_placeholders={"name": entry.title},
    )


@callback
def async_delete_unreachable_device_issue(
    hass: HomeAssistant, entry: MideaDishwasherConfigEntry
) -> None:
    """Withdraw the issue of an entry, if there is one."""
    ir.async_delete_issue(hass, DOMAIN, _issue_id(entry))


def _issue_id(entry: MideaDishwasherConfigEntry) -> str:
    return f"unreachable_device_{entry.entry_id}"
