"""Parser of the status of the dishwasher."""

from typing import TYPE_CHECKING

from midea_dishwasher_api import Mode

from ...models import MideaDishwasherStatus
from ..exceptions import MideaDishwasherApiClientError
from ..labels import error_code_label, wash_stage_label

if TYPE_CHECKING:
    from midea_dishwasher_api import DishwasherStatus


def parse_status(status: DishwasherStatus) -> MideaDishwasherStatus:
    """
    Return the status with the labels Home Assistant shows.

    The library has no value for what an answer leaves out: a bare acknowledgement
    or a short answer reads as an open door and no fault. The temperature comes
    after all the fields with such a default, so without it none is trusted.
    """
    if status.machine_state is None:
        msg = "Failed to read the status: the dishwasher answered without one"
        raise MideaDishwasherApiClientError(msg)
    is_complete = status.temperature is not None
    mode = status.mode
    bright = status.bright
    return MideaDishwasherStatus(
        machine_state=status.machine_state.value,
        cycle_state=status.cycle_state and status.cycle_state.value,
        mode=mode.value if isinstance(mode, Mode) else None,
        extra_drying=status.extra_drying if is_complete else None,
        wash_stage=wash_stage_label(status.wash_stage),
        error_code=error_code_label(status.error_code) if is_complete else None,
        left_time=status.left_time if is_complete else None,
        door_closed=status.door_closed if is_complete else None,
        bright_lack=status.bright_lack if is_complete else None,
        bright=None if bright is None else int(bright),
        softwater_lack=status.softwater_lack if is_complete else None,
        temperature=status.temperature,
    )
