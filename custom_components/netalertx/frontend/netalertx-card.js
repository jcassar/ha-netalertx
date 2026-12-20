/* The NetAlertX card of Home Assistant's netalertx integration: the devices on your network, their counts, new and
 * down devices, and the recent events.
 *
 *   type: custom:netalertx-card
 *   entry: ...                 # optional: a config entry ID or title, when there are several NetAlertX
 *   title: NetAlertX           # optional: the card's title; empty for none
 *   filter: all                # optional: the list shown first: all, online, offline, new, down, favorites, archived
 *   sort: status               # optional: status, name, ip, last_seen
 *   columns: [ip, vendor, last_seen]  # optional: ip, mac, vendor, type, owner, location, first_seen, last_seen
 *   show_totals: true          # optional: the counts, a tap on one filters the list
 *   show_search: true          # optional: the search box
 *   show_devices: true         # optional: the device list
 *   show_events: true          # optional: the recent events
 *   max_events: 10             # optional: how many recent events (1 to 100)
 *   list_height: 420           # optional: the device list's height in pixels before it scrolls (120 to 3000)
 *
 * Everything can be set in the card's visual editor (netalertx-card-editor, below); YAML works as well.
 *
 * A tap on a device (or on an event) opens its details: addresses, vendor, first and last seen, its recent events,
 * and for admins the actions: acknowledge a new device, Wake-on-LAN, archive. "Open in NetAlertX" opens the device in
 * NetAlertX's own web UI. The data comes over the websocket (netalertx/subscribe), again after each reading. Plain
 * JavaScript, no build step and no library.
 *
 * Copyright (c) 2026 Cassar & Son Industries L.L.C.
 * SPDX-License-Identifier: GPL-3.0-or-later
 */

const NAX_FILTERS = ["all", "online", "offline", "new", "down", "favorites", "archived"];
const NAX_SORTS = ["status", "name", "ip", "last_seen"];
const NAX_COLUMNS = {
  ip: "IP",
  mac: "MAC",
  vendor: "Vendor",
  type: "Type",
  owner: "Owner",
  location: "Location",
  first_seen: "First seen",
  last_seen: "Last seen",
};
const NAX_DEFAULT_COLUMNS = ["ip", "vendor", "last_seen"];
const NAX_FILTER_LABELS = {
  all: "All",
  online: "Online",
  offline: "Offline",
  new: "New",
  down: "Down",
  favorites: "Favorites",
  archived: "Archived",
};
const NAX_STATUS = {
  online: { label: "Online", color: "var(--success-color, #43a047)", order: 0 },
  down: { label: "Down", color: "var(--error-color, #db4437)", order: 1 },
  sleeping: { label: "Sleeping", color: "var(--info-color, #039be5)", order: 2 },
  offline: { label: "Offline", color: "var(--disabled-color, #9e9e9e)", order: 3 },
  archived: { label: "Archived", color: "var(--disabled-color, #bdbdbd)", order: 4 },
};
const NAX_ICONS = {
  radar: "M19.07,4.93L17.66,6.34C19.1,7.79 20,9.79 20,12A8,8 0 0,1 12,20A8,8 0 0,1 4,12C4,7.92 7.05,4.56 11,4.07V6.09C8.16,6.57 6,9.03 6,12A6,6 0 0,0 12,18A6,6 0 0,0 18,12C18,10.34 17.33,8.84 16.24,7.76L14.83,9.17C15.55,9.9 16,10.9 16,12A4,4 0 0,1 12,16A4,4 0 0,1 8,12C8,10.14 9.28,8.59 11,8.14V10.28C10.4,10.63 10,11.26 10,12A2,2 0 0,0 12,14A2,2 0 0,0 14,12C14,11.26 13.6,10.62 13,10.28V2H12A10,10 0 0,0 2,12A10,10 0 0,0 12,22A10,10 0 0,0 22,12C22,9.24 20.88,6.74 19.07,4.93Z",
  open: "M14,3V5H17.59L7.76,14.83L9.17,16.24L19,6.41V10H21V3M19,19H5V5H12V3H5C3.89,3 3,3.9 3,5V19A2,2 0 0,0 5,21H19A2,2 0 0,0 21,19V12H19V19Z",
  close: "M19,6.41L17.59,5L12,10.59L6.41,5L5,6.41L10.59,12L5,17.59L6.41,19L12,13.41L17.59,19L19,17.59L13.41,12L19,6.41Z",
  up: "M7,15L12,10L17,15H7Z",
  down: "M7,10L12,15L17,10H7Z",
  connected: "M13,20H11V8L5.5,13.5L4.08,12.08L12,4.16L19.92,12.08L18.5,13.5L13,8V20Z",
  disconnected: "M11,4H13V16L18.5,10.5L19.92,11.92L12,19.84L4.08,11.92L5.5,10.5L11,16V4Z",
  new: "M20,4C21.11,4 22,4.89 22,6V18C22,19.11 21.11,20 20,20H4C2.89,20 2,19.11 2,18V6C2,4.89 2.89,4 4,4H20M8.5,15V9H7.25V12.5L4.75,9H3.5V15H4.75V11.5L7.3,15H8.5M13.5,10.26V9H9.5V15H13.5V13.75H11V12.64H13.5V11.38H11V10.26H13.5M20.5,14V9H19.25V13.5H18.13V10H16.88V13.5H15.75V9H14.5V14A1,1 0 0,0 15.5,15H19.5A1,1 0 0,0 20.5,14Z",
  alert: "M11,15H13V17H11V15M11,7H13V13H11V7M12,2C6.47,2 2,6.5 2,12A10,10 0 0,0 12,22A10,10 0 0,0 22,12A10,10 0 0,0 12,2M12,20A8,8 0 0,1 4,12A8,8 0 0,1 12,4A8,8 0 0,1 20,12A8,8 0 0,1 12,20Z",
  swap: "M21,9L17,5V8H10V10H17V13M7,11L3,15L7,19V16H14V14H7V11Z",
  event: "M12,20A8,8 0 0,0 20,12A8,8 0 0,0 12,4A8,8 0 0,0 4,12A8,8 0 0,0 12,20M12,2A10,10 0 0,1 22,12A10,10 0 0,1 12,22C6.47,22 2,17.5 2,12A10,10 0 0,1 12,2M12.5,7V12.25L17,14.92L16.25,16.15L11,13V7H12.5Z",
  star: "M12,17.27L18.18,21L16.54,13.64L22,9.24L14.81,8.62L12,2L9.19,8.62L2,9.24L7.45,13.64L5.82,21L12,17.27Z",
};

const nesc = (v) =>
  String(v ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[c]);

// The integration's mark in one color: the icon netalertx:logo below (the sidebar, any icon field).
// The path comes from tools/gen_logo.py (mark_path), which rewrites the line below.
const NAX_LOGO_PATH = "M214 384L298 384L298 436L214 436ZM164 424H348A24 24 0 0 1 372 448V448A24 24 0 0 1 348 472H164A24 24 0 0 1 140 448V448A24 24 0 0 1 164 424ZM90 52H422A62 62 0 0 1 484 114V330A62 62 0 0 1 422 392H90A62 62 0 0 1 28 330V114A62 62 0 0 1 90 52ZM96 86A34 34 0 0 0 62 120V324A34 34 0 0 0 96 358H416A34 34 0 0 0 450 324V120A34 34 0 0 0 416 86ZM346 392L404 392L404 358L346 358ZM310 344H336A14 14 0 0 1 350 358V392A14 14 0 0 1 336 406H310A14 14 0 0 1 296 392V358A14 14 0 0 1 310 344ZM352 360H386A6 6 0 0 1 392 366V366A6 6 0 0 1 386 372H352A6 6 0 0 1 346 366V366A6 6 0 0 1 352 360ZM352 378H386A6 6 0 0 1 392 384V384A6 6 0 0 1 386 390H352A6 6 0 0 1 346 384V384A6 6 0 0 1 352 378ZM188.8 229L110.8 149L125.2 135L203.2 215ZM188.8 215L266.8 135L281.2 149L203.2 229ZM203.2 229L125.2 309L110.8 295L188.8 215ZM203.2 215L281.2 295L266.8 309L188.8 229ZM162 222A34 34 0 1 1 230 222A34 34 0 1 1 162 222ZM236 142A38 38 0 1 1 312 142A38 38 0 1 1 236 142ZM244 142A30 30 0 1 0 304 142A30 30 0 1 0 244 142ZM96 142A22 22 0 1 1 140 142A22 22 0 1 1 96 142ZM252 142A22 22 0 1 1 296 142A22 22 0 1 1 252 142ZM96 302A22 22 0 1 1 140 302A22 22 0 1 1 96 302ZM252 302A22 22 0 1 1 296 302A22 22 0 1 1 252 302ZM374.8 112L425.2 112L395 181.4L429.7 181.4L337.8 301.3L362.5 212.8L330 212.8Z";
// The mark in color, for the card's header (from tools/gen_logo.py, mark_svg).
const NAX_LOGO_SVG = '<svg class="logo" viewBox="0 0 512 512" aria-hidden="true"><rect x="214" y="384" width="84" height="52" fill="#1565b0"/><rect x="140" y="424" width="232" height="48" rx="24" fill="#1565b0"/><rect x="28" y="52" width="456" height="340" rx="62" fill="#8dc63f"/><rect x="62" y="86" width="388" height="272" rx="34" fill="#ffffff"/><line x1="196" y1="222" x2="118" y2="142" stroke="#2f73ba" stroke-width="12"/><line x1="196" y1="222" x2="274" y2="142" stroke="#2f73ba" stroke-width="12"/><line x1="196" y1="222" x2="118" y2="302" stroke="#2f73ba" stroke-width="12"/><line x1="196" y1="222" x2="274" y2="302" stroke="#2f73ba" stroke-width="12"/><circle cx="196" cy="222" r="34" fill="#0057aa"/><circle cx="274" cy="142" r="30" fill="none" stroke="#8dc63f" stroke-width="8"/><circle cx="118" cy="142" r="22" fill="#1565b0"/><circle cx="274" cy="142" r="22" fill="#8dc63f"/><circle cx="118" cy="302" r="22" fill="#1565b0"/><circle cx="274" cy="302" r="22" fill="#1565b0"/><rect x="346" y="352" width="58" height="46" fill="#ffffff"/><rect x="296" y="344" width="54" height="62" rx="14" fill="#8dc63f"/><rect x="346" y="360" width="46" height="12" rx="6" fill="#8dc63f"/><rect x="346" y="378" width="46" height="12" rx="6" fill="#8dc63f"/><polygon points="374.8,112 425.2,112 395,181.4 429.7,181.4 337.8,301.3 362.5,212.8 330,212.8" fill="#1565b0"/><polygon points="374.8,112 401.7,112 369.2,191.5 330,212.8" fill="#2f73ba"/></svg>';
const nicon = (name, cls = "") => `<svg class="${cls}" viewBox="0 0 24 24" aria-hidden="true"><path d="${NAX_ICONS[name]}"/></svg>`;

/** The icon and color of an event type (Connected, Disconnected, New Device, Device Down, IP Changed ...). */
function naxEventLook(type) {
  const t = String(type || "").toLowerCase();
  if (t.includes("new")) return { icon: "new", color: "var(--info-color, #039be5)" };
  if (t.includes("down")) return { icon: "alert", color: "var(--error-color, #db4437)" };
  if (t.includes("disconnect")) return { icon: "disconnected", color: "var(--disabled-color, #9e9e9e)" };
  if (t.includes("connect")) return { icon: "connected", color: "var(--success-color, #43a047)" };
  if (t.includes("ip")) return { icon: "swap", color: "var(--warning-color, #ffa600)" };
  return { icon: "event", color: "var(--secondary-text-color)" };
}

/** "192.168.1.20" → a number that sorts by address; non-IPv4 after. */
function naxIpKey(ip) {
  const p = String(ip || "").split(".").map(Number);
  if (p.length !== 4 || p.some((n) => !Number.isInteger(n) || n < 0 || n > 255)) return Number.MAX_SAFE_INTEGER;
  return ((p[0] * 256 + p[1]) * 256 + p[2]) * 256 + p[3];
}

/** columns: ["ip", "mac"] or "ip, mac" → the known ones, in that order. */
function naxColumns(value) {
  if (value === undefined || value === null) return [...NAX_DEFAULT_COLUMNS];
  const list = Array.isArray(value) ? value : String(value).split(/[\s,;]+/);
  return list.map((c) => String(c).trim()).filter((c, i, all) => c in NAX_COLUMNS && all.indexOf(c) === i);
}

/** Whether a device is in a filter. */
function naxInFilter(d, filter) {
  if (filter === "archived") return d.status === "archived";
  if (d.status === "archived") return false;
  switch (filter) {
    case "online":
      return d.status === "online";
    case "offline":
      return d.status !== "online";
    case "new":
      return !!d.new;
    case "down":
      return d.status === "down";
    case "favorites":
      return !!d.favorite;
    default:
      return true;
  }
}

/** Whether a device matches the search words (each word somewhere in its name, addresses, vendor ...). */
function naxMatches(d, query) {
  const words = String(query || "").toLowerCase().split(/\s+/).filter(Boolean);
  if (!words.length) return true;
  const hay = [d.name, d.ip, d.mac, d.vendor, d.fqdn, d.type, d.owner, d.location, d.group, d.status]
    .join(" ")
    .toLowerCase();
  return words.every((w) => hay.includes(w));
}

/** The devices of a filter and search, sorted. */
function naxDevices(devices, { filter = "all", query = "", sort = "status", desc = false } = {}) {
  const list = (devices || []).filter((d) => naxInFilter(d, filter) && naxMatches(d, query));
  const name = (d) => String(d.name || d.mac || "").toLowerCase();
  const time = (v) => (v ? Date.parse(v) || 0 : 0);
  const keys = {
    status: (a, b) =>
      (b.new ? 1 : 0) - (a.new ? 1 : 0) ||
      (NAX_STATUS[a.status]?.order ?? 9) - (NAX_STATUS[b.status]?.order ?? 9) ||
      name(a).localeCompare(name(b)),
    name: (a, b) => name(a).localeCompare(name(b)),
    ip: (a, b) => naxIpKey(a.ip) - naxIpKey(b.ip) || name(a).localeCompare(name(b)),
    last_seen: (a, b) => time(b.last_seen) - time(a.last_seen) || name(a).localeCompare(name(b)),
  };
  list.sort(keys[sort] || keys.status);
  if (desc) list.reverse();
  return list;
}

class NetAlertXCard extends HTMLElement {
  static getStubConfig() {
    return { title: "NetAlertX", columns: [...NAX_DEFAULT_COLUMNS], max_events: 10 };
  }

  /** The card's visual editor (netalertx-card-editor). */
  static getConfigElement() {
    return document.createElement("netalertx-card-editor");
  }

  setConfig(config) {
    const filter = config.filter ?? "all";
    if (!NAX_FILTERS.includes(filter)) throw new Error(`filter: one of ${NAX_FILTERS.join(", ")}`);
    const sort = config.sort ?? "status";
    if (!NAX_SORTS.includes(sort)) throw new Error(`sort: one of ${NAX_SORTS.join(", ")}`);
    const maxEvents = Number(config.max_events ?? 10);
    if (!Number.isInteger(maxEvents) || maxEvents < 1 || maxEvents > 100) throw new Error("max_events: 1 to 100");
    const height = Number(config.list_height ?? 420);
    if (!Number.isFinite(height) || height < 120 || height > 3000) throw new Error("list_height: 120 to 3000 pixels");
    const unknown = (Array.isArray(config.columns) ? config.columns : []).filter((c) => !(c in NAX_COLUMNS));
    if (unknown.length) throw new Error(`columns: ${unknown.join(", ")} unknown; use ${Object.keys(NAX_COLUMNS).join(", ")}`);
    const previous = this._config;
    this._config = {
      ...config,
      filter,
      sort,
      max_events: maxEvents,
      list_height: height,
      columns: naxColumns(config.columns),
      show_totals: config.show_totals !== false,
      show_search: config.show_search !== false,
      show_devices: config.show_devices !== false,
      show_events: config.show_events !== false,
    };
    if (!previous || previous.filter !== filter) this._filter = filter;
    if (!previous || previous.sort !== sort) {
      this._sort = sort;
      this._desc = false;
    }
    if (previous && previous.entry !== config.entry) this._resubscribe();
    this._render();
  }

  set hass(hass) {
    const first = !this._hass;
    this._hass = hass;
    if (first && this.isConnected) this._subscribe();
    const admin = !!hass?.user?.is_admin;
    if (admin !== this._admin) {
      this._admin = admin;
      this._render();
    }
  }

  get hass() {
    return this._hass;
  }

  connectedCallback() {
    if (this._hass) this._subscribe();
  }

  disconnectedCallback() {
    this._unsubscribe();
  }

  getCardSize() {
    return 10;
  }

  getGridOptions() {
    return { columns: 12, min_columns: 6, rows: "auto" };
  }

  async _subscribe() {
    if (this._unsub || this._subscribing || !this._hass?.connection) return;
    this._subscribing = true;
    const msg = { type: "netalertx/subscribe" };
    if (this._config?.entry) msg.entry = this._config.entry;
    try {
      this._unsub = await this._hass.connection.subscribeMessage((data) => {
        this._data = data;
        this._error = "";
        this._render();
      }, msg);
    } catch (err) {
      this._error =
        err?.code === "not_found" || err?.code === "unknown_command"
          ? "No NetAlertX is set up: add the NetAlertX integration first."
          : `NetAlertX could not be read: ${err?.message || err}`;
      this._render();
    } finally {
      this._subscribing = false;
    }
  }

  _unsubscribe() {
    if (this._unsub) {
      const unsub = this._unsub;
      this._unsub = null;
      Promise.resolve(unsub()).catch(() => {});
    }
  }

  _resubscribe() {
    this._unsubscribe();
    this._data = null;
    if (this.isConnected && this._hass) this._subscribe();
  }

  _build() {
    if (this._built) return;
    this._built = true;
    const root = this.attachShadow({ mode: "open" });
    root.innerHTML = `
      <style>
        :host { display: block; }
        [hidden] { display: none !important; }
        ha-card { overflow: hidden; display: flex; flex-direction: column; height: 100%; }
        svg { width: 18px; height: 18px; fill: currentColor; flex: none; }
        .head { display: flex; align-items: center; gap: 8px; padding: 12px 16px 4px; }
        .head .title { flex: 1; font-size: 1.25rem; font-weight: 500; color: var(--ha-card-header-color, var(--primary-text-color)); display: flex; align-items: center; gap: 8px; min-width: 0; }
        .head .title span { overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
        .head .title svg.logo { width: 28px; height: 28px; }
        .iconbtn { background: none; border: none; color: var(--secondary-text-color); cursor: pointer; padding: 6px; border-radius: 50%; display: inline-flex; text-decoration: none; }
        .iconbtn:hover { background: var(--secondary-background-color); color: var(--primary-text-color); }
        .iconbtn svg { width: 20px; height: 20px; }
        .error { margin: 8px 16px; color: var(--error-color); }
        .totals { display: grid; grid-template-columns: repeat(auto-fit, minmax(84px, 1fr)); gap: 8px; padding: 8px 16px; }
        .total { border: 1px solid var(--divider-color); border-radius: 12px; padding: 8px 6px; text-align: center; cursor: pointer; background: none; color: inherit; font: inherit; }
        .total:hover { background: var(--secondary-background-color); }
        .total.on { border-color: var(--primary-color); box-shadow: inset 0 0 0 1px var(--primary-color); }
        .total .n { font-size: 1.5rem; font-weight: 500; line-height: 1.2; }
        .total .l { font-size: 0.8rem; color: var(--secondary-text-color); }
        .total.online .n { color: var(--success-color, #43a047); }
        .total.down .n { color: var(--error-color, #db4437); }
        .total.new .n { color: var(--info-color, #039be5); }
        .bar { display: flex; gap: 8px; align-items: center; padding: 4px 16px 8px; }
        .bar input { flex: 1; min-width: 0; box-sizing: border-box; padding: 8px 12px; border-radius: 8px; border: 1px solid var(--divider-color); background: var(--card-background-color); color: var(--primary-text-color); font: inherit; }
        .bar .count { color: var(--secondary-text-color); font-size: 0.85rem; white-space: nowrap; }
        .btn { text-decoration: none; display: inline-block; border: 1px solid var(--primary-color); color: var(--primary-color); background: none; border-radius: 18px; padding: 6px 14px; cursor: pointer; font: inherit; font-size: 0.875rem; white-space: nowrap; }
        .btn:hover { background: var(--secondary-background-color); }
        .btn.filled { background: var(--primary-color); color: var(--text-primary-color, #fff); }
        .btn.warn { border-color: var(--error-color); color: var(--error-color); }
        .list { overflow: auto; border-top: 1px solid var(--divider-color); }
        table { width: 100%; border-collapse: collapse; font-size: 0.9rem; }
        th { position: sticky; top: 0; background: var(--card-background-color); text-align: left; font-weight: 500; color: var(--secondary-text-color); padding: 8px; cursor: pointer; white-space: nowrap; user-select: none; z-index: 1; border-bottom: 1px solid var(--divider-color); }
        th svg { width: 16px; height: 16px; vertical-align: middle; }
        td { padding: 7px 8px; border-bottom: 1px solid var(--divider-color); white-space: nowrap; overflow: hidden; text-overflow: ellipsis; max-width: 220px; }
        tr.dev { cursor: pointer; }
        tr.dev:hover td { background: var(--secondary-background-color); }
        tr.dev.isnew td { background: rgba(var(--rgb-info-color, 3, 155, 229), 0.08); }
        td.st { width: 14px; padding-left: 16px; }
        .dot { display: inline-block; width: 10px; height: 10px; border-radius: 50%; }
        .name { font-weight: 500; }
        .badge { display: inline-block; font-size: 0.7rem; font-weight: 600; padding: 1px 6px; border-radius: 8px; margin-left: 6px; vertical-align: middle; background: var(--info-color, #039be5); color: #fff; }
        .badge.down { background: var(--error-color, #db4437); }
        .fav { width: 14px; height: 14px; color: var(--warning-color, #ffa600); vertical-align: -2px; margin-left: 4px; }
        .mono { font-family: var(--code-font-family, monospace); font-size: 0.85rem; }
        .muted { color: var(--secondary-text-color); }
        .empty { padding: 16px; text-align: center; color: var(--secondary-text-color); }
        h3 { margin: 0; padding: 12px 16px 4px; font-size: 1rem; font-weight: 500; }
        .events { padding: 0 8px 8px; }
        .ev { display: flex; gap: 10px; align-items: center; padding: 6px 8px; border-radius: 8px; cursor: pointer; }
        .ev:hover { background: var(--secondary-background-color); }
        .ev .what { flex: 1; min-width: 0; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
        .ev .when { color: var(--secondary-text-color); font-size: 0.85rem; white-space: nowrap; }
        .foot { padding: 4px 16px 10px; font-size: 0.75rem; color: var(--secondary-text-color); }
        .modal { position: fixed; inset: 0; background: rgba(0, 0, 0, 0.45); display: flex; align-items: center; justify-content: center; z-index: 10; padding: 16px; }
        .dialog { background: var(--card-background-color, #fff); color: var(--primary-text-color); border-radius: var(--ha-card-border-radius, 12px); width: min(560px, 100%); max-height: calc(100vh - 32px); overflow: auto; box-shadow: 0 8px 28px rgba(0, 0, 0, 0.35); }
        .dialog .dhead { display: flex; align-items: center; gap: 10px; padding: 16px 16px 8px; }
        .dialog .dhead .t { flex: 1; font-size: 1.2rem; font-weight: 500; overflow-wrap: anywhere; }
        .kv { display: grid; grid-template-columns: max-content 1fr; gap: 6px 16px; padding: 4px 16px 8px; font-size: 0.9rem; }
        .kv .k { color: var(--secondary-text-color); }
        .kv .v { overflow-wrap: anywhere; }
        .actions { display: flex; flex-wrap: wrap; gap: 8px; padding: 8px 16px 16px; }
      </style>
      <ha-card>
        <div class="head"></div>
        <div class="error" hidden></div>
        <div class="totals" hidden></div>
        <div class="bar" hidden><input type="search" placeholder="Search name, IP, MAC, vendor" aria-label="Search devices"><span class="count"></span><span class="bulk"></span></div>
        <div class="list" hidden></div>
        <div class="evwrap" hidden><h3>Recent events</h3><div class="events"></div></div>
        <div class="foot"></div>
      </ha-card>
      <div class="modal" hidden></div>`;
    this._el = {
      head: root.querySelector(".head"),
      error: root.querySelector(".error"),
      totals: root.querySelector(".totals"),
      bar: root.querySelector(".bar"),
      search: root.querySelector(".bar input"),
      count: root.querySelector(".bar .count"),
      bulk: root.querySelector(".bar .bulk"),
      list: root.querySelector(".list"),
      evwrap: root.querySelector(".evwrap"),
      events: root.querySelector(".events"),
      foot: root.querySelector(".foot"),
      modal: root.querySelector(".modal"),
    };
    this._query = "";
    this._el.search.addEventListener("input", () => {
      this._query = this._el.search.value;
      this._renderList();
    });
    root.addEventListener("click", (ev) => this._click(ev));
    root.addEventListener("keydown", (ev) => {
      if (ev.key === "Escape" && this._detail) this._closeDetail();
    });
  }

  _render() {
    if (!this._config) return;
    this._build();
    const c = this._config;
    const data = this._data;
    const el = this._el;
    const admin = this._admin;
    const ui = data?.ui_url;
    el.head.innerHTML = `
      <div class="title">${NAX_LOGO_SVG}<span>${nesc(c.title ?? "NetAlertX")}</span></div>
      ${admin && data ? `<button class="iconbtn" data-act="scan" title="Scan now">${nicon("radar")}</button>` : ""}
      ${ui ? `<a class="iconbtn" href="${nesc(ui)}" target="_blank" rel="noopener noreferrer" title="Open NetAlertX">${nicon("open")}</a>` : ""}`;
    el.head.hidden = !c.title && !admin && !ui;
    const error = this._error || (data && data.available === false ? "NetAlertX did not answer at the last reading: the data may be old." : "");
    el.error.textContent = error;
    el.error.hidden = !error;
    if (!data) {
      el.totals.hidden = el.bar.hidden = el.list.hidden = el.evwrap.hidden = true;
      el.foot.textContent = this._error ? "" : "Loading…";
      return;
    }
    this._renderTotals();
    el.bar.hidden = !c.show_devices || !c.show_search;
    this._renderList();
    this._renderEvents();
    el.foot.textContent = data.updated
      ? `Updated ${this._ago(data.updated)}${data.version ? ` · NetAlertX ${data.version}` : ""}`
      : "";
    if (this._detail) this._renderDetail();
  }

  _renderTotals() {
    const el = this._el;
    const t = this._data.totals || {};
    el.totals.hidden = !this._config.show_totals;
    if (el.totals.hidden) return;
    const shown = NAX_FILTERS.filter((f) => !["favorites", "archived"].includes(f) || (t[f] || 0) > 0 || this._filter === f);
    el.totals.innerHTML = shown
      .map(
        (f) => `<button class="total ${f} ${this._filter === f ? "on" : ""}" data-filter="${f}" aria-pressed="${this._filter === f}">
          <div class="n">${nesc(t[f] ?? 0)}</div><div class="l">${NAX_FILTER_LABELS[f]}</div></button>`,
      )
      .join("");
  }

  _renderList() {
    const el = this._el;
    const c = this._config;
    if (!this._data || !c.show_devices) {
      el.list.hidden = true;
      return;
    }
    el.list.hidden = false;
    el.list.style.maxHeight = `${c.list_height}px`;
    const devices = naxDevices(this._data.devices, { filter: this._filter, query: this._query, sort: this._sort, desc: this._desc });
    el.count.textContent = `${devices.length} ${devices.length === 1 ? "device" : "devices"}`;
    el.bulk.innerHTML =
      this._admin && this._filter === "new" && devices.length
        ? `<button class="btn" data-act="ack_all">Acknowledge all</button>`
        : "";
    const cols = c.columns;
    const arrow = (key) => (this._sort === key ? nicon(this._desc ? "up" : "down") : "");
    const sortable = { ip: "ip", last_seen: "last_seen" };
    const head = `<tr><th data-sort="status" title="Status">${arrow("status")}</th><th data-sort="name">Name ${arrow("name")}</th>${cols
      .map((k) => `<th ${sortable[k] ? `data-sort="${sortable[k]}"` : ""}>${NAX_COLUMNS[k]} ${sortable[k] ? arrow(sortable[k]) : ""}</th>`)
      .join("")}</tr>`;
    const rows = devices
      .map((d) => {
        const st = NAX_STATUS[d.status] || NAX_STATUS.offline;
        const badges =
          (d.new ? `<span class="badge">NEW</span>` : "") +
          (d.status === "down" ? `<span class="badge down">DOWN</span>` : "") +
          (d.favorite ? nicon("star", "fav") : "");
        const cells = cols.map((k) => `<td class="${k === "mac" || k === "ip" ? "mono" : ""}">${nesc(this._cell(d, k))}</td>`).join("");
        return `<tr class="dev ${d.new ? "isnew" : ""}" data-mac="${nesc(d.mac)}"><td class="st"><span class="dot" style="background:${st.color}" title="${st.label}"></span></td><td><span class="name">${nesc(d.name)}</span>${badges}</td>${cells}</tr>`;
      })
      .join("");
    el.list.innerHTML = devices.length
      ? `<table><thead>${head}</thead><tbody>${rows}</tbody></table>`
      : `<div class="empty">${this._query ? "No device matches the search." : "No device here."}</div>`;
  }

  _cell(d, key) {
    if (key === "last_seen" || key === "first_seen") {
      if (key === "last_seen" && d.status === "online") return "now";
      return d[key] ? this._ago(d[key]) : "";
    }
    return d[key] ?? "";
  }

  _renderEvents() {
    const el = this._el;
    const c = this._config;
    el.evwrap.hidden = !c.show_events;
    if (el.evwrap.hidden) return;
    const events = (this._data.events || []).slice(0, c.max_events);
    el.events.innerHTML = events.length
      ? events.map((e) => this._eventRow(e)).join("")
      : `<div class="empty">No event in the window.</div>`;
  }

  /** One event; inside a device's details (withName false) without the device's name, and not clickable. */
  _eventRow(e, withName = true) {
    const look = naxEventLook(e.type);
    const who = withName ? ` · ${nesc(e.name || e.mac || "?")}` : "";
    return `<div class="ev" data-mac="${withName ? nesc(e.mac) : ""}"><span style="color:${look.color}">${nicon(look.icon)}</span>
      <span class="what"><b>${nesc(e.type)}</b>${who} <span class="muted mono">${nesc(e.ip)}</span></span>
      <span class="when" title="${nesc(this._time(e.time))}">${nesc(this._ago(e.time))}</span></div>`;
  }

  _click(ev) {
    const target = ev.composedPath().find((n) => n instanceof Element && (n.dataset?.filter || n.dataset?.sort || n.dataset?.act || n.dataset?.mac !== undefined || n.classList?.contains("modal")));
    if (!target) return;
    const ds = target.dataset;
    if (ds.filter) {
      this._filter = ds.filter;
      this._renderTotals();
      this._renderList();
    } else if (ds.sort) {
      if (this._sort === ds.sort) this._desc = !this._desc;
      else {
        this._sort = ds.sort;
        this._desc = false;
      }
      this._renderList();
    } else if (ds.act) {
      this._action(ds.act);
    } else if (ds.mac !== undefined && ds.mac !== "") {
      this._openDetail(ds.mac);
    } else if (target.classList.contains("modal") && ev.composedPath()[0] === target) {
      this._closeDetail();
    }
  }

  _openDetail(mac) {
    if (!this._data?.devices?.some((d) => d.mac === mac)) return;
    this._detail = mac;
    this._renderDetail();
  }

  _closeDetail() {
    this._detail = null;
    this._el.modal.hidden = true;
    this._el.modal.innerHTML = "";
  }

  _renderDetail() {
    const d = this._data.devices.find((x) => x.mac === this._detail);
    if (!d) return this._closeDetail();
    const st = NAX_STATUS[d.status] || NAX_STATUS.offline;
    const rows = [
      ["Status", `<span class="dot" style="background:${st.color}"></span> ${st.label}${d.new ? ` <span class="badge">NEW</span>` : ""}${d.flapping ? " · flapping" : ""}`],
      ["IP address", `<span class="mono">${nesc(d.ip)}</span>${d.static_ip ? " (static)" : ""}`],
      ["MAC address", `<span class="mono">${nesc(d.mac)}</span>`],
      ["Host name", nesc(d.fqdn)],
      ["Vendor", nesc(d.vendor)],
      ["Type", nesc(d.type)],
      ["Owner", nesc(d.owner)],
      ["Location", nesc(d.location)],
      ["Group", nesc(d.group)],
      ["First seen", nesc(this._time(d.first_seen))],
      ["Last seen", d.status === "online" ? "now" : nesc(this._time(d.last_seen))],
      ["Watched for down", d.alert_down ? "yes" : "no"],
      ["Comments", nesc(d.comments)],
    ].filter(([, v]) => v !== "");
    const events = (this._data.events || []).filter((e) => e.mac === d.mac).slice(0, 10);
    const ui = this._data.ui_url;
    const admin = this._admin;
    this._el.modal.innerHTML = `
      <div class="dialog" role="dialog" aria-modal="true" aria-label="${nesc(d.name)}">
        <div class="dhead"><span class="dot" style="background:${st.color}"></span><span class="t">${nesc(d.name)}</span>
          <button class="iconbtn" data-act="close" title="Close">${nicon("close")}</button></div>
        <div class="kv">${rows.map(([k, v]) => `<span class="k">${k}</span><span class="v">${v}</span>`).join("")}</div>
        ${events.length ? `<h3>Recent events</h3><div class="events">${events.map((e) => this._eventRow(e, false)).join("")}</div>` : ""}
        <div class="actions">
          ${admin && d.new ? `<button class="btn filled" data-act="ack">Acknowledge</button>` : ""}
          ${admin ? `<button class="btn" data-act="wol">Wake-on-LAN</button>` : ""}
          ${admin ? `<button class="btn ${d.status === "archived" ? "" : "warn"}" data-act="archive">${d.status === "archived" ? "Unarchive" : "Archive"}</button>` : ""}
          ${ui ? `<a class="btn" href="${nesc(`${ui}/deviceDetails.php?mac=${encodeURIComponent(d.mac)}`)}" target="_blank" rel="noopener noreferrer">Open in NetAlertX</a>` : ""}
        </div>
      </div>`;
    this._el.modal.hidden = false;
  }

  async _action(act) {
    if (act === "close") return this._closeDetail();
    const base = this._data?.entry_id ? { config_entry_id: this._data.entry_id } : {};
    const mac = this._detail;
    const device = this._data?.devices?.find((d) => d.mac === mac);
    try {
      if (act === "scan") {
        await this._hass.callService("netalertx", "trigger_scan", base);
        this._toast("NetAlertX is scanning the network.");
      } else if (act === "ack_all") {
        const n = this._data.totals?.new ?? 0;
        if (!window.confirm(`Acknowledge all ${n} new devices?`)) return;
        await this._hass.callService("netalertx", "acknowledge_all", base);
        this._toast(`${n} devices acknowledged.`);
      } else if (act === "ack" && mac) {
        await this._hass.callService("netalertx", "acknowledge", { ...base, mac: [mac] });
        this._toast(`${device?.name || mac} acknowledged.`);
      } else if (act === "wol" && mac) {
        await this._hass.callService("netalertx", "wake_on_lan", { ...base, mac });
        this._toast(`Wake-on-LAN sent to ${device?.name || mac}.`);
      } else if (act === "archive" && mac) {
        const archived = device?.status !== "archived";
        if (archived && !window.confirm(`Archive ${device?.name || mac}? It leaves the lists and counts.`)) return;
        await this._hass.callService("netalertx", "archive", { ...base, mac: [mac], archived });
        this._toast(`${device?.name || mac} ${archived ? "archived" : "brought back"}.`);
        if (archived) this._closeDetail();
      }
    } catch (err) {
      this._toast(`NetAlertX: ${err?.message || err}`);
    }
  }

  _toast(message) {
    this.dispatchEvent(new CustomEvent("hass-notification", { detail: { message }, bubbles: true, composed: true }));
  }

  _locale() {
    return this._hass?.locale?.language || this._hass?.language || undefined;
  }

  _time(iso) {
    if (!iso) return "";
    const t = new Date(iso);
    if (Number.isNaN(t.getTime())) return "";
    return t.toLocaleString(this._locale(), { dateStyle: "medium", timeStyle: "short" });
  }

  /** "5 minutes ago", "yesterday" ... in Home Assistant's language. */
  _ago(iso) {
    const t = Date.parse(iso);
    if (!iso || Number.isNaN(t)) return "";
    const s = Math.round((t - Date.now()) / 1000);
    const abs = Math.abs(s);
    const fmt = new Intl.RelativeTimeFormat(this._locale(), { numeric: "auto" });
    if (abs < 45) return fmt.format(0, "second");
    if (abs < 3600) return fmt.format(Math.round(s / 60), "minute");
    if (abs < 86400) return fmt.format(Math.round(s / 3600), "hour");
    if (abs < 86400 * 30) return fmt.format(Math.round(s / 86400), "day");
    if (abs < 86400 * 365) return fmt.format(Math.round(s / (86400 * 30)), "month");
    return fmt.format(Math.round(s / (86400 * 365)), "year");
  }
}

const NAX_LABELS = {
  entry: "NetAlertX",
  title: "Title",
  filter: "List shown first",
  sort: "Sort by",
  columns: "Columns",
  show_totals: "Show the counts",
  show_search: "Show the search box",
  show_devices: "Show the device list",
  show_events: "Show the recent events",
  max_events: "Recent events shown",
  list_height: "Device list height",
};
const NAX_HELPERS = {
  title: "Empty for no title.",
  columns: "Besides the status and the name, always shown.",
  list_height: "The list scrolls past this height.",
};

/** The card's visual editor: Home Assistant's ha-form. */
class NetAlertXCardEditor extends HTMLElement {
  setConfig(config) {
    this._config = { ...config };
    this._render();
  }

  set hass(hass) {
    const first = !this._hass;
    this._hass = hass;
    if (this._form) this._form.hass = hass;
    if (first) this._loadEntries();
  }

  async _loadEntries() {
    try {
      const res = await this._hass.connection.sendMessagePromise({ type: "netalertx/entries" });
      this._entries = res.entries || [];
      this._error = this._entries.length ? "" : "No NetAlertX is set up: add the NetAlertX integration first.";
    } catch (err) {
      this._entries = [];
      this._error = `NetAlertX could not be read: ${err?.message || err}`;
    }
    this._render();
  }

  _schema() {
    const schema = [];
    if ((this._entries || []).length > 1) {
      schema.push({
        name: "entry",
        selector: { select: { mode: "dropdown", options: this._entries.map((e) => ({ value: e.entry_id, label: e.title })) } },
      });
    }
    schema.push(
      { name: "title", selector: { text: {} } },
      {
        type: "grid",
        name: "",
        schema: [
          {
            name: "filter",
            selector: { select: { mode: "dropdown", options: NAX_FILTERS.map((f) => ({ value: f, label: NAX_FILTER_LABELS[f] })) } },
          },
          {
            name: "sort",
            selector: {
              select: {
                mode: "dropdown",
                options: [
                  { value: "status", label: "Status (new first)" },
                  { value: "name", label: "Name" },
                  { value: "ip", label: "IP address" },
                  { value: "last_seen", label: "Last seen" },
                ],
              },
            },
          },
        ],
      },
      {
        name: "columns",
        selector: {
          select: { multiple: true, mode: "list", options: Object.entries(NAX_COLUMNS).map(([value, label]) => ({ value, label })) },
        },
      },
      {
        type: "grid",
        name: "",
        schema: [
          { name: "show_totals", selector: { boolean: {} } },
          { name: "show_search", selector: { boolean: {} } },
          { name: "show_devices", selector: { boolean: {} } },
          { name: "show_events", selector: { boolean: {} } },
        ],
      },
      {
        type: "grid",
        name: "",
        schema: [
          { name: "max_events", selector: { number: { min: 1, max: 100, step: 1, mode: "box" } } },
          { name: "list_height", selector: { number: { min: 120, max: 3000, step: 20, mode: "box", unit_of_measurement: "px" } } },
        ],
      },
    );
    return schema;
  }

  _render() {
    if (!this._config) return;
    if (!this._form) {
      this._alert = document.createElement("ha-alert");
      this._alert.setAttribute("alert-type", "warning");
      this._form = document.createElement("ha-form");
      this._form.computeLabel = (s) => NAX_LABELS[s.name] ?? s.name;
      this._form.computeHelper = (s) => NAX_HELPERS[s.name];
      this._form.addEventListener("value-changed", (ev) => this._changed(ev.detail.value));
      this.append(this._alert, this._form);
    }
    this._alert.textContent = this._error || "";
    this._alert.style.display = this._error ? "" : "none";
    const c = this._config;
    this._form.hass = this._hass;
    this._form.schema = this._schema();
    this._form.data = {
      title: "NetAlertX",
      filter: "all",
      sort: "status",
      max_events: 10,
      list_height: 420,
      ...c,
      columns: naxColumns(c.columns),
      show_totals: c.show_totals !== false,
      show_search: c.show_search !== false,
      show_devices: c.show_devices !== false,
      show_events: c.show_events !== false,
    };
  }

  _changed(value) {
    const config = { ...this._config, ...value };
    // Defaults are left out, so the YAML stays short.
    for (const key of ["show_totals", "show_search", "show_devices", "show_events"]) {
      if (config[key] !== false) delete config[key];
    }
    if (config.filter === "all") delete config.filter;
    if (config.sort === "status") delete config.sort;
    if (Number(config.list_height) === 420) delete config.list_height;
    if (!value.entry || (this._entries || []).length < 2) delete config.entry;
    config.columns = naxColumns(value.columns);
    if (config.title === undefined || config.title === null) config.title = "";
    this._config = config;
    this.dispatchEvent(new CustomEvent("config-changed", { detail: { config }, bubbles: true, composed: true }));
  }
}

if (!customElements.get("netalertx-card-editor")) {
  customElements.define("netalertx-card-editor", NetAlertXCardEditor);
}

if (!customElements.get("netalertx-card")) {
  customElements.define("netalertx-card", NetAlertXCard);
  window.customCards = window.customCards || [];
  window.customCards.push({
    type: "netalertx-card",
    name: "NetAlertX",
    description: "The devices on your network from NetAlertX: counts, a searchable list, new and down devices, recent events.",
    preview: true,
    documentationURL: "https://github.com/jcassar/ha-netalertx/blob/main/docs/card.md",
  });
}

// The icon netalertx:logo: a dashboard's sidebar icon, or any icon field.
window.customIcons = window.customIcons || {};
if (!window.customIcons.netalertx) {
  window.customIcons.netalertx = {
    getIcon: async (name) => (name === "logo" ? { path: NAX_LOGO_PATH, viewBox: "0 0 512 512" } : undefined),
    getIconList: async () => [{ name: "logo", keywords: ["netalertx", "network"] }],
  };
}

// For the tests (Node); harmless in the browser.
if (typeof globalThis !== "undefined") globalThis.__netalertx = { naxDevices, naxColumns, naxIpKey, naxEventLook, naxInFilter, NAX_LOGO_PATH };
