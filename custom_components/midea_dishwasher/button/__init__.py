"""Button platform for midea_dishwasher."""

from typing import TYPE_CHECKING

from .cancel_button import MideaDishwasherCancelButton
from .start_eco_button import MideaDishwasherStartEcoButton
from .start_intensive_button import MideaDishwasherStartIntensiveButton

if TYPE_CHECKING:
    from homeassistant.core import HomeAssistant
    from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

    from ..models import MideaDishwasherConfigEntry

PARALLEL_UPDATES = 1


async def async_setup_entry(
    hass: HomeAssistant,  # noqa: ARG001 -- part of the signature Home Assistant calls
    entry: MideaDishwasherConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up the buttons of an entry."""
    coordinator = entry.runtime_data.coordinator
    async_add_entities(
        [
            MideaDishwasherCancelButton(coordinator),
            MideaDishwasherStartEcoButton(coordinator),
            MideaDishwasherStartIntensiveButton(coordinator),
        ]
    )
