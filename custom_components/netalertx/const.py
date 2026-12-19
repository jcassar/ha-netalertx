"""Constants for the NetAlertX integration.

Copyright (c) 2026 Cassar & Son Industries L.L.C.
SPDX-License-Identifier: GPL-3.0-or-later
"""

from datetime import timedelta
import logging

DOMAIN = "netalertx"
LOGGER = logging.getLogger(__package__)

# NetAlertX serves its web UI on 20211 and its API (Flask, /openapi.json) on 20212.
DEFAULT_URL = "http://homeassistant.local:20212"
API_PORT = 20212
UI_PORT = 20211

ATTR_CONFIG_ENTRY_ID = "config_entry_id"

# Options.
CONF_UI_URL = "ui_url"  # the web UI's address, for the "Open in NetAlertX" links; from the API's when empty
CONF_SCAN_INTERVAL = "scan_interval"  # seconds between readings
CONF_EVENT_HOURS = "event_hours"  # how far back the recent events go

DEFAULT_SCAN_INTERVAL = 60
MIN_SCAN_INTERVAL = 15
MAX_SCAN_INTERVAL = 3600
DEFAULT_EVENT_HOURS = 24
MAX_EVENT_HOURS = 720

EVENTS_KEPT = 100  # the most recent events kept each time (the card shows up to 100)
DEVICES_PAGE = 1000  # NetAlertX's largest page
DEVICES_LISTED = 50  # the most devices a sensor's attributes or an event list

TIMEOUT = timedelta(seconds=20)

# Fired when NetAlertX finds a device it had never seen, and when a device watched for "down" goes away.
EVENT_NEW_DEVICE = "netalertx_new_device"
EVENT_DEVICE_DOWN = "netalertx_device_down"

# A device's status, worked out from its flags (NetAlertX's own devStatus says "New" for every unacknowledged device).
STATUS_ONLINE = "online"
STATUS_OFFLINE = "offline"
STATUS_DOWN = "down"
STATUS_SLEEPING = "sleeping"
STATUS_ARCHIVED = "archived"

# The scan plugins POST /nettools/trigger-scan accepts (NetAlertX writes them in capitals: ARPSCAN ...).
SCAN_TYPES = ["arpscan", "nmapdev", "nmap", "intrnt", "avahiscan", "nbtscan"]

# The card (frontend/netalertx-card.js), loaded in every dashboard.
CARD_URL = "/netalertx/netalertx-card.js"
