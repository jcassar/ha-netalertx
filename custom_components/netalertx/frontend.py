"""The card: serves frontend/netalertx-card.js and loads it in every dashboard (no resource to add by hand).

The file is served with Cache-Control: no-cache and an ETag: browsers ask each time whether it changed (a 304 when
not), so a new version installed from HACS reaches them on their next refresh, without restarting Home Assistant.

Copyright (c) 2026 Cassar & Son Industries L.L.C.
SPDX-License-Identifier: GPL-3.0-or-later
"""

from __future__ import annotations

import hashlib
from http import HTTPStatus
from pathlib import Path

from aiohttp import web

from homeassistant.components.http import HomeAssistantView
from homeassistant.core import HomeAssistant

from .const import CARD_URL, DOMAIN, LOGGER

CARD_FILE = Path(__file__).parent / "frontend" / "netalertx-card.js"


class NetAlertXCardView(HomeAssistantView):
    """/netalertx/netalertx-card.js: the card's file, never kept by browsers without asking (no-cache, ETag)."""

    url = CARD_URL
    name = "netalertx:card"
    requires_auth = False  # loaded by the frontend as a module, like any dashboard resource

    def __init__(self, hass: HomeAssistant) -> None:
        self.hass = hass

    async def get(self, request: web.Request) -> web.Response:
        """The file, or 304 when the browser's copy is the current one."""
        body = await self.hass.async_add_executor_job(CARD_FILE.read_bytes)
        etag = f'"{hashlib.sha256(body).hexdigest()[:20]}"'
        headers = {"Cache-Control": "no-cache", "ETag": etag}
        if request.headers.get("If-None-Match") == etag:
            return web.Response(status=HTTPStatus.NOT_MODIFIED, headers=headers)
        return web.Response(body=body, content_type="text/javascript", charset="utf-8", headers=headers)


async def async_register_frontend(hass: HomeAssistant) -> None:
    """Registers the card's file and adds it to the frontend's extra modules. Does nothing without the web server or
    the frontend."""
    if getattr(hass, "http", None) is None or "frontend" not in hass.config.components:
        LOGGER.debug("No web server or frontend: the card is not registered")
        return
    # Imported here: the frontend is an after_dependency, absent in setups without one.
    from homeassistant.components.frontend import add_extra_js_url  # noqa: PLC0415
    from homeassistant.loader import async_get_integration  # noqa: PLC0415

    version = (await async_get_integration(hass, DOMAIN)).version
    hass.http.register_view(NetAlertXCardView(hass))
    add_extra_js_url(hass, f"{CARD_URL}?v={version}")
