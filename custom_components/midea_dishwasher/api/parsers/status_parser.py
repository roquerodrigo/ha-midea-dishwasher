"""Parser of the status of the dishwasher."""

from typing import TYPE_CHECKING

from midea_dishwasher_api import Mode

from ...models import MideaDishwasherStatus
from ..labels import error_code_label, wash_stage_label

if TYPE_CHECKING:
    from midea_dishwasher_api import DishwasherStatus


def parse_status(status: DishwasherStatus) -> MideaDishwasherStatus:
    """Return the status with the labels Home Assistant shows."""
    mode = status.mode
    bright = status.bright
    return MideaDishwasherStatus(
        machine_state=status.machine_state and status.machine_state.value,
        cycle_state=status.cycle_state and status.cycle_state.value,
        mode=mode.value if isinstance(mode, Mode) else None,
        extra_drying=status.extra_drying,
        wash_stage=wash_stage_label(status.wash_stage),
        error_code=error_code_label(status.error_code),
        left_time=status.left_time,
        door_closed=status.door_closed,
        bright_lack=status.bright_lack,
        bright=None if bright is None else int(bright),
        softwater_lack=status.softwater_lack,
        temperature=status.temperature,
    )
