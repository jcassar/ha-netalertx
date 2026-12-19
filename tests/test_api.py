"""The API client against odd answers: no connection, not JSON, HTTP errors.

Copyright (c) 2026 Cassar & Son Industries L.L.C.
SPDX-License-Identifier: GPL-3.0-or-later
"""

from __future__ import annotations

import aiohttp
import pytest

from homeassistant.core import HomeAssistant
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from pytest_homeassistant_custom_component.test_util.aiohttp import AiohttpClientMocker

from custom_components.netalertx.api import (
    NetAlertXAuthError,
    NetAlertXClient,
    NetAlertXConnectionError,
    NetAlertXError,
)

URL = "http://nax.test:20212"


async def test_errors(hass: HomeAssistant, aioclient_mock: AiohttpClientMocker) -> None:
    client = NetAlertXClient(async_get_clientsession(hass), URL, "token")
    aioclient_mock.get(f"{URL}/auth", exc=aiohttp.ClientConnectionError())
    with pytest.raises(NetAlertXConnectionError):
        await client.async_check()
    aioclient_mock.clear_requests()
    aioclient_mock.get(f"{URL}/auth", exc=TimeoutError())
    with pytest.raises(NetAlertXConnectionError):
        await client.async_check()
    aioclient_mock.clear_requests()
    aioclient_mock.get(f"{URL}/auth", text="<html>nginx</html>")
    with pytest.raises(NetAlertXError, match="Not JSON"):
        await client.async_check()
    aioclient_mock.clear_requests()
    aioclient_mock.get(f"{URL}/auth", status=401, json={})
    with pytest.raises(NetAlertXAuthError):
        await client.async_check()
    aioclient_mock.clear_requests()
    aioclient_mock.get(f"{URL}/auth", status=500, json={"message": "Internal"})
    with pytest.raises(NetAlertXError, match="Internal"):
        await client.async_check()
    aioclient_mock.clear_requests()
    aioclient_mock.get(f"{URL}/auth", status=404, json=[])
    with pytest.raises(NetAlertXError, match="HTTP 404"):
        await client.async_check()
    aioclient_mock.clear_requests()
    aioclient_mock.get(f"{URL}/auth", json={"success": False})
    with pytest.raises(NetAlertXError, match="reported a failure"):
        await client.async_check()


async def test_odd_shapes(hass: HomeAssistant, aioclient_mock: AiohttpClientMocker) -> None:
    client = NetAlertXClient(async_get_clientsession(hass), URL, "token")
    aioclient_mock.get(f"{URL}/settings/VERSION", json=["odd"])
    assert await client.async_setting("VERSION") is None
    aioclient_mock.get(f"{URL}/devices/by-status", json={"devices": [{"devMac": "aa:bb:cc:dd:ee:ff"}, "junk"]})
    assert await client.async_devices() == [{"devMac": "aa:bb:cc:dd:ee:ff"}]
    aioclient_mock.get(f"{URL}/events/recent", json={"events": [{"eveMac": str(i)} for i in range(30)]})
    assert len(await client.async_events(24, 10)) == 10  # cut to the limit even when NetAlertX ignores it
    aioclient_mock.clear_requests()
    aioclient_mock.get(f"{URL}/events/recent", json=["odd"])
    assert await client.async_events(24, 10) == []
    aioclient_mock.get(f"{URL}/health", json=["odd"])
    assert await client.async_health() == {}
    aioclient_mock.post(f"{URL}/nettools/wakeonlan", json=["odd"])
    assert await client.async_wake_on_lan("aa:bb:cc:dd:ee:ff") is None
    with pytest.raises(NetAlertXError, match="Unknown scan"):
        await client.async_trigger_scan("PING")
