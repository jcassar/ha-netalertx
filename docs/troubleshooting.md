<!-- Copyright (c) 2026 Cassar & Son Industries L.L.C. SPDX-License-Identifier: GPL-3.0-or-later -->
# Troubleshooting

**"NetAlertX did not answer at that address."** The API is on port 20212, the web UI on 20211: the URL needs
the API's port. Open `http://<host>:20212/docs` in a browser to check it answers. With the Home Assistant add-on,
the port must be exposed in the add-on's network settings.

**"NetAlertX refused the API token."** Copy it again from Settings → Core → General → API token, whole. If it was
changed in NetAlertX, Home Assistant asks for the new one (a repair notice, or the integration's
**Reconfigure**).

**Every device is "New".** NetAlertX marks each device new until it is acknowledged. Look through them, then
**Acknowledge all** under the card's *New* count (or `netalertx.acknowledge_all`).

**Down is always 0.** A device counts as down only when NetAlertX watches it for that: the device's *Alert down*
setting in NetAlertX. Turn it on for the devices that matter (cameras, the NAS, the router).

**The card is missing from the card picker, or is the old version.** Refresh the browser, or in the app pull down
to refresh. The card loads with the integration: it needs no dashboard resource.

**The card says "No NetAlertX is set up".** The integration is not added, or it failed to load: look at
Settings → Devices & services → NetAlertX.

**"Open in NetAlertX" doesn't open.** The links use the API's host on port 20211. If that host is a name your
browser can't resolve (`homeassistant.local` from a PC without mDNS), set the integration's **Configure** →
**Web UI URL** to the IP, such as `http://192.0.2.10:20211`.

**The actions' buttons are missing.** They show only to Home Assistant admins.

**Debug logs:** the integration's menu → **Enable debug logging**, reproduce the problem, then disable it to get
the log. **Download diagnostics** leaves out the token, the addresses, the names and the MACs.

[← Back to the README](../README.md)
