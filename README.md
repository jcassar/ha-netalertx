<!-- Copyright (c) 2026 Cassar & Son Industries L.L.C. SPDX-License-Identifier: GPL-3.0-or-later -->
<picture>
  <source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/jcassar/ha-netalertx/main/images/logo_wordmark_dark.png">
  <img alt="NetAlertX for Home Assistant" src="https://raw.githubusercontent.com/jcassar/ha-netalertx/main/images/logo_wordmark.png">
</picture>

# The devices on your network, in Home Assistant 🛰️

NetAlertX already watches your network: what is on it, what just joined, what went away. This brings it into
Home Assistant: a dashboard card with every device, the counts, new and down devices and the recent events;
sensors for automations; an event when a new device shows up; and actions to acknowledge it, wake a computer or
scan now.

Talks straight to your own NetAlertX, with its API token. No cloud, no YAML.

[![Latest release](https://img.shields.io/github/release/jcassar/ha-netalertx.svg)](https://github.com/jcassar/ha-netalertx/releases)
[![Validate](https://github.com/jcassar/ha-netalertx/actions/workflows/validate.yaml/badge.svg)](https://github.com/jcassar/ha-netalertx/actions/workflows/validate.yaml)
[![Tests](https://github.com/jcassar/ha-netalertx/actions/workflows/tests.yaml/badge.svg)](https://github.com/jcassar/ha-netalertx/actions/workflows/tests.yaml)
[![Home Assistant 2026.2 or newer](https://img.shields.io/badge/Home%20Assistant-2026.2%2B-41bdf5.svg)](https://github.com/jcassar/ha-netalertx/blob/main/docs/installation.md)
[![NetAlertX 26 or newer](https://img.shields.io/badge/NetAlertX-26%2B-2b6cb0.svg)](https://github.com/netalertx/NetAlertX)
[![License: GPL-3.0](https://img.shields.io/badge/license-GPL--3.0-blue.svg)](https://github.com/jcassar/ha-netalertx/blob/main/LICENSE)

<p align="center">
  <img width="600" alt="The NetAlertX card in Home Assistant: counts of all, online, offline, new, down and favorite devices; a search box; a list of devices with their status, name, IP address, vendor and last seen, the two new ones highlighted and a camera marked down; and the recent events." src="https://raw.githubusercontent.com/jcassar/ha-netalertx/main/images/screenshot_card.jpg">
</p>
<p align="center"><sub>The NetAlertX card. Every name and address here is made up.</sub></p>

## Sound familiar?

- Something new joined the Wi-Fi last night, and you found out a week later.
- The security camera dropped off the network, and nobody noticed until it was needed.
- NetAlertX knows all this, but it lives in its own tab that nobody opens.

## What you get

**📋 A card with your whole network.** The *NetAlertX* card shows how many devices there are, online, offline,
new and down; tap a count to list just those. Search by name, IP, MAC or vendor; sort by status, name, IP or
last seen. New devices are highlighted and listed first, down ones marked in red. The recent events
(connected, disconnected, new device, device down, IP changed) sit below. It comes with the integration, and its
visual editor sets everything: no YAML, nothing to add by hand. Give its dashboard the icon `netalertx:logo` and
the sidebar shows the integration's mark.
[The card](https://github.com/jcassar/ha-netalertx/blob/main/docs/card.md)

<p align="center">
  <img width="520" alt="A device's details in the card, in a dark theme: status Down, IP and MAC address, host name, vendor, location, first and last seen, its recent events, and the buttons Wake-on-LAN, Archive and Open in NetAlertX." src="https://raw.githubusercontent.com/jcassar/ha-netalertx/main/images/screenshot_details_dark.jpg">
</p>

**🔎 Tap a device for everything about it.** Addresses, host name, vendor, type, owner, location, first and last
seen, and its own recent events. Admins get the actions: **Acknowledge** a new device, **Wake-on-LAN**,
**Archive**; everyone gets **Open in NetAlertX**.

**🔔 An event when a new device joins.** `netalertx_new_device` fires when NetAlertX finds a device it had never
seen, and `netalertx_device_down` when a device you watch goes away, with its name, IP, MAC and vendor. Get a
phone notification, or flash a light.
[Automations](https://github.com/jcassar/ha-netalertx/blob/main/docs/actions.md#events)

**📈 Sensors.** Devices, online, offline, down and new devices (the last three list their devices in an
attribute), favorites, archived, and the last event.
[Devices and entities](https://github.com/jcassar/ha-netalertx/blob/main/docs/entities.md)

**⚙️ Actions.** Acknowledge one or all new devices, archive a device, send Wake-on-LAN, or run a scan now. They
are for Home Assistant admins only.
[Actions](https://github.com/jcassar/ha-netalertx/blob/main/docs/actions.md)

## Safe to try

- **Free and open source.** GPL-3.0 licensed, like NetAlertX itself. No account with anyone, nothing sent
  anywhere but your NetAlertX.
- **Admins only for changes.** Anyone can look at the card; only Home Assistant admins can acknowledge, archive,
  wake or scan.
- **Private.** The API token never leaves Home Assistant, and the diagnostics download leaves out the token, the
  addresses, the names and the MACs.
- **Easy to remove.** Delete the integration, and its device and entities go with it.

> **This is not part of the Home Assistant project, and it is not made by the NetAlertX team.** It is a community
> project, not made, endorsed or supported by either, and it comes as-is, without warranty. The NetAlertX name is
> used only to say which application this works with.

## Get it

You need Home Assistant 2026.2 or newer, and NetAlertX 26 or newer (its API on port 20212). NetAlertX can run
anywhere on your network, or as a Home Assistant add-on.

[![Open this repository in the Marketplace of your Home Assistant.](https://my.home-assistant.io/badges/marketplace_repository.svg)](https://my.home-assistant.io/redirect/marketplace_repository/?owner=jcassar&repository=ha-netalertx&category=integration)

1. **Copy NetAlertX's API token**: in NetAlertX, **Settings → Core → General → API token**.
2. **Install** NetAlertX from the Marketplace of your Home Assistant, and restart Home Assistant.
3. **Add the integration**: Settings → Devices & services → Add integration → **NetAlertX**. Enter the API's
   address, for example `http://homeassistant.local:20212`, and paste the token.

Done. Then add the **NetAlertX** card to a dashboard. The integration's **Configure** button sets the web UI's
address for the card's links, how often NetAlertX is read, and how far back the events go.
[Installation and setup, step by step](https://github.com/jcassar/ha-netalertx/blob/main/docs/installation.md)

## More

- **Something not working?** The [troubleshooting page](https://github.com/jcassar/ha-netalertx/blob/main/docs/troubleshooting.md)
  covers the usual suspects; for the rest, [open an issue](https://github.com/jcassar/ha-netalertx/issues).
- **Documentation:** [the card](https://github.com/jcassar/ha-netalertx/blob/main/docs/card.md),
  [entities](https://github.com/jcassar/ha-netalertx/blob/main/docs/entities.md),
  [actions and events](https://github.com/jcassar/ha-netalertx/blob/main/docs/actions.md),
  [installation](https://github.com/jcassar/ha-netalertx/blob/main/docs/installation.md),
  [troubleshooting](https://github.com/jcassar/ha-netalertx/blob/main/docs/troubleshooting.md).
- **Contributing:** start with the [development guide](https://github.com/jcassar/ha-netalertx/blob/main/docs/development.md).
- **License:** Copyright (C) JP Cassar, Cassar & Son Industries L.L.C. This program is free software: you can
  redistribute it and/or modify it under the terms of the
  [GNU General Public License](https://github.com/jcassar/ha-netalertx/blob/main/LICENSE) as published by the Free
  Software Foundation, either version 3 of the License, or (at your option) any later version. It is distributed
  in the hope that it will be useful, but WITHOUT ANY WARRANTY.
