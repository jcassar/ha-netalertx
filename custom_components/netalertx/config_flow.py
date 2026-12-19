"""Config flow: the API's address and the API token (NetAlertX: Settings > Core > General > API token). Options: the
web UI's address, how often to read, and how far back the events go.

Copyright (c) 2026 Cassar & Son Industries L.L.C.
SPDX-License-Identifier: GPL-3.0-or-later
"""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any
from urllib.parse import urlsplit

import voluptuous as vol

from homeassistant.config_entries import ConfigEntry, ConfigFlow, ConfigFlowResult, OptionsFlowWithReload
from homeassistant.const import CONF_API_TOKEN, CONF_URL
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.selector import (
    NumberSelector,
    NumberSelectorConfig,
    NumberSelectorMode,
    TextSelector,
    TextSelectorConfig,
    TextSelectorType,
)

from .api import NetAlertXAuthError, NetAlertXClient, NetAlertXConnectionError, NetAlertXError, normalize_url
from .const import (
    CONF_EVENT_HOURS,
    CONF_SCAN_INTERVAL,
    CONF_UI_URL,
    DEFAULT_EVENT_HOURS,
    DEFAULT_SCAN_INTERVAL,
    DEFAULT_URL,
    DOMAIN,
    LOGGER,
    MAX_EVENT_HOURS,
    MAX_SCAN_INTERVAL,
    MIN_SCAN_INTERVAL,
)

TOKEN_SELECTOR = TextSelector(TextSelectorConfig(type=TextSelectorType.PASSWORD))
URL_SELECTOR = TextSelector(TextSelectorConfig(type=TextSelectorType.URL))


def _valid_url(url: str) -> bool:
    parts = urlsplit(url)
    return parts.scheme in ("http", "https") and bool(parts.hostname)


async def validate(hass: HomeAssistant, raw_url: str, token: str) -> tuple[dict[str, str], dict[str, Any], str | None]:
    """(errors, data, node name): checks the token and reads NetAlertX's node name (its unique ID)."""
    url = normalize_url(raw_url)
    if not _valid_url(url):
        return {CONF_URL: "invalid_url"}, {}, None
    if not token.strip():
        return {CONF_API_TOKEN: "invalid_auth"}, {}, None
    client = NetAlertXClient(async_get_clientsession(hass), url, token)
    try:
        await client.async_check()
        node = await client.async_setting("SYNC_node_name")
    except NetAlertXAuthError:
        return {CONF_API_TOKEN: "invalid_auth"}, {}, None
    except NetAlertXConnectionError:
        return {"base": "cannot_connect"}, {}, None
    except NetAlertXError:
        return {"base": "not_netalertx"}, {}, None
    except Exception:  # noqa: BLE001
        LOGGER.exception("Unexpected error checking NetAlertX")
        return {"base": "unknown"}, {}, None
    return {}, {CONF_URL: url, CONF_API_TOKEN: token.strip()}, str(node) if node else None


def _unique_id(url: str, node: str | None) -> str:
    return node or url.lower()


def _title(url: str) -> str:
    return f"NetAlertX ({urlsplit(url).hostname})"


class NetAlertXConfigFlow(ConfigFlow, domain=DOMAIN):
    """Sets up a NetAlertX."""

    VERSION = 1

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: ConfigEntry) -> NetAlertXOptionsFlow:
        """The web UI's address, the reading interval, the events' window."""
        return NetAlertXOptionsFlow()

    async def async_step_user(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        """The address and the token."""
        errors: dict[str, str] = {}
        if user_input is not None:
            errors, data, node = await validate(self.hass, user_input[CONF_URL], user_input[CONF_API_TOKEN])
            if not errors:
                await self.async_set_unique_id(_unique_id(data[CONF_URL], node))
                self._abort_if_unique_id_configured(updates={CONF_URL: data[CONF_URL]})
                return self.async_create_entry(title=_title(data[CONF_URL]), data=data)
        schema = vol.Schema(
            {
                vol.Required(CONF_URL, default=user_input[CONF_URL] if user_input else DEFAULT_URL): URL_SELECTOR,
                vol.Required(CONF_API_TOKEN): TOKEN_SELECTOR,
            }
        )
        return self.async_show_form(
            step_id="user", data_schema=schema, errors=errors, description_placeholders={"example_url": DEFAULT_URL}
        )

    async def async_step_reauth(self, entry_data: Mapping[str, Any]) -> ConfigFlowResult:
        """NetAlertX refused the token (it was changed)."""
        return await self.async_step_reauth_confirm()

    async def async_step_reauth_confirm(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        """The new token."""
        entry = self._get_reauth_entry()
        errors: dict[str, str] = {}
        if user_input is not None:
            errors, data, _node = await validate(self.hass, entry.data[CONF_URL], user_input[CONF_API_TOKEN])
            if not errors:
                return self.async_update_reload_and_abort(entry, data_updates=data)
        return self.async_show_form(
            step_id="reauth_confirm",
            data_schema=vol.Schema({vol.Required(CONF_API_TOKEN): TOKEN_SELECTOR}),
            description_placeholders={"url": entry.data[CONF_URL]},
            errors=errors,
        )

    async def async_step_reconfigure(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        """A new address or token for the same NetAlertX."""
        entry = self._get_reconfigure_entry()
        errors: dict[str, str] = {}
        if user_input is not None:
            errors, data, node = await validate(self.hass, user_input[CONF_URL], user_input[CONF_API_TOKEN])
            if not errors:
                new_id = _unique_id(data[CONF_URL], node)
                # The address may change; the NetAlertX must stay the same (its node name, when both have one).
                old_id = entry.unique_id or ""
                if node and new_id != old_id and not old_id.startswith(("http://", "https://")):
                    return self.async_abort(reason="wrong_instance")
                return self.async_update_reload_and_abort(
                    entry, unique_id=new_id, title=_title(data[CONF_URL]), data_updates=data
                )
        schema = vol.Schema(
            {
                vol.Required(CONF_URL, default=(user_input or entry.data)[CONF_URL]): URL_SELECTOR,
                vol.Required(CONF_API_TOKEN, default=entry.data[CONF_API_TOKEN]): TOKEN_SELECTOR,
            }
        )
        return self.async_show_form(step_id="reconfigure", data_schema=schema, errors=errors)


class NetAlertXOptionsFlow(OptionsFlowWithReload):
    """The web UI's address (for the card's links), how often NetAlertX is read, and how far back events go."""

    async def async_step_init(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        errors: dict[str, str] = {}
        if user_input is not None:
            ui_url = normalize_url(str(user_input.get(CONF_UI_URL) or ""))
            if ui_url and not _valid_url(ui_url):
                errors[CONF_UI_URL] = "invalid_url"
            else:
                options = {
                    CONF_SCAN_INTERVAL: int(user_input[CONF_SCAN_INTERVAL]),
                    CONF_EVENT_HOURS: int(user_input[CONF_EVENT_HOURS]),
                }
                if ui_url:
                    options[CONF_UI_URL] = ui_url
                return self.async_create_entry(data=options)
        current = {**self.config_entry.options, **(user_input or {})}
        schema = vol.Schema(
            {
                vol.Optional(CONF_UI_URL, description={"suggested_value": current.get(CONF_UI_URL)}): URL_SELECTOR,
                vol.Required(
                    CONF_SCAN_INTERVAL, default=current.get(CONF_SCAN_INTERVAL, DEFAULT_SCAN_INTERVAL)
                ): NumberSelector(
                    NumberSelectorConfig(
                        min=MIN_SCAN_INTERVAL, max=MAX_SCAN_INTERVAL, step=5, mode=NumberSelectorMode.BOX, unit_of_measurement="s"
                    )
                ),
                vol.Required(CONF_EVENT_HOURS, default=current.get(CONF_EVENT_HOURS, DEFAULT_EVENT_HOURS)): NumberSelector(
                    NumberSelectorConfig(min=1, max=MAX_EVENT_HOURS, step=1, mode=NumberSelectorMode.BOX, unit_of_measurement="h")
                ),
            }
        )
        return self.async_show_form(step_id="init", data_schema=schema, errors=errors)
