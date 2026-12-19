"""The card's websocket commands: netalertx/entries, the NetAlertX instances set up; netalertx/subscribe, one
instance's devices, totals and recent events, sent again after each reading.

Copyright (c) 2026 Cassar & Son Industries L.L.C.
SPDX-License-Identifier: GPL-3.0-or-later
"""

from __future__ import annotations

from typing import Any

import voluptuous as vol

from homeassistant.components import websocket_api
from homeassistant.config_entries import ConfigEntryState
from homeassistant.core import HomeAssistant, callback

from .const import DOMAIN
from .coordinator import NetAlertXConfigEntry


@callback
def async_register_websocket(hass: HomeAssistant) -> None:
    """Registers the commands."""
    websocket_api.async_register_command(hass, ws_entries)
    websocket_api.async_register_command(hass, ws_subscribe)


def _entries(hass: HomeAssistant) -> list[NetAlertXConfigEntry]:
    return [e for e in hass.config_entries.async_entries(DOMAIN) if e.state is ConfigEntryState.LOADED]


def _entry(hass: HomeAssistant, wanted: str | None) -> NetAlertXConfigEntry | None:
    """The instance a card names, by config entry ID or title; the first one when it names none."""
    entries = _entries(hass)
    if not wanted:
        return entries[0] if entries else None
    return next((e for e in entries if wanted in (e.entry_id, e.title)), None)


def snapshot(entry: NetAlertXConfigEntry) -> dict[str, Any]:
    """What the card shows of one instance."""
    runtime = entry.runtime_data
    data = runtime.coordinator.data
    return {
        "entry_id": entry.entry_id,
        "title": entry.title,
        "ui_url": runtime.ui_url,
        "version": runtime.version,
        "available": runtime.coordinator.last_update_success,
        **(data.as_dict() if data else {"updated": None, "totals": {}, "devices": [], "events": []}),
    }


@websocket_api.websocket_command({vol.Required("type"): "netalertx/entries"})
@callback
def ws_entries(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    """Every loaded instance: ID and title."""
    connection.send_result(msg["id"], {"entries": [{"entry_id": e.entry_id, "title": e.title} for e in _entries(hass)]})


@websocket_api.websocket_command({vol.Required("type"): "netalertx/subscribe", vol.Optional("entry"): str})
@callback
def ws_subscribe(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    """The instance's devices, totals and events now, then after each reading, until the card unsubscribes."""
    entry = _entry(hass, msg.get("entry"))
    if entry is None:
        connection.send_error(msg["id"], "not_found", "No NetAlertX by that name is set up")
        return
    coordinator = entry.runtime_data.coordinator

    @callback
    def send() -> None:
        connection.send_message(websocket_api.event_message(msg["id"], snapshot(entry)))

    connection.subscriptions[msg["id"]] = coordinator.async_add_listener(send)
    connection.send_result(msg["id"])
    send()
