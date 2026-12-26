"""
Labels projecting the library enums onto Home Assistant strings.

Every enum option the integration exposes (the options of the sensors, the
programs of the action and the values in the status) is derived here, so the
translation files are the only other place where these strings are spelled out.
"""

from midea_dishwasher_api import CycleState, ErrorCode, Mode, WashStage

CYCLE_STATE_LABELS: list[str] = [state.value for state in CycleState]
MODE_LABELS: list[str] = [mode.value for mode in Mode]
WASH_STAGE_LABELS: list[str] = [stage.name.lower() for stage in WashStage]
ERROR_CODE_LABELS: list[str] = [code.name.lower() for code in ErrorCode]


def wash_stage_label(stage: WashStage | int | None) -> str | None:
    """Return the label of a wash stage, or None for a stage we don't know."""
    return stage.name.lower() if isinstance(stage, WashStage) else None


def error_code_label(code: ErrorCode | int) -> str | None:
    """Return the label of an error code, or None for a code we don't know."""
    return code.name.lower() if isinstance(code, ErrorCode) else None
