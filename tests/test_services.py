"""The actions: acknowledge, acknowledge all, archive, Wake-on-LAN, scan now.

Copyright (c) 2026 Cassar & Son Industries L.L.C.
SPDX-License-Identifier: GPL-3.0-or-later
"""

from __future__ import annotations

import pytest
import voluptuous as vol

from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError, ServiceValidationError
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.netalertx.const import DOMAIN

from .conftest import FakeNetAlertX


def _dev(fake: FakeNetAlertX, mac: str) -> dict:
    return next(d for d in fake.devices if d["devMac"] == mac)


async def test_acknowledge(hass: HomeAssistant, setup_integration: MockConfigEntry, netalertx: FakeNetAlertX) -> None:
    result = await hass.services.async_call(
        DOMAIN, "acknowledge", {"mac": "AA-00-00-00-00-02"}, blocking=True, return_response=True
    )
    assert result == {"acknowledged": 1}
    assert _dev(netalertx, "aa:00:00:00:00:02")["devIsNew"] == 0
    await hass.async_block_till_done()
    assert hass.states.get("sensor.netalertx_netalertx_test_new_devices").state == "1"


async def test_acknowledge_all(hass: HomeAssistant, setup_integration: MockConfigEntry, netalertx: FakeNetAlertX) -> None:
    result = await hass.services.async_call(
        DOMAIN, "acknowledge_all", {"config_entry_id": setup_integration.entry_id}, blocking=True, return_response=True
    )
    assert result == {"acknowledged": 2}
    await hass.async_block_till_done()
    result = await hass.services.async_call(DOMAIN, "acknowledge_all", {}, blocking=True, return_response=True)
    assert result == {"acknowledged": 0}


async def test_archive(hass: HomeAssistant, setup_integration: MockConfigEntry, netalertx: FakeNetAlertX) -> None:
    await hass.services.async_call(DOMAIN, "archive", {"mac": ["aa:00:00:00:00:03"]}, blocking=True)
    assert _dev(netalertx, "aa:00:00:00:00:03")["devIsArchived"] == 1
    await hass.services.async_call(DOMAIN, "archive", {"mac": "aa:00:00:00:00:03", "archived": False}, blocking=True)
    assert _dev(netalertx, "aa:00:00:00:00:03")["devIsArchived"] == 0


async def test_wake_on_lan_and_scan(hass: HomeAssistant, setup_integration: MockConfigEntry, netalertx: FakeNetAlertX) -> None:
    result = await hass.services.async_call(
        DOMAIN, "wake_on_lan", {"mac": "aa:00:00:00:00:03"}, blocking=True, return_response=True
    )
    assert result == {"output": "Sent magic packet to aa:00:00:00:00:03"}
    await hass.services.async_call(DOMAIN, "trigger_scan", {"scan_type": "NMAPDEV"}, blocking=True)  # capitals as NetAlertX writes them
    assert ("POST", "/nettools/trigger-scan", {"type": "NMAPDEV"}) in netalertx.calls


async def test_refusals(hass: HomeAssistant, setup_integration: MockConfigEntry, netalertx: FakeNetAlertX) -> None:
    with pytest.raises(vol.Invalid):
        await hass.services.async_call(DOMAIN, "acknowledge", {"mac": "not-a-mac"}, blocking=True)
    with pytest.raises(vol.Invalid):
        await hass.services.async_call(DOMAIN, "trigger_scan", {"scan_type": "PING"}, blocking=True)
    with pytest.raises(ServiceValidationError):
        await hass.services.async_call(DOMAIN, "trigger_scan", {"config_entry_id": "nope"}, blocking=True)
    netalertx.unsuccessful.add("/device/")
    with pytest.raises(HomeAssistantError, match="Refused"):
        await hass.services.async_call(DOMAIN, "acknowledge", {"mac": "aa:00:00:00:00:02"}, blocking=True)
    netalertx.unsuccessful = {"/nettools"}
    with pytest.raises(HomeAssistantError):
        await hass.services.async_call(DOMAIN, "wake_on_lan", {"mac": "aa:00:00:00:00:02"}, blocking=True)
    with pytest.raises(HomeAssistantError):
        await hass.services.async_call(DOMAIN, "trigger_scan", {}, blocking=True)


async def test_several_entries(hass: HomeAssistant, setup_integration: MockConfigEntry, netalertx: FakeNetAlertX) -> None:
    other = MockConfigEntry(domain=DOMAIN, title="Other", data=dict(setup_integration.data), unique_id="NAX-other")
    other.add_to_hass(hass)
    assert await hass.config_entries.async_setup(other.entry_id)
    with pytest.raises(ServiceValidationError):
        await hass.services.async_call(DOMAIN, "trigger_scan", {}, blocking=True)
    await hass.services.async_call(DOMAIN, "trigger_scan", {"config_entry_id": other.entry_id}, blocking=True)


async def test_admin_only(hass: HomeAssistant, setup_integration: MockConfigEntry, hass_read_only_user) -> None:
    from homeassistant.core import Context  # noqa: PLC0415
    from homeassistant.exceptions import Unauthorized  # noqa: PLC0415

    with pytest.raises(Unauthorized):
        await hass.services.async_call(
            DOMAIN, "trigger_scan", {}, blocking=True, context=Context(user_id=hass_read_only_user.id)
        )
