"""
Contract with the installations that already exist.

Nothing here can change without a migration: these are identifiers stored in the
registries, data stored in the entry, and states, attributes and actions used by
automations.
"""

import pytest
from homeassistant.config_entries import ConfigEntryState
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.service import async_get_all_descriptions
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.midea_dishwasher.const import DOMAIN

from .dishwasher import DEVICE_ID, HOST, KEY, PORT, TOKEN, FakeDishwasher

ENTRY_ID = "01JMIDEADISHWASHER00000001"
ENTRY_DATA = {
    "host": HOST,
    "port": PORT,
    "device_id": DEVICE_ID,
    "token": TOKEN,
    "key": KEY,
}
# The number selector of the options form used to store a float.
ENTRY_OPTIONS = {"scan_interval": 60.0}
ATTRIBUTION = "Data provided by the local Midea LAN V3 protocol"

UNIQUE_IDS = {
    "binary_sensor.dishwasher_door": "door",
    "binary_sensor.dishwasher_extra_drying": "extra_drying",
    "binary_sensor.dishwasher_rinse_aid": "rinse_aid",
    "binary_sensor.dishwasher_salt": "salt",
    "button.dishwasher_cancel_cycle": "cancel",
    "button.dishwasher_start_eco_cycle": "start_eco",
    "button.dishwasher_start_intensive_cycle": "start_intensive",
    "number.dishwasher_rinse_aid_level": "bright",
    "sensor.dishwasher_cycle_progress": "cycle_progress",
    "sensor.dishwasher_error_code": "error",
    "sensor.dishwasher_program": "mode",
    "sensor.dishwasher_progress": "progress",
    "sensor.dishwasher_status": "status",
    "sensor.dishwasher_temperature": "temperature",
    "sensor.dishwasher_time_remaining": "time_remaining",
    "switch.dishwasher_power": "power",
}

MODES = [
    "auto",
    "intensive",
    "normal",
    "eco",
    "glass",
    "90min",
    "1hour",
    "rapid",
    "soak",
    "3in1",
    "hygiene",
    "quiet",
    "party",
    "fruit",
]

STATES = {
    "binary_sensor.dishwasher_door": (
        "off",
        {
            "device_class": "door",
            "friendly_name": "Dishwasher Door",
            "icon": "mdi:door",
        },
    ),
    "binary_sensor.dishwasher_extra_drying": (
        "on",
        {"friendly_name": "Dishwasher Extra drying", "icon": "mdi:weather-sunny"},
    ),
    "binary_sensor.dishwasher_rinse_aid": (
        "off",
        {
            "device_class": "problem",
            "friendly_name": "Dishwasher Rinse aid",
            "icon": "mdi:bottle-tonic-outline",
        },
    ),
    "binary_sensor.dishwasher_salt": (
        "off",
        {
            "device_class": "problem",
            "friendly_name": "Dishwasher Salt",
            "icon": "mdi:shaker-outline",
        },
    ),
    "button.dishwasher_cancel_cycle": (
        "unknown",
        {
            "friendly_name": "Dishwasher Cancel cycle",
            "icon": "mdi:stop-circle-outline",
        },
    ),
    "button.dishwasher_start_eco_cycle": (
        "unknown",
        {"friendly_name": "Dishwasher Start ECO cycle", "icon": "mdi:leaf"},
    ),
    "button.dishwasher_start_intensive_cycle": (
        "unknown",
        {
            "friendly_name": "Dishwasher Start intensive cycle",
            "icon": "mdi:lightning-bolt",
        },
    ),
    "number.dishwasher_rinse_aid_level": (
        "3",
        {
            "min": 1,
            "max": 5,
            "step": 1,
            "mode": "slider",
            "friendly_name": "Dishwasher Rinse-aid level",
            "icon": "mdi:bottle-tonic-plus",
        },
    ),
    "sensor.dishwasher_cycle_progress": (
        "0",
        {
            "cycle_total_minutes": 42,
            "state_class": "measurement",
            "unit_of_measurement": "%",
            "friendly_name": "Dishwasher Cycle progress",
            "icon": "mdi:percent",
        },
    ),
    "sensor.dishwasher_error_code": (
        "none",
        {
            "device_class": "enum",
            "options": ["none", "water_supply", "heating", "overflow", "water_valve"],
            "friendly_name": "Dishwasher Error code",
            "icon": "mdi:alert-circle-outline",
        },
    ),
    "sensor.dishwasher_program": (
        "eco",
        {
            "device_class": "enum",
            "options": MODES,
            "friendly_name": "Dishwasher Program",
            "icon": "mdi:auto-mode",
        },
    ),
    "sensor.dishwasher_progress": (
        "main_wash",
        {
            "device_class": "enum",
            "options": ["idle", "pre_wash", "main_wash", "rinse", "dry", "finish"],
            "friendly_name": "Dishwasher Progress",
            "icon": "mdi:progress-clock",
        },
    ),
    "sensor.dishwasher_status": (
        "work",
        {
            "device_class": "enum",
            "options": ["power_off", "idle", "order", "work", "error", "soft_gear"],
            "friendly_name": "Dishwasher Status",
            "icon": "mdi:dishwasher",
        },
    ),
    "sensor.dishwasher_temperature": (
        "21",
        {
            "device_class": "temperature",
            "state_class": "measurement",
            "unit_of_measurement": "°C",
            "friendly_name": "Dishwasher Temperature",
        },
    ),
    "sensor.dishwasher_time_remaining": (
        "0.7",
        {
            "device_class": "duration",
            "unit_of_measurement": "h",
            "friendly_name": "Dishwasher Time remaining",
            "icon": "mdi:timer-sand",
        },
    ),
    "switch.dishwasher_power": (
        "on",
        {
            "device_class": "switch",
            "friendly_name": "Dishwasher Power",
            "icon": "mdi:power",
        },
    ),
}

DIAGNOSTIC_ENTITIES = {
    "binary_sensor.dishwasher_rinse_aid",
    "binary_sensor.dishwasher_salt",
    "sensor.dishwasher_error_code",
}

COMMANDS = [
    (("button.press", "button.dishwasher_cancel_cycle", {}), "080100"),
    (("button.press", "button.dishwasher_start_eco_cycle", {}), "080304"),
    (("button.press", "button.dishwasher_start_intensive_cycle", {}), "08030201"),
    (
        ("number.set_value", "number.dishwasher_rinse_aid_level", {"value": 5}),
        "8405",
    ),
    (("switch.turn_on", "switch.dishwasher_power", {}), "0801"),
    (("switch.turn_off", "switch.dishwasher_power", {}), "0800"),
]


@pytest.fixture
def device():
    with FakeDishwasher().on_the_network() as dishwasher:
        yield dishwasher


@pytest.fixture
async def entry(hass, enable_custom_integrations, device):
    entry = MockConfigEntry(
        domain=DOMAIN,
        entry_id=ENTRY_ID,
        version=1,
        title=f"Midea Dishwasher ({HOST})",
        unique_id=str(DEVICE_ID),
        data=ENTRY_DATA,
        options=ENTRY_OPTIONS,
    )
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    return entry


async def test_the_entry_loads_with_what_it_stored(hass, entry):
    assert entry.state is ConfigEntryState.LOADED
    assert (entry.version, entry.unique_id) == (1, str(DEVICE_ID))
    assert dict(entry.data) == ENTRY_DATA
    assert dict(entry.options) == ENTRY_OPTIONS
    assert entry.runtime_data.coordinator.update_interval.total_seconds() == 60
    assert not hass.config_entries.flow.async_progress()


async def test_the_registries_keep_their_ids(hass, entry):
    entities = er.async_entries_for_config_entry(er.async_get(hass), entry.entry_id)
    assert {entity.entity_id: entity.unique_id for entity in entities} == {
        entity_id: f"{ENTRY_ID}_{key}" for entity_id, key in UNIQUE_IDS.items()
    }
    assert {
        entity.entity_id for entity in entities if entity.entity_category
    } == DIAGNOSTIC_ENTITIES
    [device] = dr.async_entries_for_config_entry(dr.async_get(hass), entry.entry_id)
    assert device.identifiers == {("midea_dishwasher", ENTRY_ID)}
    assert (device.name, device.manufacturer) == ("Dishwasher", "Midea")


@pytest.mark.parametrize("entity_id", STATES)
async def test_states_and_attributes(hass, entry, entity_id):
    value, attributes = STATES[entity_id]
    state = hass.states.get(entity_id)
    assert state.state == value
    assert dict(state.attributes).items() >= attributes.items()
    assert state.attributes["attribution"] == ATTRIBUTION


@pytest.mark.parametrize(("call", "command"), COMMANDS)
async def test_what_each_entity_sends(hass, entry, device, call, command):
    action, entity_id, data = call
    await hass.services.async_call(
        *action.split("."), {"entity_id": entity_id, **data}, blocking=True
    )
    assert device.commands == [bytes.fromhex(command).ljust(38, b"\x00")]


async def test_the_action_and_its_fields(hass, entry, device):
    descriptions = await async_get_all_descriptions(hass)
    [(name, description)] = descriptions["midea_dishwasher"].items()
    assert name == "start_cycle"
    assert {
        field: details.get("required", False)
        for field, details in description["fields"].items()
    } == {"config_entry_id": True, "mode": True, "extra_drying": False}
    options = description["fields"]["mode"]["selector"]["select"]["options"]
    assert options == MODES

    await hass.services.async_call(
        "midea_dishwasher",
        "start_cycle",
        {"config_entry_id": ENTRY_ID, "mode": "rapid", "extra_drying": True},
        blocking=True,
    )
    assert device.commands == [bytes.fromhex("08030701").ljust(38, b"\x00")]
