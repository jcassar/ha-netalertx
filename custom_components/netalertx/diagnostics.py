"""Diagnostics: the settings without the token, the host's health, and the latest reading with names, addresses
and MACs hidden.

Copyright (c) 2026 Cassar & Son Industries L.L.C.
SPDX-License-Identifier: GPL-3.0-or-later
"""

from __future__ import annotations

from collections import Counter
from typing import Any

from homeassistant.components.diagnostics import async_redact_data
from homeassistant.const import CONF_API_TOKEN, CONF_URL
from homeassistant.core import HomeAssistant

from .api import NetAlertXError
from .const import CONF_UI_URL
from .coordinator import NetAlertXConfigEntry

TO_REDACT = {CONF_API_TOKEN, CONF_URL, CONF_UI_URL, "ui_url", "node", "mac", "name", "ip", "fqdn", "owner", "parent", "comments"}


async def async_get_config_entry_diagnostics(hass: HomeAssistant, entry: NetAlertXConfigEntry) -> dict[str, Any]:
    """The diagnostics of one NetAlertX."""
    runtime = entry.runtime_data
    coordinator = runtime.coordinator
    data = coordinator.data
    try:
        health: dict[str, Any] | str = await runtime.client.async_health()
    except NetAlertXError as err:
        health = f"unavailable: {err}"
    out: dict[str, Any] = {
        "entry": dict(entry.data),
        "options": dict(entry.options),
        "version": runtime.version,
        "node": runtime.node,
        "ui_url": runtime.ui_url,
        "health": health,
        "last_update_success": coordinator.last_update_success,
        "data": None
        if data is None
        else {
            "totals": data.totals,
            "statuses": dict(Counter(d.status for d in data.devices)),
            "event_types": dict(Counter(e.type for e in data.events)),
            "devices_sample": [d.as_dict() for d in data.devices[:5]],
        },
    }
    return async_redact_data(out, TO_REDACT)
