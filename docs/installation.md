<!-- Copyright (c) 2026 Cassar & Son Industries L.L.C. SPDX-License-Identifier: GPL-3.0-or-later -->
# Installation and setup

You need Home Assistant 2026.2 or newer, and NetAlertX 26 or newer, with its API (port 20212 by default).
NetAlertX may run in Docker anywhere on your network, or as a Home Assistant add-on.

## 1. Install the integration

### From the Marketplace

[![Open this repository in the Marketplace of your Home Assistant.](https://my.home-assistant.io/badges/marketplace_repository.svg)](https://my.home-assistant.io/redirect/marketplace_repository/?owner=jcassar&repository=ha-netalertx&category=integration)

Or by hand: open **Marketplace**, choose **Add from link**, and enter `https://github.com/jcassar/ha-netalertx`.
Then open **NetAlertX** and select **Install**, and restart Home Assistant.

### By hand

Copy `custom_components/netalertx` into your Home Assistant's `config/custom_components/` folder, and restart
Home Assistant.

## 2. Copy the API token

NetAlertX makes an API token when it is installed. In NetAlertX's web UI (port 20211): **Settings → Core →
General → API token** (`API_TOKEN`). Copy it.

Check that the API answers: `http://<host>:20212/docs` shows NetAlertX's API documentation.

## 3. Add the integration

Settings → Devices & services → **Add integration** → **NetAlertX**:

- **API URL**: NetAlertX's API with its port, such as `http://homeassistant.local:20212` or
  `http://192.0.2.10:20212`. Not the web UI's port (20211).
- **API token**: the token you copied.

## 4. Options

The integration's **Configure** button:

- **Web UI URL**: where the card's *Open in NetAlertX* links go. Empty: the API's host on port 20211. Set it when
  NetAlertX is behind a reverse proxy, or when the API URL uses a name your browsers can't resolve (for example
  `homeassistant.local` from a PC without mDNS): then give the IP, such as `http://192.0.2.10:20211`.
- **Reading interval**: how often Home Assistant reads NetAlertX, 60 seconds unless changed.
- **Recent events window**: how many hours back the card's events go, 24 unless changed.

Changing the address or the token later: the integration's menu, **Reconfigure**. If the token is changed in
NetAlertX, Home Assistant asks for the new one by itself.

## 5. Add the card

Edit a dashboard → **Add card** → **NetAlertX**. See [the card](card.md).

## Removing it

Settings → Devices & services → NetAlertX → the menu → **Delete**. Then uninstall it from the Marketplace.

[← Back to the README](../README.md)
