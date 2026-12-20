// The card's list logic, rendering, visual editor and config handling, in Node with a minimal DOM stand-in.
// Copyright (c) 2026 Cassar & Son Industries L.L.C.
// SPDX-License-Identifier: GPL-3.0-or-later
const defs = {};
class Node0 {
  constructor() { this.dataset = {}; this.style = {}; this.hidden = false; this.textContent = ""; this.innerHTML = ""; this.value = ""; this.classList = { contains: () => false }; }
  addEventListener() {}
  setAttribute() {}
}
globalThis.Element = Node0;
globalThis.HTMLElement = class extends Node0 {
  attachShadow() {
    const nodes = {};
    this.shadowRoot = { set innerHTML(v) {}, querySelector: (s) => (nodes[s] ||= new Node0()), addEventListener() {} };
    return this.shadowRoot;
  }
  append() {}
  dispatchEvent(e) { (this.events ||= []).push(e); }
  get isConnected() { return false; }
};
globalThis.CustomEvent = class { constructor(t, o) { this.type = t; this.detail = o.detail; } };
globalThis.customElements = { get: (n) => defs[n], define: (n, c) => (defs[n] = c) };
globalThis.window = {};
globalThis.document = { createElement: (t) => (defs[t] ? new defs[t]() : Object.assign(new Node0(), { tag: t })) };
await import(new URL("../../custom_components/netalertx/frontend/netalertx-card.js", import.meta.url));
const Card = defs["netalertx-card"], Editor = defs["netalertx-card-editor"];
const { naxDevices, naxColumns, naxIpKey, naxEventLook } = globalThis.__netalertx;
let failed = 0;
const ok = (c, m) => { if (!c) failed += 1; console.log(c ? "ok  " : "FAIL", m); };

ok(Card.getConfigElement() instanceof Editor, "getConfigElement gives the editor");
ok(window.customCards.some((c) => c.type === "netalertx-card" && c.preview), "card picker entry with preview");
ok(JSON.stringify(Card.getStubConfig().columns) === '["ip","vendor","last_seen"]', "stub config");

const devices = [
  { mac: "a1", name: "Router", ip: "10.0.0.1", status: "online", new: false, favorite: true, vendor: "Acme", last_seen: "2026-12-19T15:00:00Z" },
  { mac: "a2", name: "laptop", ip: "10.0.0.20", status: "online", new: true, vendor: "Example", last_seen: "2026-12-19T16:00:00Z" },
  { mac: "a3", name: "Printer", ip: "10.0.0.3", status: "offline", new: false, vendor: "Inkjet Co", last_seen: "2026-12-18T08:00:00Z" },
  { mac: "a4", name: "Camera", ip: "10.0.0.40", status: "down", new: false, vendor: "Lens", last_seen: "2026-12-19T14:00:00Z" },
  { mac: "a5", name: "Old phone", ip: "", status: "archived", new: true, vendor: "Fruit", last_seen: "2026-01-01T00:00:00Z" },
];
const names = (list) => list.map((d) => d.name).join(",");
ok(names(naxDevices(devices)) === "laptop,Router,Camera,Printer", "status sort: new first, archived hidden: " + names(naxDevices(devices)));
ok(names(naxDevices(devices, { filter: "offline" })) === "Camera,Printer", "offline includes down");
ok(names(naxDevices(devices, { filter: "new" })) === "laptop", "new excludes archived");
ok(names(naxDevices(devices, { filter: "archived" })) === "Old phone", "archived filter");
ok(names(naxDevices(devices, { filter: "favorites" })) === "Router", "favorites filter");
ok(names(naxDevices(devices, { filter: "down" })) === "Camera", "down filter");
ok(names(naxDevices(devices, { sort: "ip" })) === "Router,Printer,laptop,Camera", "IP sort is numeric");
ok(names(naxDevices(devices, { sort: "last_seen" })) === "laptop,Router,Camera,Printer", "last seen sort, newest first");
ok(names(naxDevices(devices, { sort: "name", desc: true })) === "Router,Printer,laptop,Camera", "name sort reversed");
ok(names(naxDevices(devices, { query: "ink 10.0" })) === "Printer", "search: every word somewhere");
ok(naxIpKey("fe80::1") === Number.MAX_SAFE_INTEGER, "non-IPv4 last");
ok(JSON.stringify(naxColumns("mac, ip, bogus, ip")) === '["mac","ip"]', "columns from text, unknown and repeats dropped");
ok(naxEventLook("Device Down").icon === "alert" && naxEventLook("Disconnected").icon === "disconnected" && naxEventLook("Connected").icon === "connected" && naxEventLook("New Device").icon === "new" && naxEventLook("IP Changed").icon === "swap" && naxEventLook("Other").icon === "event", "event looks");

const c = new Card();
c.setConfig({ columns: ["mac", "last_seen"], filter: "new" });
ok(c._filter === "new" && c._config.max_events === 10 && c._config.show_events === true, "card defaults");
for (const [bad, msg] of [[{ filter: "x" }, "filter"], [{ sort: "x" }, "sort"], [{ max_events: 0 }, "max_events"], [{ list_height: 50 }, "list_height"], [{ columns: ["ip", "nope"] }, "columns"]]) {
  try { c.setConfig(bad); ok(false, `bad ${msg} refused`); } catch (e) { ok(String(e.message).startsWith(msg), `bad ${msg} refused`); }
}
c._data = { entry_id: "E1", ui_url: "http://nax.test:20211", version: "26.12.0", updated: new Date().toISOString(), totals: { all: 4, online: 2, offline: 2, down: 1, new: 1, favorites: 1, archived: 1 }, devices, events: [{ time: new Date().toISOString(), type: "Connected", mac: "a2", ip: "10.0.0.20", name: "laptop" }] };
c._admin = true;
c.setConfig({ columns: ["mac", "last_seen"], filter: "new", title: "Network <b>" });
ok(c._el.head.innerHTML.includes("Network &lt;b&gt;"), "title escaped");
ok(c._el.head.innerHTML.includes('data-act="scan"'), "admins get Scan now");
ok(c._el.head.innerHTML.includes('class="logo"') && c._el.head.innerHTML.includes("#8dc63f"), "the header shows the NetAlertX mark in color");
ok(c._el.list.innerHTML.includes("laptop") && !c._el.list.innerHTML.includes("Router"), "list follows the filter");
ok(c._el.bulk.innerHTML.includes("ack_all"), "Acknowledge all under New, for admins");
ok(c._el.totals.innerHTML.includes('data-filter="archived"') && c._el.totals.innerHTML.includes('class="total new on"'), "totals, active one marked");
ok(c._el.events.innerHTML.includes("Connected") && c._el.events.innerHTML.includes("laptop"), "events listed");
ok(c._el.foot.textContent.includes("NetAlertX 26.12.0"), "footer: version");
c._openDetail("a2");
ok(c._el.modal.innerHTML.includes("deviceDetails.php?mac=a2") && c._el.modal.innerHTML.includes('data-act="ack"'), "details: open in NetAlertX, acknowledge");
c._admin = false;
c._renderDetail();
ok(!c._el.modal.innerHTML.includes('data-act="wol"'), "no actions for non-admins");
c._closeDetail();
ok(c._el.modal.hidden && c._detail === null, "details closed");
const calls = [];
c._hass = { callService: async (...a) => calls.push(a) };
c._detail = "a3";
await c._action("wol");
ok(calls.at(-1)[1] === "wake_on_lan" && calls.at(-1)[2].mac === "a3" && calls.at(-1)[2].config_entry_id === "E1", "Wake-on-LAN action");
await c._action("scan");
ok(calls.at(-1)[1] === "trigger_scan", "scan action");
ok(c.events.at(-1).type === "hass-notification", "toast after an action");
ok(c._ago(new Date(Date.now() - 5 * 60000).toISOString()).includes("5"), "relative time: " + c._ago(new Date(Date.now() - 5 * 60000).toISOString()));

const e = new Editor();
e._entries = [{ entry_id: "E1", title: "NetAlertX (a)" }];
e._hass = { connection: {} };
e.setConfig({ type: "custom:netalertx-card", columns: "ip, mac" });
const sch = e._schema();
ok(!sch.some((s) => s.name === "entry"), "no instance picker with one instance");
ok(JSON.stringify(e._form.data.columns) === '["ip","mac"]' && e._form.data.show_events === true, "form data");
e._changed({ ...e._form.data, show_events: false, filter: "all", sort: "ip", list_height: 420 });
let cfg = e.events.at(-1).detail.config;
ok(cfg.show_events === false && !("show_totals" in cfg) && !("filter" in cfg) && cfg.sort === "ip" && !("list_height" in cfg) && cfg.type === "custom:netalertx-card", "config-changed, defaults left out: " + JSON.stringify(cfg));
e._entries.push({ entry_id: "E2", title: "NetAlertX (b)" });
ok(e._schema()[0].name === "entry", "instance picker with two");
e._changed({ ...e._form.data, entry: "E2", title: "" });
cfg = e.events.at(-1).detail.config;
ok(cfg.entry === "E2" && cfg.title === "", "instance kept, empty title kept");
new Card().setConfig(cfg);
ok(true, "card accepts the editor's config");
const icons = globalThis.window.customIcons.netalertx;
const logo = await icons.getIcon("logo");
ok(logo && logo.path.startsWith("M") && logo.path.endsWith("Z") && logo.viewBox === "0 0 512 512", "netalertx:logo icon");
ok((await icons.getIcon("nope")) === undefined && (await icons.getIconList())[0].name === "logo", "icon list");
process.exit(failed ? 1 : 0);
