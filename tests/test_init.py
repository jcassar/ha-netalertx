"""Setup, the coordinator, the sensors, the events fired, diagnostics.

Copyright (c) 2026 Cassar & Son Industries L.L.C.
SPDX-License-Identifier: GPL-3.0-or-later
"""

from __future__ import annotations

from typing import Any

from homeassistant.config_entries import ConfigEntryState
from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry as er
from pytest_homeassistant_custom_component.common import MockConfigEntry, async_capture_events
from pytest_homeassistant_custom_component.components.diagnostics import get_diagnostics_for_config_entry

from custom_components.netalertx.api import default_ui_url, normalize_url, valid_mac
from custom_components.netalertx.const import EVENT_DEVICE_DOWN, EVENT_NEW_DEVICE
from custom_components.netalertx.coordinator import parse_time, to_device

from .conftest import TOKEN, FakeNetAlertX, device


async def test_setup_and_sensors(hass: HomeAssistant, setup_integration: MockConfigEntry) -> None:
    entry = setup_integration
    assert entry.state is ConfigEntryState.LOADED
    runtime = entry.runtime_data
    assert runtime.version == "26.12.0"
    assert runtime.node == "NAX-0000test"
    assert runtime.ui_url == "http://netalertx.test:20211"
    states = {s: hass.states.get(f"sensor.netalertx_netalertx_test_{s}") for s in ("devices", "online", "offline", "down", "new_devices", "last_event")}
    assert states["devices"].state == "5"
    assert states["online"].state == "3"
    assert states["offline"].state == "2"
    assert states["down"].state == "1"
    assert states["new_devices"].state == "2"
    assert states["down"].attributes["devices"] == [{"name": "Camera", "ip": "10.0.0.40", "mac": "aa:00:00:00:00:04"}]
    assert [d["name"] for d in states["new_devices"].attributes["devices"]] == ["(unknown).example.lan", "Laptop"]
    assert states["last_event"].state == "2026-12-19T15:58:00+00:00"
    assert states["last_event"].attributes["name"] == "Laptop"
    assert "devices" not in states["devices"].attributes
    registry = er.async_get(hass)
    assert registry.async_get("sensor.netalertx_netalertx_test_archived").disabled_by is not None
    assert await hass.config_entries.async_unload(entry.entry_id)


async def test_device_model() -> None:
    d = to_device(device("AA:00:00:00:00:09", "(unknown)", "10.0.0.9", present=0, down=1))
    assert d.mac == "aa:00:00:00:00:09"
    assert d.name == "(unknown).example.lan"  # no name: its host name
    assert d.status == "down"
    assert to_device({**device("aa:00:00:00:00:0a", "x", "1.2.3.4", present=0), "devIsSleeping": 1}).status == "sleeping"
    assert to_device({"devMac": "aa:00:00:00:00:0b"}).name == "aa:00:00:00:00:0b"
    assert to_device({"devMac": "aa:00:00:00:00:0c", "devIsNew": "x"}).new is False
    assert parse_time("") is None
    assert parse_time("not a date") is None
    assert parse_time("2026-12-19T10:00:00-06:00").isoformat() == "2026-12-19T10:00:00-06:00"


async def test_helpers() -> None:
    assert normalize_url(" host:20212/ ") == "http://host:20212"
    assert default_ui_url("http://host:20212") == "http://host:20211"
    assert default_ui_url("http://[fe80::1]:20212") == "http://[fe80::1]:20211"
    assert default_ui_url("https://nax.example.lan/api") == "https://nax.example.lan/api"
    assert valid_mac("aa-bb-cc-dd-ee-ff")
    assert not valid_mac("aa:bb:cc")


async def test_device_lookup(hass: HomeAssistant, setup_integration: MockConfigEntry) -> None:
    data = setup_integration.runtime_data.coordinator.data
    assert data.device("AA-00-00-00-00-06").name == "(unknown).example.lan"
    assert data.device("aa:00:00:00:00:99") is None


async def test_setup_auth_failed(hass: HomeAssistant, netalertx: FakeNetAlertX, config_entry: MockConfigEntry) -> None:
    config_entry.add_to_hass(hass)
    hass.config_entries.async_update_entry(config_entry, data={**config_entry.data, "api_token": "wrong"})
    await hass.config_entries.async_setup(config_entry.entry_id)
    assert config_entry.state is ConfigEntryState.SETUP_ERROR
    assert any(f["step_id"] == "reauth_confirm" for f in hass.config_entries.flow.async_progress())


async def test_setup_not_ready(hass: HomeAssistant, netalertx: FakeNetAlertX, config_entry: MockConfigEntry) -> None:
    netalertx.fail["/auth"] = 502
    config_entry.add_to_hass(hass)
    await hass.config_entries.async_setup(config_entry.entry_id)
    assert config_entry.state is ConfigEntryState.SETUP_RETRY


async def test_events_fired(hass: HomeAssistant, setup_integration: MockConfigEntry, netalertx: FakeNetAlertX) -> None:
    new_events = async_capture_events(hass, EVENT_NEW_DEVICE)
    down_events = async_capture_events(hass, EVENT_DEVICE_DOWN)
    netalertx.devices.append(device("aa:00:00:00:00:07", "Tablet", "10.0.0.70", new=1))
    printer = next(d for d in netalertx.devices if d["devName"] == "Printer")
    printer["devAlertDown"] = 1
    await setup_integration.runtime_data.coordinator.async_refresh()
    await hass.async_block_till_done()
    assert [e.data["name"] for e in new_events] == ["Tablet"]
    assert new_events[0].data["config_entry_id"] == setup_integration.entry_id
    assert [e.data["name"] for e in down_events] == ["Printer"]
    # Nothing changed: nothing fired again.
    await setup_integration.runtime_data.coordinator.async_refresh()
    await hass.async_block_till_done()
    assert len(new_events) == 1 and len(down_events) == 1


async def test_update_failures(hass: HomeAssistant, setup_integration: MockConfigEntry, netalertx: FakeNetAlertX) -> None:
    coordinator = setup_integration.runtime_data.coordinator
    netalertx.fail["/devices"] = 500
    await coordinator.async_refresh()
    assert not coordinator.last_update_success
    assert hass.states.get("sensor.netalertx_netalertx_test_devices").state == "unavailable"
    netalertx.fail.clear()
    netalertx.unsuccessful.add("/events")
    await coordinator.async_refresh()
    assert not coordinator.last_update_success
    netalertx.unsuccessful.clear()
    netalertx.devices = [device("aa:00:00:00:00:01", "Router", "10.0.0.1")]
    await coordinator.async_refresh()
    assert coordinator.last_update_success
    netalertx.token = "changed in NetAlertX"
    await coordinator.async_refresh()
    await hass.async_block_till_done()
    assert any(f["step_id"] == "reauth_confirm" for f in hass.config_entries.flow.async_progress())


async def test_pagination(hass: HomeAssistant, netalertx: FakeNetAlertX, config_entry: MockConfigEntry, monkeypatch: Any) -> None:
    monkeypatch.setattr("custom_components.netalertx.api.DEVICES_PAGE", 2)
    config_entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(config_entry.entry_id)
    assert len(config_entry.runtime_data.coordinator.data.devices) == 6
    offsets = [c for c in netalertx.calls if c[1] == "/devices/by-status"]
    assert len(offsets) == 4


async def test_diagnostics(hass: HomeAssistant, hass_client: Any, setup_integration: MockConfigEntry, netalertx: FakeNetAlertX) -> None:
    diag = await get_diagnostics_for_config_entry(hass, hass_client, setup_integration)
    assert diag["entry"]["api_token"] == "**REDACTED**"
    assert TOKEN not in str(diag)
    assert diag["health"]["cpu_temp"] == 30
    assert diag["data"]["totals"]["all"] == 5
    assert diag["data"]["devices_sample"][0]["mac"] == "**REDACTED**"
    assert "10.0.0." not in str(diag)
    netalertx.fail["/health"] = 500
    diag = await get_diagnostics_for_config_entry(hass, hass_client, setup_integration)
    assert diag["health"].startswith("unavailable")
