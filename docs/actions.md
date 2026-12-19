<!-- Copyright (c) 2026 Cassar & Son Industries L.L.C. SPDX-License-Identifier: GPL-3.0-or-later -->
# Actions and events

## Actions

Only Home Assistant admins may run them: they change NetAlertX, or send packets on your network. Each takes an
optional `config_entry_id`, needed only when several NetAlertX are set up. MAC addresses may be written with
colons or dashes, in either case.

| Action | Fields | What it does |
| --- | --- | --- |
| `netalertx.acknowledge` | `mac` (one or a list) | Marks the devices as no longer new. Answers `acknowledged`: how many. |
| `netalertx.acknowledge_all` | | Marks every new device as no longer new. |
| `netalertx.archive` | `mac`, `archived` (default true) | Archives devices (out of the lists and counts), or brings them back. |
| `netalertx.wake_on_lan` | `mac` | Sends a Wake-on-LAN packet from NetAlertX's host. Answers NetAlertX's `output`. |
| `netalertx.trigger_scan` | `scan_type` (default `ARPSCAN`) | Runs a scan now: `ARPSCAN`, `NMAPDEV`, `NMAP`, `INTRNT`, `AVAHISCAN`, `NBTSCAN`. |

```yaml
action: netalertx.wake_on_lan
data:
  mac: "02:00:5e:10:00:12"
```

## Events

| Event | When |
| --- | --- |
| `netalertx_new_device` | A device appears that Home Assistant had never seen from this NetAlertX (not at start-up). |
| `netalertx_device_down` | A device NetAlertX watches for "down" went down. |

Both carry the device: `name`, `ip`, `mac`, `vendor`, `fqdn`, `type`, `owner`, `location`, `first_seen`,
`last_seen`, `status`, `new`, and `config_entry_id`.

A notification when a new device joins:

```yaml
alias: New device on the network
triggers:
  - trigger: event
    event_type: netalertx_new_device
actions:
  - action: notify.notify
    data:
      title: New device on the network
      message: >-
        {{ trigger.event.data.name }} ({{ trigger.event.data.vendor or 'unknown vendor' }})
        at {{ trigger.event.data.ip }}
```

The sensors work too: `sensor.…_down` above 0 for five minutes, for example.

[← Back to the README](../README.md)
