"""The coordinator: every device and the recent events, read every minute; fires netalertx_new_device and
netalertx_device_down.

Copyright (c) 2026 Cassar & Son Industries L.L.C.
SPDX-License-Identifier: GPL-3.0-or-later
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta
from typing import Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ConfigEntryAuthFailed
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed
from homeassistant.util import dt as dt_util

from .api import NetAlertXAuthError, NetAlertXClient, NetAlertXError
from .const import (
    ATTR_CONFIG_ENTRY_ID,
    CONF_EVENT_HOURS,
    CONF_SCAN_INTERVAL,
    DEFAULT_EVENT_HOURS,
    DEFAULT_SCAN_INTERVAL,
    DEVICES_LISTED,
    DOMAIN,
    EVENT_DEVICE_DOWN,
    EVENT_NEW_DEVICE,
    EVENTS_KEPT,
    LOGGER,
    STATUS_ARCHIVED,
    STATUS_DOWN,
    STATUS_OFFLINE,
    STATUS_ONLINE,
    STATUS_SLEEPING,
)


def parse_time(value: Any) -> datetime | None:
    """A NetAlertX date-time ("2026-12-19 16:31:30"). NetAlertX keeps its dates in UTC."""
    if not isinstance(value, str) or not value.strip():
        return None
    parsed = dt_util.parse_datetime(value.strip().replace(" ", "T", 1))
    if parsed is None:
        return None
    return parsed if parsed.tzinfo else parsed.replace(tzinfo=UTC)


def _flag(value: Any) -> bool:
    try:
        return int(value or 0) == 1
    except (TypeError, ValueError):
        return str(value).lower() in ("true", "yes")


def _text(value: Any) -> str:
    return "" if value is None else str(value).strip()


def _iso(value: datetime | None) -> str | None:
    return value.isoformat() if value else None


@dataclass
class Device:
    """One device NetAlertX knows."""

    mac: str
    name: str
    ip: str
    vendor: str
    fqdn: str
    type: str
    owner: str
    group: str
    location: str
    first_seen: datetime | None
    last_seen: datetime | None
    present: bool  # seen in the last scan
    new: bool  # not yet acknowledged
    archived: bool
    favorite: bool
    alert_down: bool  # watched for "down"
    sleeping: bool
    flapping: bool
    static_ip: bool
    parent: str  # the network node it hangs from (a MAC)
    comments: str

    @property
    def status(self) -> str:
        """online, offline, down, sleeping or archived. "New" is a flag beside it."""
        if self.archived:
            return STATUS_ARCHIVED
        if self.present:
            return STATUS_ONLINE
        if self.sleeping:
            return STATUS_SLEEPING
        if self.alert_down:
            return STATUS_DOWN
        return STATUS_OFFLINE

    def as_dict(self) -> dict[str, Any]:
        """The device as the card, events and attributes show it."""
        return {
            "mac": self.mac,
            "name": self.name,
            "ip": self.ip,
            "vendor": self.vendor,
            "fqdn": self.fqdn,
            "type": self.type,
            "owner": self.owner,
            "group": self.group,
            "location": self.location,
            "first_seen": _iso(self.first_seen),
            "last_seen": _iso(self.last_seen),
            "status": self.status,
            "new": self.new,
            "favorite": self.favorite,
            "alert_down": self.alert_down,
            "flapping": self.flapping,
            "static_ip": self.static_ip,
            "parent": self.parent,
            "comments": self.comments,
        }

    def brief(self) -> dict[str, Any]:
        """Name, IP and MAC, for lists in attributes."""
        return {"name": self.name, "ip": self.ip, "mac": self.mac}


def to_device(raw: dict[str, Any]) -> Device:
    """A device from NetAlertX's JSON."""
    mac = _text(raw.get("devMac")).lower()
    name = _text(raw.get("devName"))
    if not name or name.lower() in ("(unknown)", "(name not found)"):
        name = _text(raw.get("devFQDN")).rstrip(".") or mac
    return Device(
        mac=mac,
        name=name,
        ip=_text(raw.get("devLastIP")) or _text(raw.get("devPrimaryIPv4")),
        vendor=_text(raw.get("devVendor")),
        fqdn=_text(raw.get("devFQDN")).rstrip("."),
        type=_text(raw.get("devType")),
        owner=_text(raw.get("devOwner")),
        group=_text(raw.get("devGroup")),
        location=_text(raw.get("devLocation")),
        first_seen=parse_time(raw.get("devFirstConnection")),
        last_seen=parse_time(raw.get("devLastConnection")),
        present=_flag(raw.get("devPresentLastScan")),
        new=_flag(raw.get("devIsNew")),
        archived=_flag(raw.get("devIsArchived")),
        favorite=_flag(raw.get("devFavorite")),
        alert_down=_flag(raw.get("devAlertDown")),
        sleeping=_flag(raw.get("devIsSleeping")),
        flapping=_flag(raw.get("devFlapping")),
        static_ip=_flag(raw.get("devStaticIP")),
        parent=_text(raw.get("devParentMAC")).lower(),
        comments=_text(raw.get("devComments")),
    )


@dataclass
class Event:
    """One event: Connected, Disconnected, New Device, Device Down, IP Changed ..."""

    time: datetime | None
    type: str
    mac: str
    ip: str
    info: str

    def as_dict(self, name: str | None = None) -> dict[str, Any]:
        """The event as the card shows it, with its device's name."""
        return {"time": _iso(self.time), "type": self.type, "mac": self.mac, "ip": self.ip, "info": self.info, "name": name}


def to_event(raw: dict[str, Any]) -> Event:
    """An event from NetAlertX's JSON (eveIp or eveIP, eveMac or eveMAC, by version)."""
    return Event(
        time=parse_time(raw.get("eveDateTime")),
        type=_text(raw.get("eveEventType")),
        mac=_text(raw.get("eveMac") or raw.get("eveMAC")).lower(),
        ip=_text(raw.get("eveIp") or raw.get("eveIP")),
        info=_text(raw.get("eveAdditionalInfo")),
    )


@dataclass
class NetAlertXData:
    """What the coordinator read."""

    devices: list[Device] = field(default_factory=list)
    events: list[Event] = field(default_factory=list)
    updated: datetime | None = None

    def device(self, mac: str) -> Device | None:
        """A device by its MAC."""
        mac = mac.lower().replace("-", ":")
        return next((d for d in self.devices if d.mac == mac), None)

    def with_status(self, status: str) -> list[Device]:
        """The devices with that status."""
        return [d for d in self.devices if d.status == status]

    @property
    def totals(self) -> dict[str, int]:
        """The counts NetAlertX's own UI shows: archived devices only in their own count."""
        kept = [d for d in self.devices if not d.archived]
        return {
            "all": len(kept),
            "online": sum(d.status == STATUS_ONLINE for d in kept),
            "offline": sum(d.status != STATUS_ONLINE for d in kept),
            "down": sum(d.status == STATUS_DOWN for d in kept),
            "new": sum(d.new for d in kept),
            "favorites": sum(d.favorite for d in kept),
            "archived": len(self.devices) - len(kept),
        }

    def as_dict(self) -> dict[str, Any]:
        """Everything the card shows."""
        names = {d.mac: d.name for d in self.devices}
        return {
            "updated": _iso(self.updated),
            "totals": self.totals,
            "devices": [d.as_dict() for d in self.devices],
            "events": [e.as_dict(names.get(e.mac)) for e in self.events],
        }


@dataclass
class NetAlertXRuntime:
    """What one config entry keeps."""

    client: NetAlertXClient
    coordinator: NetAlertXCoordinator
    ui_url: str
    version: str | None = None
    node: str | None = None


type NetAlertXConfigEntry = ConfigEntry[NetAlertXRuntime]


class NetAlertXCoordinator(DataUpdateCoordinator[NetAlertXData]):
    """Reads every device and the recent events."""

    config_entry: NetAlertXConfigEntry

    def __init__(self, hass: HomeAssistant, entry: NetAlertXConfigEntry, client: NetAlertXClient) -> None:
        interval = int(entry.options.get(CONF_SCAN_INTERVAL, DEFAULT_SCAN_INTERVAL))
        super().__init__(
            hass, LOGGER, config_entry=entry, name=DOMAIN, update_interval=timedelta(seconds=interval)
        )
        self.client = client
        self.event_hours = int(entry.options.get(CONF_EVENT_HOURS, DEFAULT_EVENT_HOURS))
        self._known: set[str] | None = None  # every MAC seen; None before the first reading
        self._down: set[str] = set()

    async def _async_update_data(self) -> NetAlertXData:
        try:
            devices = [to_device(raw) for raw in await self.client.async_devices()]
            events = [to_event(raw) for raw in await self.client.async_events(self.event_hours, EVENTS_KEPT)]
        except NetAlertXAuthError as err:
            raise ConfigEntryAuthFailed(translation_domain=DOMAIN, translation_key="auth_failed") from err
        except NetAlertXError as err:
            raise UpdateFailed(
                translation_domain=DOMAIN, translation_key="update_failed", translation_placeholders={"error": str(err)}
            ) from err
        devices = [d for d in devices if d.mac]
        devices.sort(key=lambda d: (d.name.casefold(), d.mac))
        data = NetAlertXData(devices=devices, events=events, updated=dt_util.utcnow())
        self._fire_events(data)
        return data

    def _fire_events(self, data: NetAlertXData) -> None:
        """netalertx_new_device for each MAC never seen before (not on the first reading), netalertx_device_down for
        each device that went down since the last one."""
        macs = {d.mac for d in data.devices}
        down = {d.mac for d in data.with_status(STATUS_DOWN)}
        entry_id = self.config_entry.entry_id
        if self._known is not None:
            for mac in sorted(macs - self._known)[:DEVICES_LISTED]:
                device = data.device(mac)
                if device is not None:
                    self.hass.bus.async_fire(EVENT_NEW_DEVICE, {ATTR_CONFIG_ENTRY_ID: entry_id, **device.as_dict()})
            for mac in sorted(down - self._down)[:DEVICES_LISTED]:
                device = data.device(mac)
                if device is not None:
                    self.hass.bus.async_fire(EVENT_DEVICE_DOWN, {ATTR_CONFIG_ENTRY_ID: entry_id, **device.as_dict()})
        self._known = macs | (self._known or set())
        self._down = down
