import asyncio
from unittest.mock import patch

import pytest
from homeassistant.helpers import issue_registry as ir
from pytest_homeassistant.common import MockConfigEntry

from custom_components.midea_dishwasher.const import (
    DOMAIN,
    UNREACHABLE_POLLS_BEFORE_ISSUE,
)

from ..conftest import USER_INPUT
from ..dishwasher import NOT_A_FRAME

UNREACHABLE = OSError(113, "No route to host")


@pytest.fixture
def issues(hass):
    def _issues() -> list[ir.IssueEntry]:
        return [
            issue
            for (domain, _), issue in ir.async_get(hass).issues.items()
            if domain == DOMAIN and issue.active
        ]

    return _issues


@pytest.fixture
def lose(poll, dishwasher):
    async def _lose(polls: int = UNREACHABLE_POLLS_BEFORE_ISSUE) -> None:
        dishwasher.unreachable = UNREACHABLE
        for _ in range(polls):
            await poll()

    return _lose


def test_how_many_polls_create_the_issue():
    assert UNREACHABLE_POLLS_BEFORE_ISSUE == 3


async def test_the_issue_names_the_entry_and_offers_no_fix(lose, issues, loaded_entry):
    await lose()
    [issue] = issues()
    assert issue.issue_id == f"unreachable_device_{loaded_entry.entry_id}"
    assert issue.translation_key == "unreachable_device"
    assert issue.translation_placeholders == {"name": loaded_entry.title}
    assert issue.severity is ir.IssueSeverity.WARNING
    assert issue.is_fixable is False


async def test_the_issue_goes_away_when_the_dishwasher_answers(
    lose, poll, dishwasher, issues
):
    await lose()
    dishwasher.unreachable = None
    await poll()
    assert not issues()
    await lose(UNREACHABLE_POLLS_BEFORE_ISSUE - 1)
    assert not issues()


async def test_a_dishwasher_that_answers_nonsense_is_not_unreachable(
    poll, dishwasher, issues
):
    dishwasher.packet = NOT_A_FRAME
    for _ in range(UNREACHABLE_POLLS_BEFORE_ISSUE):
        await poll()
    assert not issues()


async def test_another_dishwasher_does_not_clear_the_issue(
    hass, lose, dishwasher, issues
):
    other = MockConfigEntry(
        domain=DOMAIN, data=USER_INPUT | {"device_id": 2}, unique_id="2"
    )
    other.add_to_hass(hass)
    assert await hass.config_entries.async_setup(other.entry_id)
    await lose()
    dishwasher.unreachable = None
    await other.runtime_data.coordinator.async_refresh()
    assert len(issues()) == 1


@pytest.mark.parametrize("action", ["async_unload", "async_remove"])
async def test_the_issue_goes_away_with_the_entry(
    hass, lose, issues, loaded_entry, action
):
    await lose()
    assert issues()
    await getattr(hass.config_entries, action)(loaded_entry.entry_id)
    assert not issues()


async def test_the_issue_goes_away_with_an_entry_that_cannot_unload(
    hass, lose, issues, loaded_entry
):
    await lose()
    with patch.object(
        hass.config_entries, "async_unload_platforms", return_value=False
    ):
        await hass.config_entries.async_remove(loaded_entry.entry_id)
    assert not issues()


async def test_a_poll_that_ends_during_the_unload_creates_no_issue(
    hass, lose, dishwasher, issues, loaded_entry
):
    await lose(UNREACHABLE_POLLS_BEFORE_ISSUE - 1)
    dishwasher.unreachable = None
    dishwasher.answers = [b""]
    dishwasher.was_asked.clear()
    dishwasher.may_answer.clear()
    refresh = asyncio.create_task(loaded_entry.runtime_data.coordinator.async_refresh())
    assert await hass.async_add_executor_job(dishwasher.was_asked.wait, 5)
    unload = asyncio.create_task(
        hass.config_entries.async_unload(loaded_entry.entry_id)
    )
    await asyncio.wait({unload}, timeout=0.1)
    dishwasher.may_answer.set()
    await asyncio.gather(refresh, unload)
    assert not issues()
