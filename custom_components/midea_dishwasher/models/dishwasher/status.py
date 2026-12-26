"""Status the dishwasher reported."""

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class MideaDishwasherStatus:
    """Status the dishwasher reported, where None is what it did not say."""

    machine_state: str | None
    cycle_state: str | None
    mode: str | None
    extra_drying: bool | None
    wash_stage: str | None
    error_code: str | None
    left_time: int | None
    door_closed: bool | None
    bright_lack: bool | None
    bright: int | None
    softwater_lack: bool | None
    temperature: int | None
