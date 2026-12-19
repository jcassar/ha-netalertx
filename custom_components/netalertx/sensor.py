"""Sensors: how many devices there are, online, offline, down, new, favorites and archived; the latest event.

The new, down and offline sensors list their devices (up to 50) in a "devices" attribute, not recorded.

Copyright (c) 2026 Cassar & Son Industries L.L.C.
SPDX-License-Identifier: GPL-3.0-or-later
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime
from typing import Any

from homeassistant.components.sensor import SensorDeviceClass, SensorEntity, SensorEntityDescription, SensorStateClass
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .const import DEVICES_LISTED, STATUS_DOWN, STATUS_ONLINE
from .coordinator import Device, NetAlertXConfigEntry, NetAlertXCoordinator, NetAlertXData
from .entity import NetAlertXEntity

UNIT = "devices"


@dataclass(frozen=True, kw_only=True)
class NetAlertXSensorDescription(SensorEntityDescription):
    """A count of devices, and which devices it counts (for the attribute)."""

    total: str | None = None
    listed: Callable[[NetAlertXData], list[Device]] | None = None


SENSORS: tuple[NetAlertXSensorDescription, ...] = (
    NetAlertXSensorDescription(key="all", translation_key="all", total="all"),
    NetAlertXSensorDescription(key="online", translation_key="online", total="online"),
    NetAlertXSensorDescription(
        key="offline",
        translation_key="offline",
        total="offline",
        listed=lambda d: [x for x in d.devices if not x.archived and x.status != STATUS_ONLINE],
    ),
    NetAlertXSensorDescription(
        key="down", translation_key="down", total="down", listed=lambda d: d.with_status(STATUS_DOWN)
    ),
    NetAlertXSensorDescription(
        key="new", translation_key="new", total="new", listed=lambda d: [x for x in d.devices if x.new and not x.archived]
    ),
    NetAlertXSensorDescription(
        key="favorites", translation_key="favorites", total="favorites", entity_registry_enabled_default=False
    ),
    NetAlertXSensorDescription(
        key="archived", translation_key="archived", total="archived", entity_registry_enabled_default=False
    ),
)


async def async_setup_entry(
    hass: HomeAssistant, entry: NetAlertXConfigEntry, async_add_entities: AddConfigEntryEntitiesCallback
) -> None:
    """The counts and the latest event."""
    coordinator = entry.runtime_data.coordinator
    entities: list[SensorEntity] = [NetAlertXCountSensor(coordinator, description) for description in SENSORS]
    entities.append(NetAlertXLastEventSensor(coordinator))
    async_add_entities(entities)


class NetAlertXCountSensor(NetAlertXEntity, SensorEntity):
    """A count of devices."""

    entity_description: NetAlertXSensorDescription
    _attr_state_class = SensorStateClass.MEASUREMENT
    _attr_native_unit_of_measurement = UNIT
    _unrecorded_attributes = frozenset({"devices"})

    def __init__(self, coordinator: NetAlertXCoordinator, description: NetAlertXSensorDescription) -> None:
        super().__init__(coordinator, description.key)
        self.entity_description = description

    @property
    def native_value(self) -> int:
        return self.data.totals[self.entity_description.total or self.entity_description.key]

    @property
    def extra_state_attributes(self) -> dict[str, Any] | None:
        listed = self.entity_description.listed
        if listed is None:
            return None
        return {"devices": [d.brief() for d in listed(self.data)[:DEVICES_LISTED]]}


class NetAlertXLastEventSensor(NetAlertXEntity, SensorEntity):
    """When the latest event happened; what it was and to which device, as attributes."""

    _attr_translation_key = "last_event"
    _attr_device_class = SensorDeviceClass.TIMESTAMP
    _attr_entity_category = EntityCategory.DIAGNOSTIC

    def __init__(self, coordinator: NetAlertXCoordinator) -> None:
        super().__init__(coordinator, "last_event")

    @property
    def native_value(self) -> datetime | None:
        return self.data.events[0].time if self.data.events else None

    @property
    def extra_state_attributes(self) -> dict[str, Any] | None:
        if not self.data.events:
            return None
        event = self.data.events[0]
        device = self.data.device(event.mac) if event.mac else None
        return {"type": event.type, "name": device.name if device else None, "ip": event.ip, "mac": event.mac}
