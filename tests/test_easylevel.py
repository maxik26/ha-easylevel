# Copyright 2026 maxik26, https://github.com/maxik26/ha-easylevel
# SPDX-License-Identifier: Apache-2.0

"""Tests against a simulated EasyLevel box."""

import asyncio
import json
import re
import struct
from pathlib import Path
from unittest.mock import patch

import pytest
from bleak.exc import BleakError
from homeassistant.config_entries import SOURCE_BLUETOOTH, SOURCE_USER, ConfigEntryState
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.easylevel import config_flow
from custom_components.easylevel import coordinator as co
from custom_components.easylevel import protocol as pr
from custom_components.easylevel.const import DOMAIN

ADDR = "AA:BB:CC:00:11:22"
MOVED = "AA:BB:CC:00:11:33"
NAME = "CARATIxx"
BIAS = (100, -200, 50)
FOREIGN = (7, 8, 9)
G = 16384


def status(bias=BIAS, battery=95, temperature=15.24, firmware=0x60):
    head = struct.pack("<hH", round(temperature * 100), (battery + 200) * 10 + 5)
    return head + bytes([4, 0, 1, firmware]) + struct.pack("<6h", *bias, 1, 2, 3)


def accel(x=0, y=0, z=G, bias=BIAS):
    return struct.pack("<6h", x + bias[0], y + bias[1], z + bias[2], 0, 0, 0)


class Box:
    """A simulated EasyLevel box. The address belongs to its place in `air`."""

    def __init__(self, bias=BIAS, name=NAME):
        self.name = name
        self.status = status(bias)
        self.packet = accel(y=287, bias=bias)
        self.fail_read = self.refuse = self.silent = False
        self.drop_after = None
        self.connections = []


class Info:
    def __init__(self, address, name=NAME):
        self.address = address
        self.name = name


class Client:
    def __init__(self, box):
        self.box = box
        self.disconnects = 0
        self.task = None
        box.connections.append(self)

    async def read_gatt_char(self, uuid):
        assert uuid == co.STATUS_UUID
        if self.box.fail_read:
            raise BleakError("gone")
        return bytearray(self.box.status)

    async def start_notify(self, uuid, callback):
        assert uuid == co.ACCEL_UUID

        async def run():
            sent = 0
            while not self.box.silent and self.box.drop_after != sent:
                callback(None, bytearray(self.box.packet))
                sent += 1
                await asyncio.sleep(0.005)

        self.task = asyncio.create_task(run())

    async def disconnect(self):
        self.disconnects += 1
        if self.task:
            self.task.cancel()


@pytest.fixture(autouse=True)
def air():
    """All boxes in range, by address."""
    boxes = {ADDR: Box()}

    async def establish(cls, device, name, **kwargs):
        if boxes[device.address].refuse:
            raise BleakError("refused")
        return Client(boxes[device.address])

    def infos(hass, connectable=True):
        return [Info(address, box.name) for address, box in boxes.items()]

    def device(hass, address, connectable):
        return Info(address, boxes[address].name) if address in boxes else None

    with (
        patch.object(co, "establish_connection", establish),
        patch.object(co.bluetooth, "async_ble_device_from_address", device),
        patch.object(co.bluetooth, "async_discovered_service_info", infos),
        patch.object(config_flow, "async_discovered_service_info", infos),
        patch.multiple(co, MEASURE_SECONDS=0.03, LIVE_STEP_SECONDS=0.03, RECONNECT_SECONDS=0.02),
    ):
        yield boxes


async def setup(hass, language="en", **data):
    hass.config.language = language
    entry = MockConfigEntry(
        domain=DOMAIN,
        title="EasyLevel",
        data={"address": ADDR, **data},
        unique_id=ADDR.lower(),
    )
    entry.add_to_hass(hass)
    await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    return entry


async def refresh(hass, entry):
    await entry.runtime_data.async_refresh()
    await hass.async_block_till_done()


async def live(hass, on):
    await hass.services.async_call(
        "switch",
        "turn_on" if on else "turn_off",
        {"entity_id": "switch.easylevel_live"},
        blocking=True,
    )


def v(hass, entity):
    return hass.states.get(entity).state


def all_closed(box):
    return all(client.disconnects == 1 for client in box.connections)


# --- Data format ---------------------------------------------------------------------------


def test_status():
    read = pr.parse_status(status())
    assert (read.battery, read.temperature, read.bias) == (95, 15.24, BIAS)
    assert read.fingerprint == struct.pack("<6h", *BIAS, 1, 2, 3).hex()
    assert pr.parse_status(b"123") is None
    # Old firmware: other temperature format, no calibration in the status.
    old = pr.parse_status(bytes([16, 0, *struct.pack("<H", 2500), 0, 0, 0, 16]))
    assert (old.battery, old.temperature, old.bias, old.fingerprint) == (50, 26, (0, 0, 0), None)
    assert pr.parse_status(status()[:8] + bytes(12)).fingerprint is None


def test_acceleration():
    x, y = pr.angles(pr.parse_accel(accel(y=287), BIAS))
    assert round(x, 2) == 0 and round(y, 2) == 1.0
    assert pr.parse_accel(b"1", BIAS) is None
    assert pr.parse_accel(bytes(6), (0, 0, 0)) is None
    old = struct.pack("<9h", 100, 200, 300, 0, 0, 0, 10, 20, 30)
    assert pr.parse_accel(old, (9, 9, 9)) == (90, 180, 270)


def test_mounting():
    turned = [pr.to_vehicle(1, 2, rotation) for rotation in ("0", "90", "180", "270")]
    assert turned == [(-1, 2), (-2, -1), (1, -2), (2, 1)]


@pytest.mark.parametrize(
    ("roll", "pitch", "state"),
    [
        (0.4, -0.4, "level"),
        (0, 1, "raise_rear"),
        (0, -1, "raise_front"),
        (1, 0, "raise_right"),
        (-1, 0, "raise_left"),
        (1, 1, "raise_rear_right"),
        (-1, 1, "raise_rear_left"),
        (1, -1, "raise_front_right"),
        (-1, -1, "raise_front_left"),
    ],
)
def test_leveling(roll, pitch, state):
    assert pr.leveling_state(roll, pitch, 0.5) == state and state in pr.LEVELING_STATES


# --- Values --------------------------------------------------------------------------------


async def test_values(hass, air):
    entry = await setup(hass)
    assert entry.state is ConfigEntryState.LOADED
    assert v(hass, "sensor.easylevel_roll") == "0.0"
    assert v(hass, "sensor.easylevel_pitch") == "1.0"
    assert v(hass, "sensor.easylevel_leveling") == "raise_rear"
    assert v(hass, "sensor.easylevel_battery") == "95"
    assert v(hass, "sensor.easylevel_temperature") == "15.24"
    assert v(hass, "switch.easylevel_live") == "off"
    assert len(air[ADDR].connections) == 1 and all_closed(air[ADDR])
    ids = {
        e.unique_id for e in er.async_entries_for_config_entry(er.async_get(hass), entry.entry_id)
    }
    assert len(ids) == 7 and all(i.startswith("aa:bb:cc:00:11:22_") for i in ids)


async def test_zero_point_and_mounting(hass):
    entry = await setup(hass)
    await hass.services.async_call(
        "button", "press", {"entity_id": "button.easylevel_set_level"}, blocking=True
    )
    await hass.async_block_till_done()
    assert float(v(hass, "sensor.easylevel_pitch")) == 0
    assert v(hass, "sensor.easylevel_leveling") == "level"
    hass.config_entries.async_update_entry(entry, options={})
    await hass.async_block_till_done()
    result = await hass.config_entries.options.async_init(entry.entry_id)
    assert result["step_id"] == "init"
    await hass.config_entries.options.async_configure(result["flow_id"], {"rotation": "90"})
    await hass.async_block_till_done()
    assert v(hass, "sensor.easylevel_roll") == "-1.0"
    assert v(hass, "sensor.easylevel_leveling") == "raise_left"
    assert entry.state is ConfigEntryState.LOADED


# --- Errors --------------------------------------------------------------------------------


async def test_out_of_range(hass, air):
    air.clear()
    entry = await setup(hass)
    assert entry.state is ConfigEntryState.SETUP_RETRY and "out of range" in entry.reason


@pytest.mark.parametrize("problem", ["fail_read", "silent", "refuse"])
async def test_always_disconnects(hass, air, problem):
    setattr(air[ADDR], problem, True)
    entry = await setup(hass)
    assert entry.state is ConfigEntryState.SETUP_RETRY and all_closed(air[ADDR])
    assert bool(air[ADDR].connections) == (problem != "refuse")


async def test_unknown_data(hass, air):
    air[ADDR].status = b"123"
    entry = await setup(hass)
    assert "does not know" in entry.reason and all_closed(air[ADDR])


async def test_recovers(hass, air):
    entry = await setup(hass)
    air[ADDR].fail_read = True
    await refresh(hass, entry)
    assert v(hass, "sensor.easylevel_roll") == "unavailable"
    assert v(hass, "switch.easylevel_live") == "off"
    assert entry.runtime_data.last_exception.retry_after == co.RETRY_SECONDS
    air[ADDR].fail_read = False
    await refresh(hass, entry)
    assert v(hass, "sensor.easylevel_pitch") == "1.0"


# --- Changing addresses --------------------------------------------------------------------


async def test_finds_the_box_at_a_new_address(hass, air):
    entry = await setup(hass)
    assert entry.data["name"] == NAME
    air["AA:BB:CC:00:11:44"] = neighbour = Box(FOREIGN)
    air[MOVED] = air.pop(ADDR)
    await refresh(hass, entry)
    assert entry.data["address"] == MOVED and v(hass, "sensor.easylevel_pitch") == "1.0"
    assert len(neighbour.connections) == 1 and all_closed(neighbour)
    # From now on it goes straight to the new address, and the entities stay the same.
    await refresh(hass, entry)
    assert len(neighbour.connections) == 1 and all_closed(air[MOVED])
    assert await hass.config_entries.async_reload(entry.entry_id)
    await hass.async_block_till_done()
    assert len(er.async_entries_for_config_entry(er.async_get(hass), entry.entry_id)) == 7
    assert len(dr.async_entries_for_config_entry(dr.async_get(hass), entry.entry_id)) == 1


async def test_old_address_still_listed(hass, air):
    entry = await setup(hass)
    air[MOVED] = Box()
    air[ADDR].refuse = True
    await refresh(hass, entry)
    assert entry.data["address"] == MOVED


async def test_never_uses_the_box_of_a_neighbour(hass, air):
    entry = await setup(hass)
    air.pop(ADDR)
    air[MOVED] = Box(FOREIGN)
    air["AA:BB:CC:00:11:55"] = other_name = Box(name="CARATIyy")
    await refresh(hass, entry)
    assert entry.data["address"] == ADDR and v(hass, "sensor.easylevel_pitch") == "unavailable"
    assert all_closed(air[MOVED]) and not other_name.connections


async def test_without_calibration_no_search(hass, air):
    air[ADDR].status = status()[:8] + bytes(12)
    entry = await setup(hass)
    assert entry.data["fingerprint"] is None
    air[MOVED] = air.pop(ADDR)
    before = len(air[MOVED].connections)
    await refresh(hass, entry)
    assert entry.data["address"] == ADDR and len(air[MOVED].connections) == before


# --- Live measurement ----------------------------------------------------------------------


async def test_live(hass, air):
    entry = await setup(hass)
    await live(hass, True)
    assert v(hass, "switch.easylevel_live") == "on"
    air[ADDR].packet = accel(x=2845, z=16135)
    await asyncio.sleep(0.15)
    assert v(hass, "sensor.easylevel_roll") == "-10.0"
    assert v(hass, "sensor.easylevel_leveling") == "raise_left"
    connections = len(air[ADDR].connections)
    await entry.runtime_data.async_refresh()
    await live(hass, True)
    assert len(air[ADDR].connections) == connections
    await live(hass, False)
    assert v(hass, "switch.easylevel_live") == "off" and all_closed(air[ADDR])


async def test_live_reconnects(hass, air):
    await setup(hass)
    air[ADDR].drop_after = 3
    await live(hass, True)
    await asyncio.sleep(0.4)
    assert len(air[ADDR].connections) > 2 and v(hass, "switch.easylevel_live") == "on"
    await live(hass, False)
    assert all_closed(air[ADDR])


async def test_live_ends_by_itself_and_on_unload(hass, air):
    entry = await setup(hass)
    with patch.object(co, "LIVE_SECONDS", 0.1):
        await live(hass, True)
        await asyncio.sleep(0.25)
        await hass.async_block_till_done()
        assert v(hass, "switch.easylevel_live") == "off"
    await live(hass, True)
    assert await hass.config_entries.async_unload(entry.entry_id)
    assert all_closed(air[ADDR])


# --- Setup ---------------------------------------------------------------------------------


async def discover(hass, address=ADDR, name=NAME):
    return await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": SOURCE_BLUETOOTH}, data=Info(address, name)
    )


async def test_discovery(hass):
    result = await discover(hass)
    assert result["step_id"] == "confirm"
    result = await hass.config_entries.flow.async_configure(result["flow_id"], {})
    await hass.async_block_till_done()
    assert result["type"] == "create_entry" and result["title"] == "EasyLevel"
    (entry,) = hass.config_entries.async_entries(DOMAIN)
    assert entry.state is ConfigEntryState.LOADED and entry.data["address"] == ADDR
    # Neither the same box nor one with the same name is offered again.
    assert (await discover(hass))["reason"] == "already_configured"
    assert (await discover(hass, MOVED))["reason"] == "already_configured"
    assert (await discover(hass, MOVED, "CARATIyy"))["step_id"] == "confirm"


async def test_added_by_hand(hass, air):
    air["AA:BB:CC:00:11:66"] = Box(name="Something else")
    air[MOVED] = Box(FOREIGN)
    start = {"context": {"source": SOURCE_USER}}
    for address in (ADDR, MOVED):  # a second box with the same name is possible here
        result = await hass.config_entries.flow.async_init(DOMAIN, **start)
        assert list(result["data_schema"].schema["address"].container) == [ADDR, MOVED]
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"], {"address": address}
        )
        assert result["type"] == "create_entry"
        await hass.async_block_till_done()
    result = await hass.config_entries.flow.async_init(DOMAIN, **start)
    result = await hass.config_entries.flow.async_configure(result["flow_id"], {"address": ADDR})
    assert result["reason"] == "already_configured"
    for entry in hass.config_entries.async_entries(DOMAIN):
        assert await hass.config_entries.async_remove(entry.entry_id)
    air.clear()
    result = await hass.config_entries.flow.async_init(DOMAIN, **start)
    assert result["reason"] == "no_devices_found"


# --- Texts ---------------------------------------------------------------------------------


async def test_german_names(hass):
    await setup(hass, "de")
    names = {s.entity_id: s.attributes["friendly_name"] for s in hass.states.async_all()}
    assert names["sensor.easylevel_leveling"] == "EasyLevel Ausrichtung"
    assert names["sensor.easylevel_roll"] == "EasyLevel Neigung quer"


def test_texts_are_complete():
    folder = Path(co.__file__).parent
    texts = {
        lang: json.loads((folder / f"translations/{lang}.json").read_text())
        for lang in ("de", "en")
    }

    def keys(node, path=""):
        if not isinstance(node, dict):
            return {path}
        return {k for key, value in node.items() for k in keys(value, f"{path}/{key}")}

    assert keys(texts["de"]) == keys(texts["en"])
    for text in texts.values():
        assert list(text["entity"]["sensor"]["leveling"]["state"]) == pr.LEVELING_STATES
        assert set(text["exceptions"]) == set(
            re.findall(r'_failed\("(\w+)"', (folder / "coordinator.py").read_text())
        )
