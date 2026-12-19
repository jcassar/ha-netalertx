"""Fixtures: a made-up NetAlertX answering its API on a mocked HTTP session.

Copyright (c) 2026 Cassar & Son Industries L.L.C.
SPDX-License-Identifier: GPL-3.0-or-later
"""

from __future__ import annotations

import copy
import re
from typing import Any

import pytest

from homeassistant.const import CONF_API_TOKEN, CONF_URL
from homeassistant.core import HomeAssistant
from pytest_homeassistant_custom_component.common import MockConfigEntry
from pytest_homeassistant_custom_component.test_util.aiohttp import (
    AiohttpClientMocker,
    AiohttpClientMockResponse,
)

from custom_components.netalertx.const import DOMAIN

URL = "http://netalertx.test:20212"
TOKEN = "t_madeUpToken123"
NODE = "NAX-0000test"
NOW = "2026-12-19 16:00:00"


def device(mac: str, name: str, ip: str, *, present: int = 1, new: int = 0, archived: int = 0, down: int = 0,
           favorite: int = 0, last: str = NOW, vendor: str = "Example Corp") -> dict[str, Any]:
    """A device as /devices/by-status gives it (a few of its many fields)."""
    return {
        "devMac": mac, "devName": name, "devLastIP": ip, "devPrimaryIPv4": ip, "devVendor": vendor,
        "devFQDN": f"{name.lower()}.example.lan.", "devType": "", "devOwner": "", "devGroup": "", "devLocation": "",
        "devFirstConnection": "2026-06-16 10:50:57", "devLastConnection": last, "devPresentLastScan": present,
        "devIsNew": new, "devIsArchived": archived, "devFavorite": favorite, "devAlertDown": down,
        "devIsSleeping": 0, "devFlapping": 0, "devStaticIP": 0, "devParentMAC": "", "devComments": "",
        "devStatus": "New" if new else ("On-line" if present else "Off-line"),
    }


DEVICES: list[dict[str, Any]] = [
    device("aa:00:00:00:00:01", "Router", "10.0.0.1", favorite=1, down=1),
    device("aa:00:00:00:00:02", "Laptop", "10.0.0.20", new=1),
    device("aa:00:00:00:00:03", "Printer", "10.0.0.30", present=0, last="2026-12-18 08:00:00"),
    device("aa:00:00:00:00:04", "Camera", "10.0.0.40", present=0, down=1, last="2026-12-19 15:00:00"),
    device("aa:00:00:00:00:05", "Old phone", "10.0.0.50", present=0, archived=1, last="2026-01-01 00:00:00"),
    device("aa:00:00:00:00:06", "(unknown)", "10.0.0.60", present=1, new=1),
]

EVENTS: list[dict[str, Any]] = [
    {"eveDateTime": "2026-12-19 15:58:00", "eveEventType": "Connected", "eveIp": "10.0.0.20",
     "eveMac": "aa:00:00:00:00:02", "eveAdditionalInfo": ""},
    {"eveDateTime": "2026-12-19 15:00:00", "eveEventType": "Device Down", "eveIp": "10.0.0.40",
     "eveMac": "aa:00:00:00:00:04", "eveAdditionalInfo": ""},
]


class FakeNetAlertX:
    """The API, by path. Tests change its data, or set fail = {path: status} / bad_token."""

    def __init__(self) -> None:
        self.devices = copy.deepcopy(DEVICES)
        self.events = copy.deepcopy(EVENTS)
        self.settings: dict[str, Any] = {"VERSION": "v26.12.0", "SYNC_node_name": NODE}
        self.fail: dict[str, int] = {}
        self.unsuccessful: set[str] = set()
        self.calls: list[tuple[str, str, Any]] = []
        self.token = TOKEN  # the token NetAlertX takes

    def answer(self, method: str, path: str, query: Any, body: Any, token: str | None) -> tuple[int, Any]:
        self.calls.append((method, path, body))
        if token != f"Bearer {self.token}":
            return 403, {"success": False, "error": "Forbidden", "message": "ERROR: Not authorized"}
        for prefix, status in self.fail.items():
            if path.startswith(prefix):
                return status, {"success": False, "error": "Boom"}
        for prefix in self.unsuccessful:
            if path.startswith(prefix):
                return 200, {"success": False, "message": "Refused"}
        if path == "/auth":
            return 200, {"success": True, "message": "Authentication check successful"}
        if path.startswith("/settings/"):
            return 200, {"success": True, "value": self.settings.get(path.split("/", 2)[2], "")}
        if path == "/devices/by-status":
            limit, offset = int(query.get("limit", 1000)), int(query.get("offset", 0))
            return 200, self.devices[offset : offset + limit]
        if path == "/events/recent":
            return 200, {"success": True, "count": len(self.events), "events": self.events}
        if path == "/health":
            return 200, {"success": True, "cpu_temp": 30, "db_size_mb": 12.5}
        m = re.fullmatch(r"/device/([0-9a-f:]+)/update-column", path)
        if m and method == "POST":
            dev = next((d for d in self.devices if d["devMac"] == m.group(1)), None)
            if dev is None:
                return 200, {"success": False, "error": "Device not found"}
            dev[body["columnName"]] = body["columnValue"]
            return 200, {"success": True}
        if path == "/nettools/wakeonlan":
            return 200, {"success": True, "output": f"Sent magic packet to {body['devMac']}"}
        if path == "/nettools/trigger-scan":
            return 200, {"success": True, "message": f"Scan {body['type']} queued"}
        return 404, {"success": False, "error": "Not found"}  # pragma: no cover


@pytest.fixture
def netalertx(aioclient_mock: AiohttpClientMocker) -> FakeNetAlertX:
    """The made-up NetAlertX, answering every API call."""
    fake = FakeNetAlertX()

    async def answer(method: str, url: Any, data: Any) -> AiohttpClientMockResponse:
        headers = aioclient_mock.mock_calls[-1][3] or {}
        status, body = fake.answer(method.upper(), url.path, url.query, data, headers.get("Authorization"))
        return AiohttpClientMockResponse(method, url, status=status, json=body)

    pattern = re.compile(r"^http://netalertx\.test:20212/")
    aioclient_mock.get(pattern, side_effect=answer)
    aioclient_mock.post(pattern, side_effect=answer)
    return fake


@pytest.fixture(autouse=True)
def clock(freezer: Any) -> None:
    """Now is NOW, in UTC as NetAlertX writes its dates."""
    freezer.move_to(f"{NOW}+00:00")


@pytest.fixture(autouse=True)
def auto_enable_custom_integrations(enable_custom_integrations: Any) -> None:
    """Lets Home Assistant load the integration from custom_components."""
    return


@pytest.fixture
def config_entry() -> MockConfigEntry:
    """A NetAlertX set up with its token."""
    return MockConfigEntry(
        domain=DOMAIN,
        title="NetAlertX (netalertx.test)",
        data={CONF_URL: URL, CONF_API_TOKEN: TOKEN},
        unique_id=NODE,
    )


@pytest.fixture
async def setup_integration(hass: HomeAssistant, netalertx: FakeNetAlertX, config_entry: MockConfigEntry) -> MockConfigEntry:
    """The NetAlertX, set up and loaded."""
    config_entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(config_entry.entry_id)
    await hass.async_block_till_done()
    return config_entry
