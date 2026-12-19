"""The NetAlertX API client: the Flask API NetAlertX serves on port 20212, with the API token as a bearer token.

Every answer is JSON. Most carry "success": a false one is an error even with a 200 status. A wrong token gets 401 or
403.

Copyright (c) 2026 Cassar & Son Industries L.L.C.
SPDX-License-Identifier: GPL-3.0-or-later
"""

from __future__ import annotations

import asyncio
from typing import Any
from urllib.parse import urlsplit, urlunsplit

import aiohttp

from .const import API_PORT, DEVICES_PAGE, SCAN_TYPES, TIMEOUT, UI_PORT


class NetAlertXError(Exception):
    """NetAlertX answered with an error, or not as its API does."""


class NetAlertXConnectionError(NetAlertXError):
    """NetAlertX did not answer."""


class NetAlertXAuthError(NetAlertXError):
    """NetAlertX refused the API token."""


def normalize_url(url: str) -> str:
    """The API's base address: http:// when no scheme is given, no trailing slash."""
    url = (url or "").strip()
    if url and "://" not in url:
        url = f"http://{url}"
    return url.rstrip("/")


def default_ui_url(api_url: str) -> str:
    """The web UI's address, guessed from the API's: same host on port 20211 when the API is on 20212, else the same
    address (a reverse proxy serving both)."""
    parts = urlsplit(api_url)
    if parts.port == API_PORT and parts.hostname:
        host = f"[{parts.hostname}]" if ":" in parts.hostname else parts.hostname
        return urlunsplit((parts.scheme, f"{host}:{UI_PORT}", "", "", ""))
    return api_url


def valid_mac(mac: str) -> bool:
    """aa:bb:cc:dd:ee:ff (or with dashes)."""
    parts = str(mac).replace("-", ":").split(":")
    return len(parts) == 6 and all(len(p) == 2 and all(c in "0123456789abcdefABCDEF" for c in p) for p in parts)


class NetAlertXClient:
    """Calls the API of one NetAlertX."""

    def __init__(self, session: aiohttp.ClientSession, url: str, token: str) -> None:
        self._session = session
        self.url = normalize_url(url)
        self._token = token.strip()

    async def _request(
        self, method: str, path: str, *, params: dict[str, Any] | None = None, json: dict[str, Any] | None = None
    ) -> Any:
        try:
            async with asyncio.timeout(TIMEOUT.total_seconds()):
                resp = await self._session.request(
                    method,
                    f"{self.url}{path}",
                    params=params,
                    json=json,
                    headers={"Authorization": f"Bearer {self._token}", "Accept": "application/json"},
                )
                if resp.status in (401, 403):
                    raise NetAlertXAuthError(f"HTTP {resp.status}")
                try:
                    body = await resp.json(content_type=None)
                except ValueError as err:
                    raise NetAlertXError(f"Not JSON (HTTP {resp.status})") from err
        except (TimeoutError, aiohttp.ClientError) as err:
            raise NetAlertXConnectionError(str(err) or type(err).__name__) from err
        if resp.status >= 400:
            raise NetAlertXError(_message(body) or f"HTTP {resp.status}")
        if isinstance(body, dict) and body.get("success") is False:
            raise NetAlertXError(_message(body) or "NetAlertX reported a failure")
        return body

    async def async_check(self) -> None:
        """Checks the token (GET /auth)."""
        await self._request("GET", "/auth")

    async def async_setting(self, key: str) -> Any:
        """A setting's value, such as VERSION or SYNC_node_name; None when not set."""
        body = await self._request("GET", f"/settings/{key}")
        return body.get("value") if isinstance(body, dict) else None

    async def async_devices(self) -> list[dict[str, Any]]:
        """Every device, archived ones included, a page at a time."""
        devices: list[dict[str, Any]] = []
        offset = 0
        while True:
            body = await self._request(
                "GET", "/devices/by-status", params={"status": "all", "limit": DEVICES_PAGE, "offset": offset}
            )
            page = body.get("devices", []) if isinstance(body, dict) else body
            if not isinstance(page, list):
                raise NetAlertXError("The device list is not a list")
            devices.extend(d for d in page if isinstance(d, dict))
            if len(page) < DEVICES_PAGE:
                return devices
            offset += DEVICES_PAGE

    async def async_events(self, hours: int, limit: int) -> list[dict[str, Any]]:
        """The latest events of the last hours, the newest first, at most limit (NetAlertX 26.12 ignores its own limit
        parameter, so the list is cut here too)."""
        body = await self._request("GET", "/events/recent", params={"hours": hours, "limit": limit})
        events = body.get("events", []) if isinstance(body, dict) else []
        return [e for e in events if isinstance(e, dict)][:limit]

    async def async_health(self) -> dict[str, Any]:
        """The host's health (CPU temperature, memory, database size ...)."""
        body = await self._request("GET", "/health")
        return {k: v for k, v in body.items() if k != "success"} if isinstance(body, dict) else {}

    async def async_update_column(self, mac: str, column: str, value: Any) -> None:
        """Sets one field of a device (devIsNew, devIsArchived, devFavorite ...)."""
        await self._request("POST", f"/device/{mac}/update-column", json={"columnName": column, "columnValue": value})

    async def async_wake_on_lan(self, mac: str) -> str | None:
        """Sends a Wake-on-LAN packet from NetAlertX's host; its output."""
        body = await self._request("POST", "/nettools/wakeonlan", json={"devMac": mac})
        return body.get("output") if isinstance(body, dict) else None

    async def async_trigger_scan(self, scan_type: str = "arpscan") -> None:
        """Runs a scan plugin now (arpscan, nmapdev ... in either case)."""
        if scan_type.lower() not in SCAN_TYPES:
            raise NetAlertXError(f"Unknown scan type {scan_type}")
        await self._request("POST", "/nettools/trigger-scan", json={"type": scan_type.upper()})


def _message(body: Any) -> str | None:
    if isinstance(body, dict):
        for key in ("error", "message"):
            if body.get(key):
                return str(body[key])
    return None
