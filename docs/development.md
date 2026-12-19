<!-- Copyright (c) 2026 Cassar & Son Industries L.L.C. SPDX-License-Identifier: GPL-3.0-or-later -->
# Development

```bash
python -m venv .venv
.venv/bin/pip install -r requirements_test.txt
.venv/bin/pytest --cov
```

The tests use `pytest-homeassistant-custom-component` against a made-up NetAlertX: `tests/conftest.py` answers
its API (`FakeNetAlertX`). `tests/js/card.test.mjs` runs the card's logic, rendering and editor in Node; pytest
runs it when Node is installed. Nothing in them is real.

GitHub Actions runs the tests on every push, on the oldest Home Assistant this integration supports and on the
newest, with `hassfest` and the HACS validation.

`tools/demo.html` shows the card on made-up data outside Home Assistant (serve the repository with
`python -m http.server 8797` and open `/tools/demo.html`; `?theme=dark`, `?detail=10`, `?filter=new`). The
README's screenshots come from it. `tools/gen_logo.py` draws the icon and the banners.

## How it works

- `api.py` calls NetAlertX's API (port 20212, `/openapi.json`) with the token as a bearer token. A `"success":
  false` answer is an error even with HTTP 200; 401 and 403 mean a wrong token.
- `coordinator.py` reads every device (`/devices/by-status?status=all`, a page of 1000 at a time) and the recent
  events (`/events/recent`, cut to 100: NetAlertX 26.12 ignores its own limit). NetAlertX keeps its dates in
  UTC. A device's status comes from its flags (`devPresentLastScan`, `devAlertDown`, `devIsSleeping`,
  `devIsArchived`); NetAlertX's own `devStatus` says "New" for every unacknowledged device. New MACs fire
  `netalertx_new_device`, newly down devices `netalertx_device_down`.
- `websocket.py`: `netalertx/entries` for the editor, `netalertx/subscribe` for the card, which gets the whole
  snapshot again after each reading.
- `services.py`: the admin-only actions, through `/device/<mac>/update-column` (`devIsNew`, `devIsArchived`),
  `/nettools/wakeonlan` and `/nettools/trigger-scan`.
- `frontend.py` serves `frontend/netalertx-card.js` without caching and adds it to every dashboard.

[← Back to the README](../README.md)
