"""The config, reauth, reconfigure and options flows.

Copyright (c) 2026 Cassar & Son Industries L.L.C.
SPDX-License-Identifier: GPL-3.0-or-later
"""

from __future__ import annotations

from unittest.mock import patch

import pytest

from homeassistant import config_entries
from homeassistant.const import CONF_API_TOKEN, CONF_URL
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.netalertx.api import NetAlertXConnectionError
from custom_components.netalertx.const import CONF_EVENT_HOURS, CONF_SCAN_INTERVAL, CONF_UI_URL, DOMAIN

from .conftest import NODE, TOKEN, URL, FakeNetAlertX


async def _start(hass: HomeAssistant) -> str:
    result = await hass.config_entries.flow.async_init(DOMAIN, context={"source": config_entries.SOURCE_USER})
    assert result["type"] is FlowResultType.FORM
    return result["flow_id"]


async def test_user_flow(hass: HomeAssistant, netalertx: FakeNetAlertX) -> None:
    flow_id = await _start(hass)
    result = await hass.config_entries.flow.async_configure(flow_id, {CONF_URL: "netalertx.test:20212/", CONF_API_TOKEN: f" {TOKEN} "})
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["title"] == "NetAlertX (netalertx.test)"
    assert result["data"] == {CONF_URL: URL, CONF_API_TOKEN: TOKEN}
    assert result["result"].unique_id == NODE


async def test_user_flow_without_node_name(hass: HomeAssistant, netalertx: FakeNetAlertX) -> None:
    netalertx.settings["SYNC_node_name"] = ""
    flow_id = await _start(hass)
    result = await hass.config_entries.flow.async_configure(flow_id, {CONF_URL: URL, CONF_API_TOKEN: TOKEN})
    assert result["result"].unique_id == URL


@pytest.mark.parametrize(
    ("url", "token", "errors"),
    [
        ("ftp://netalertx.test", TOKEN, {CONF_URL: "invalid_url"}),
        (URL, "   ", {CONF_API_TOKEN: "invalid_auth"}),
        (URL, "wrong", {CONF_API_TOKEN: "invalid_auth"}),
    ],
)
async def test_user_flow_errors(hass: HomeAssistant, netalertx: FakeNetAlertX, url: str, token: str, errors: dict) -> None:
    flow_id = await _start(hass)
    result = await hass.config_entries.flow.async_configure(flow_id, {CONF_URL: url, CONF_API_TOKEN: token})
    assert result["type"] is FlowResultType.FORM
    assert result["errors"] == errors


async def test_user_flow_not_netalertx(hass: HomeAssistant, netalertx: FakeNetAlertX) -> None:
    netalertx.fail["/auth"] = 500
    flow_id = await _start(hass)
    result = await hass.config_entries.flow.async_configure(flow_id, {CONF_URL: URL, CONF_API_TOKEN: TOKEN})
    assert result["errors"] == {"base": "not_netalertx"}


@pytest.mark.parametrize(("error", "key"), [(NetAlertXConnectionError("down"), "cannot_connect"), (RuntimeError, "unknown")])
async def test_user_flow_exceptions(hass: HomeAssistant, netalertx: FakeNetAlertX, error: Exception, key: str) -> None:
    flow_id = await _start(hass)
    with patch("custom_components.netalertx.config_flow.NetAlertXClient.async_check", side_effect=error):
        result = await hass.config_entries.flow.async_configure(flow_id, {CONF_URL: URL, CONF_API_TOKEN: TOKEN})
    assert result["errors"] == {"base": key}
    result = await hass.config_entries.flow.async_configure(flow_id, {CONF_URL: URL, CONF_API_TOKEN: TOKEN})
    assert result["type"] is FlowResultType.CREATE_ENTRY


async def test_user_flow_already_configured(hass: HomeAssistant, netalertx: FakeNetAlertX, config_entry: MockConfigEntry) -> None:
    config_entry.add_to_hass(hass)
    flow_id = await _start(hass)
    result = await hass.config_entries.flow.async_configure(flow_id, {CONF_URL: URL, CONF_API_TOKEN: TOKEN})
    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "already_configured"


async def test_reauth(hass: HomeAssistant, setup_integration: MockConfigEntry, netalertx: FakeNetAlertX) -> None:
    result = await setup_integration.start_reauth_flow(hass)
    assert result["step_id"] == "reauth_confirm"
    result = await hass.config_entries.flow.async_configure(result["flow_id"], {CONF_API_TOKEN: "wrong"})
    assert result["errors"] == {CONF_API_TOKEN: "invalid_auth"}
    result = await hass.config_entries.flow.async_configure(result["flow_id"], {CONF_API_TOKEN: TOKEN})
    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "reauth_successful"


async def test_reconfigure(hass: HomeAssistant, setup_integration: MockConfigEntry, netalertx: FakeNetAlertX) -> None:
    result = await setup_integration.start_reconfigure_flow(hass)
    assert result["step_id"] == "reconfigure"
    result = await hass.config_entries.flow.async_configure(result["flow_id"], {CONF_URL: "ftp://bad", CONF_API_TOKEN: TOKEN})
    assert result["errors"] == {CONF_URL: "invalid_url"}
    result = await hass.config_entries.flow.async_configure(result["flow_id"], {CONF_URL: URL + "/", CONF_API_TOKEN: TOKEN})
    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "reconfigure_successful"
    assert setup_integration.data[CONF_URL] == URL


async def test_reconfigure_other_instance(hass: HomeAssistant, setup_integration: MockConfigEntry, netalertx: FakeNetAlertX) -> None:
    netalertx.settings["SYNC_node_name"] = "NAX-other"
    result = await setup_integration.start_reconfigure_flow(hass)
    result = await hass.config_entries.flow.async_configure(result["flow_id"], {CONF_URL: URL, CONF_API_TOKEN: TOKEN})
    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "wrong_instance"


async def test_options(hass: HomeAssistant, setup_integration: MockConfigEntry) -> None:
    result = await hass.config_entries.options.async_init(setup_integration.entry_id)
    assert result["type"] is FlowResultType.FORM
    result = await hass.config_entries.options.async_configure(
        result["flow_id"], {CONF_UI_URL: "ftp://nax.example.lan", CONF_SCAN_INTERVAL: 30, CONF_EVENT_HOURS: 48}
    )
    assert result["errors"] == {CONF_UI_URL: "invalid_url"}
    result = await hass.config_entries.options.async_configure(
        result["flow_id"], {CONF_UI_URL: "https://nax.example.lan/", CONF_SCAN_INTERVAL: 30, CONF_EVENT_HOURS: 48}
    )
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert setup_integration.options == {CONF_UI_URL: "https://nax.example.lan", CONF_SCAN_INTERVAL: 30, CONF_EVENT_HOURS: 48}
    await hass.async_block_till_done()
    assert setup_integration.runtime_data.ui_url == "https://nax.example.lan"
    assert setup_integration.runtime_data.coordinator.event_hours == 48

    result = await hass.config_entries.options.async_init(setup_integration.entry_id)
    result = await hass.config_entries.options.async_configure(
        result["flow_id"], {CONF_SCAN_INTERVAL: 60, CONF_EVENT_HOURS: 24}
    )
    assert CONF_UI_URL not in setup_integration.options
