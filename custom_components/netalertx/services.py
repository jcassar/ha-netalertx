"""Actions, for admins only: acknowledge new devices, archive a device, Wake-on-LAN, and a scan now.

Copyright (c) 2026 Cassar & Son Industries L.L.C.
SPDX-License-Identifier: GPL-3.0-or-later
"""

from __future__ import annotations

from typing import Any

import voluptuous as vol

from homeassistant.config_entries import ConfigEntryState
from homeassistant.core import HomeAssistant, ServiceCall, ServiceResponse, SupportsResponse, callback
from homeassistant.exceptions import HomeAssistantError, ServiceValidationError
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers.service import async_register_admin_service

from .api import NetAlertXError, valid_mac
from .const import ATTR_CONFIG_ENTRY_ID, DOMAIN, SCAN_TYPES
from .coordinator import NetAlertXConfigEntry

SERVICE_ACKNOWLEDGE = "acknowledge"
SERVICE_ACKNOWLEDGE_ALL = "acknowledge_all"
SERVICE_ARCHIVE = "archive"
SERVICE_WAKE_ON_LAN = "wake_on_lan"
SERVICE_TRIGGER_SCAN = "trigger_scan"

ATTR_MAC = "mac"
ATTR_ARCHIVED = "archived"
ATTR_SCAN_TYPE = "scan_type"


def _mac(value: Any) -> str:
    mac = str(value).strip().lower().replace("-", ":")
    if not valid_mac(mac):
        raise vol.Invalid(f"Not a MAC address: {value}")
    return mac


ENTRY = {vol.Optional(ATTR_CONFIG_ENTRY_ID): cv.string}
MACS_SCHEMA = vol.Schema({**ENTRY, vol.Required(ATTR_MAC): vol.All(cv.ensure_list, [_mac])})
ARCHIVE_SCHEMA = vol.Schema(
    {**ENTRY, vol.Required(ATTR_MAC): vol.All(cv.ensure_list, [_mac]), vol.Optional(ATTR_ARCHIVED, default=True): cv.boolean}
)
WOL_SCHEMA = vol.Schema({**ENTRY, vol.Required(ATTR_MAC): _mac})
SCAN_SCHEMA = vol.Schema(
    {**ENTRY, vol.Optional(ATTR_SCAN_TYPE, default="arpscan"): vol.All(cv.string, vol.Lower, vol.In(SCAN_TYPES))}
)
ALL_SCHEMA = vol.Schema(ENTRY)


def _entry(hass: HomeAssistant, entry_id: str | None) -> NetAlertXConfigEntry:
    """The NetAlertX the action is for: the one named, or the only one."""
    entries = [e for e in hass.config_entries.async_entries(DOMAIN) if e.state is ConfigEntryState.LOADED]
    if entry_id:
        entries = [e for e in entries if e.entry_id == entry_id]
    if not entries:
        raise ServiceValidationError(translation_domain=DOMAIN, translation_key="entry_not_found")
    if len(entries) > 1:
        raise ServiceValidationError(translation_domain=DOMAIN, translation_key="entry_ambiguous")
    return entries[0]


def _failed(err: NetAlertXError) -> HomeAssistantError:
    return HomeAssistantError(translation_domain=DOMAIN, translation_key="action_failed", translation_placeholders={"error": str(err)})


async def _set_column(entry: NetAlertXConfigEntry, macs: list[str], column: str, value: int) -> int:
    """Sets one field on each device; refreshes; how many were set."""
    runtime = entry.runtime_data
    try:
        for mac in macs:
            await runtime.client.async_update_column(mac, column, value)
    except NetAlertXError as err:
        raise _failed(err) from err
    finally:
        await runtime.coordinator.async_request_refresh()
    return len(macs)


async def _acknowledge(call: ServiceCall) -> ServiceResponse:
    entry = _entry(call.hass, call.data.get(ATTR_CONFIG_ENTRY_ID))
    count = await _set_column(entry, call.data[ATTR_MAC], "devIsNew", 0)
    return {"acknowledged": count}


async def _acknowledge_all(call: ServiceCall) -> ServiceResponse:
    entry = _entry(call.hass, call.data.get(ATTR_CONFIG_ENTRY_ID))
    data = entry.runtime_data.coordinator.data
    macs = [d.mac for d in data.devices if d.new] if data else []
    count = await _set_column(entry, macs, "devIsNew", 0) if macs else 0
    return {"acknowledged": count}


async def _archive(call: ServiceCall) -> ServiceResponse:
    entry = _entry(call.hass, call.data.get(ATTR_CONFIG_ENTRY_ID))
    count = await _set_column(entry, call.data[ATTR_MAC], "devIsArchived", 1 if call.data[ATTR_ARCHIVED] else 0)
    return {"changed": count}


async def _wake_on_lan(call: ServiceCall) -> ServiceResponse:
    entry = _entry(call.hass, call.data.get(ATTR_CONFIG_ENTRY_ID))
    try:
        output = await entry.runtime_data.client.async_wake_on_lan(call.data[ATTR_MAC])
    except NetAlertXError as err:
        raise _failed(err) from err
    return {"output": output}


async def _trigger_scan(call: ServiceCall) -> None:
    entry = _entry(call.hass, call.data.get(ATTR_CONFIG_ENTRY_ID))
    try:
        await entry.runtime_data.client.async_trigger_scan(call.data[ATTR_SCAN_TYPE])
    except NetAlertXError as err:
        raise _failed(err) from err


@callback
def async_setup_services(hass: HomeAssistant) -> None:
    """Registers the actions (admins only: they change NetAlertX or send packets on the network)."""
    for name, handler, schema, response in (
        (SERVICE_ACKNOWLEDGE, _acknowledge, MACS_SCHEMA, SupportsResponse.OPTIONAL),
        (SERVICE_ACKNOWLEDGE_ALL, _acknowledge_all, ALL_SCHEMA, SupportsResponse.OPTIONAL),
        (SERVICE_ARCHIVE, _archive, ARCHIVE_SCHEMA, SupportsResponse.OPTIONAL),
        (SERVICE_WAKE_ON_LAN, _wake_on_lan, WOL_SCHEMA, SupportsResponse.OPTIONAL),
        (SERVICE_TRIGGER_SCAN, _trigger_scan, SCAN_SCHEMA, SupportsResponse.NONE),
    ):
        async_register_admin_service(hass, DOMAIN, name, handler, schema=schema, supports_response=response)
