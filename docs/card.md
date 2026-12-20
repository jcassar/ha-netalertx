<!-- Copyright (c) 2026 Cassar & Son Industries L.L.C. SPDX-License-Identifier: GPL-3.0-or-later -->
# The NetAlertX card

The card comes with the integration and loads in every dashboard by itself: there is no resource to add. Edit a
dashboard, **Add card**, and pick **NetAlertX** (search for "NetAlertX"). Its visual editor sets everything.

## What it shows

- **The counts**: all devices, online, offline (down included), new, down, and favorites and archived when there
  are any. Tap one to list just those devices; *All* lists every device but the archived ones.
- **The search box**: every word you type must appear somewhere in the device's name, IP, MAC, vendor, host name,
  type, owner, location or group. `printer 192.168` finds the printers on that network.
- **The device list**: a colored dot for the status (green online, red down, blue sleeping, gray offline), the
  name with a **NEW** or **DOWN** badge and a star for favorites, then the columns you chose. Tap a column's
  header (status, name, IP, last seen) to sort by it, again to reverse. New devices are highlighted.
- **The recent events**: connected, disconnected, new device, device down, IP changed, newest first, from the
  window set in the integration's options (24 hours unless changed).
- **The header**: for admins a **Scan now** button (an ARP scan), and for everyone a button that opens
  NetAlertX.

Tap a device, or an event, for its details: status, IP (and whether it is static), MAC, host name, vendor, type,
owner, location, group, first and last seen, whether NetAlertX watches it for "down", comments, and its own
recent events. Admins get **Acknowledge** (new devices), **Wake-on-LAN** and **Archive** / **Unarchive**; under
the *New* count, **Acknowledge all**. **Open in NetAlertX** opens the device's page in NetAlertX's web UI.

The card updates by itself after each reading (every minute unless changed in the options).

## Options

| Option | Default | What it does |
| --- | --- | --- |
| `title` | `NetAlertX` | The card's title; empty for none. |
| `entry` | the first | Which NetAlertX, when several are set up (the editor shows a list then). |
| `filter` | `all` | The list shown first: `all`, `online`, `offline`, `new`, `down`, `favorites`, `archived`. |
| `sort` | `status` | `status` (new first, then online, down, sleeping, offline), `name`, `ip`, `last_seen`. |
| `columns` | `ip, vendor, last_seen` | Any of `ip`, `mac`, `vendor`, `type`, `owner`, `location`, `first_seen`, `last_seen`. |
| `show_totals` | `true` | The counts. |
| `show_search` | `true` | The search box. |
| `show_devices` | `true` | The device list. |
| `show_events` | `true` | The recent events. |
| `max_events` | `10` | How many recent events, 1 to 100. |
| `list_height` | `420` | The list's height in pixels before it scrolls, 120 to 3000. |

YAML works as well:

```yaml
type: custom:netalertx-card
title: Network
filter: new
columns: [ip, mac, vendor, first_seen]
max_events: 5
```

A small card with just the new devices, for a phone:

```yaml
type: custom:netalertx-card
title: New on the network
filter: new
show_totals: false
show_events: false
columns: [ip, first_seen]
list_height: 240
```

## The NetAlertX icon

The integration's mark, in one color, is the icon `netalertx:logo`. Give a NetAlertX dashboard that icon in
Settings → Dashboards → the dashboard → **Icon**, and the sidebar shows the same mark as the integration. It works
in any icon field (a card, a button, an entity) and is listed in the icon picker.

## Updates

The card's file is served by Home Assistant without caching: after an update from the Marketplace, refresh the
browser (or the app) to get the new card.

[← Back to the README](../README.md)
