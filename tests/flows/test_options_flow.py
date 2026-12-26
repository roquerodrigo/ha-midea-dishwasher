from datetime import timedelta

import pytest
from homeassistant.data_entry_flow import FlowResultType, InvalidData


async def _start(hass, entry):
    return await hass.config_entries.options.async_init(entry.entry_id)


async def _submit(hass, flow, seconds):
    result = await hass.config_entries.options.async_configure(
        flow["flow_id"], {"scan_interval": seconds}
    )
    await hass.async_block_till_done()
    return result


@pytest.mark.parametrize(("stored", "shown"), [({}, 30), ({"scan_interval": 120}, 120)])
async def test_the_form_shows_the_current_interval(hass, loaded_entry, stored, shown):
    hass.config_entries.async_update_entry(loaded_entry, options=stored)
    await hass.async_block_till_done()
    flow = await _start(hass, loaded_entry)
    assert flow["type"] is FlowResultType.FORM
    [field] = flow["data_schema"].schema
    assert field.default() == shown


async def test_the_interval_is_stored_as_an_integer_and_used(hass, loaded_entry):
    result = await _submit(hass, await _start(hass, loaded_entry), 60.0)
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert loaded_entry.options == {"scan_interval": 60}
    assert isinstance(loaded_entry.options["scan_interval"], int)
    coordinator = loaded_entry.runtime_data.coordinator
    assert coordinator.update_interval == timedelta(seconds=60)


async def test_the_shortest_interval(hass, loaded_entry):
    flow = await _start(hass, loaded_entry)
    with pytest.raises(InvalidData):
        await _submit(hass, flow, 9)
    result = await _submit(hass, flow, 10)
    assert result["type"] is FlowResultType.CREATE_ENTRY
