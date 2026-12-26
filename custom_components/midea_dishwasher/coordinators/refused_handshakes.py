"""Count of the handshakes a dishwasher refused in a row."""

from typing import TYPE_CHECKING

from homeassistant.core import callback
from homeassistant.util.hass_dict import HassKey

from ..const import DOMAIN

if TYPE_CHECKING:
    from homeassistant.core import HomeAssistant

# By entry id. It cannot live in the coordinator nor in the runtime data: each retry
# of a setup that failed builds new ones, and the count would never get past one.
REFUSED_HANDSHAKES: HassKey[dict[str, int]] = HassKey(f"{DOMAIN}_refused_handshakes")


@callback
def async_count_refused_handshake(hass: HomeAssistant, entry_id: str) -> int:
    """Add a refused handshake and return how many there were in a row."""
    counts = hass.data.setdefault(REFUSED_HANDSHAKES, {})
    counts[entry_id] = counts.get(entry_id, 0) + 1
    return counts[entry_id]


@callback
def async_forget_refused_handshakes(hass: HomeAssistant, entry_id: str) -> None:
    """Start the count of an entry again."""
    hass.data.get(REFUSED_HANDSHAKES, {}).pop(entry_id, None)
