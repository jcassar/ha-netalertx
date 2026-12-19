<!-- Copyright (c) 2026 Cassar & Son Industries L.L.C. SPDX-License-Identifier: GPL-3.0-or-later -->
# Devices and entities

Each NetAlertX set up is one service device, **NetAlertX (host)**, with NetAlertX's version. Its **Visit** link
opens NetAlertX's web UI.

| Entity | What it is |
| --- | --- |
| **Devices** | Every device NetAlertX knows, archived ones left out. |
| **Online** | Devices seen in the last scan. |
| **Offline** | Devices not seen in the last scan, down ones included. Attribute `devices`: name, IP and MAC of each (up to 50). |
| **Down** | Offline devices that NetAlertX watches for "down" (the device's *Alert down* setting). Attribute `devices`. |
| **New devices** | Devices not yet acknowledged. Attribute `devices`. |
| **Favorites** | Devices marked favorite. Disabled at first. |
| **Archived** | Archived devices. Disabled at first. |
| **Last event** | When the latest event happened (diagnostic), with its `type`, device `name`, `ip` and `mac`. |

The counts are the ones NetAlertX's own web UI shows. The `devices` attributes are not recorded in the history.

The integration makes no entity per device: NetAlertX's own MQTT publisher already does that, if you want it.

## How often

Home Assistant reads NetAlertX every 60 seconds (15 to 3600, in the options). NetAlertX scans on its own
schedule; **Scan now** (the card's button, or `netalertx.trigger_scan`) runs one at once.

[← Back to the README](../README.md)
