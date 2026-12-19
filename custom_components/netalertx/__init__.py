"""The NetAlertX integration: the devices on your network, what changed, and a dashboard card.

Copyright (c) 2026 Cassar & Son Industries L.L.C.
SPDX-License-Identifier: GPL-3.0-or-later
"""

from __future__ import annotations

from homeassistant.const import CONF_API_TOKEN, CONF_URL, Platform
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ConfigEntryAuthFailed, ConfigEntryNotReady
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.typing import ConfigType

from .api import NetAlertXAuthError, NetAlertXClient, NetAlertXError, default_ui_url, normalize_url
from .const import CONF_UI_URL, DOMAIN
from .coordinator import NetAlertXConfigEntry, NetAlertXCoordinator, NetAlertXRuntime
from .frontend import async_register_frontend
from .services import async_setup_services
from .websocket import async_register_websocket

PLATFORMS: list[Platform] = [Platform.SENSOR]
CONFIG_SCHEMA = cv.config_entry_only_config_schema(DOMAIN)


async def async_setup(hass: HomeAssistant, config: ConfigType) -> bool:
    """Registers the actions, and the card with its websocket commands."""
    async_setup_services(hass)
    async_register_websocket(hass)
    await async_register_frontend(hass)
    return True


async def async_setup_entry(hass: HomeAssistant, entry: NetAlertXConfigEntry) -> bool:
    """Connects to one NetAlertX with its API token."""
    client = NetAlertXClient(async_get_clientsession(hass), entry.data[CONF_URL], entry.data[CONF_API_TOKEN])
    try:
        await client.async_check()
        version = await client.async_setting("VERSION")
        node = await client.async_setting("SYNC_node_name")
    except NetAlertXAuthError as err:
        raise ConfigEntryAuthFailed(translation_domain=DOMAIN, translation_key="auth_failed") from err
    except NetAlertXError as err:
        raise ConfigEntryNotReady(
            translation_domain=DOMAIN, translation_key="cannot_connect", translation_placeholders={"error": str(err)}
        ) from err
    coordinator = NetAlertXCoordinator(hass, entry, client)
    entry.runtime_data = NetAlertXRuntime(
        client=client,
        coordinator=coordinator,
        ui_url=normalize_url(entry.options.get(CONF_UI_URL) or "") or default_ui_url(client.url),
        version=str(version).lstrip("v") if version else None,
        node=str(node) if node else None,
    )
    await coordinator.async_config_entry_first_refresh()
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


async def async_unload_entry(hass: HomeAssistant, entry: NetAlertXConfigEntry) -> bool:
    """Disconnects."""
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
