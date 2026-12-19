"""The card's websocket commands and its file, served without caching; its JavaScript, run with Node when installed.

Copyright (c) 2026 Cassar & Son Industries L.L.C.
SPDX-License-Identifier: GPL-3.0-or-later
"""

from __future__ import annotations

from pathlib import Path
import shutil
import subprocess
from typing import Any
from unittest.mock import patch

import pytest

from homeassistant.core import HomeAssistant
from homeassistant.setup import async_setup_component
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.netalertx.const import CARD_URL
from custom_components.netalertx.frontend import async_register_frontend

from .conftest import FakeNetAlertX, device

SCRIPT = Path(__file__).parent / "js" / "card.test.mjs"


async def test_entries_and_subscribe(hass: HomeAssistant, hass_ws_client: Any, setup_integration: MockConfigEntry, netalertx: FakeNetAlertX) -> None:
    client = await hass_ws_client(hass)
    await client.send_json_auto_id({"type": "netalertx/entries"})
    msg = await client.receive_json()
    assert msg["result"] == {"entries": [{"entry_id": setup_integration.entry_id, "title": "NetAlertX (netalertx.test)"}]}

    await client.send_json_auto_id({"type": "netalertx/subscribe", "entry": "NetAlertX (netalertx.test)"})
    msg = await client.receive_json()
    assert msg["success"]
    msg = await client.receive_json()
    data = msg["event"]
    assert data["ui_url"] == "http://netalertx.test:20211"
    assert data["version"] == "26.12.0"
    assert data["totals"] == {"all": 5, "online": 3, "offline": 2, "down": 1, "new": 2, "favorites": 1, "archived": 1}
    assert len(data["devices"]) == 6
    laptop = next(d for d in data["devices"] if d["mac"] == "aa:00:00:00:00:02")
    assert laptop["status"] == "online" and laptop["new"] is True and laptop["ip"] == "10.0.0.20"
    assert data["events"][0] == {
        "time": "2026-12-19T15:58:00+00:00", "type": "Connected", "mac": "aa:00:00:00:00:02", "ip": "10.0.0.20",
        "info": "", "name": "Laptop",
    }

    netalertx.devices.append(device("aa:00:00:00:00:07", "Tablet", "10.0.0.70", new=1))
    await setup_integration.runtime_data.coordinator.async_refresh()
    msg = await client.receive_json()
    assert msg["event"]["totals"]["new"] == 3


async def test_subscribe_unknown(hass: HomeAssistant, hass_ws_client: Any, setup_integration: MockConfigEntry) -> None:
    client = await hass_ws_client(hass)
    await client.send_json_auto_id({"type": "netalertx/subscribe", "entry": "nope"})
    msg = await client.receive_json()
    assert not msg["success"] and msg["error"]["code"] == "not_found"


async def test_subscribe_none_set_up(hass: HomeAssistant, hass_ws_client: Any, netalertx: FakeNetAlertX) -> None:
    assert await async_setup_component(hass, "netalertx", {})
    client = await hass_ws_client(hass)
    await client.send_json_auto_id({"type": "netalertx/subscribe"})
    msg = await client.receive_json()
    assert msg["error"]["code"] == "not_found"


async def test_card_file(hass: HomeAssistant, hass_client_no_auth: Any) -> None:
    assert await async_setup_component(hass, "http", {})
    hass.config.components.add("frontend")
    with patch("homeassistant.components.frontend.add_extra_js_url") as add_js:
        await async_register_frontend(hass)
    assert add_js.call_args[0][1].startswith(f"{CARD_URL}?v=")
    client = await hass_client_no_auth()
    resp = await client.get(CARD_URL)
    assert resp.status == 200
    assert resp.headers["Cache-Control"] == "no-cache"
    assert "netalertx-card" in await resp.text()
    resp = await client.get(CARD_URL, headers={"If-None-Match": resp.headers["ETag"]})
    assert resp.status == 304


async def test_card_not_registered_without_frontend(hass: HomeAssistant) -> None:
    assert "frontend" not in hass.config.components
    with patch("homeassistant.components.frontend.add_extra_js_url") as add_js:
        await async_register_frontend(hass)
    add_js.assert_not_called()


@pytest.mark.skipif(shutil.which("node") is None, reason="Node is not installed")
def test_card_js() -> None:
    result = subprocess.run(["node", str(SCRIPT)], capture_output=True, text=True, timeout=60, check=False)
    assert result.returncode == 0, result.stdout + result.stderr
    assert "FAIL" not in result.stdout
