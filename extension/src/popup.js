import { T, applyTheme, applyI18n } from "./ui.js";
const api = globalThis.browser ?? globalThis.chrome;
let t = T();
const $ = (id) => document.getElementById(id);
const call = (m) => Promise.resolve(api.runtime.sendMessage(m)).then((v) => v || { ok: false }, () => ({ ok: false }));      // forme « promesse » : valable pour chrome.* et browser.* (Firefox refuse le rappel)
const fmt = (n) => (n >= 1073741824 ? (n / 1073741824).toFixed(2) + " Go" : n >= 1048576 ? (n / 1048576).toFixed(1) + " Mo" : n >= 1024 ? Math.round(n / 1024) + " Ko" : (n || 0) + " o");
const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
let tab = null, host = "", cfg = null;
const say = (t, cls = "") => { const f = $("msg"); f.textContent = t; f.className = cls; };

document.querySelectorAll("#tabs button").forEach((b) => b.addEventListener("click", () => {
  document.querySelectorAll("#tabs button,section").forEach((e) => e.classList.remove("on"));
  b.classList.add("on"); $("p-" + b.dataset.tab).classList.add("on"); load(b.dataset.tab);
}));

function items(listId, rows, emptyId, emptyTxt) {
  $(listId).innerHTML = rows.map((r, i) => `<li><input type="checkbox" data-i="${i}" aria-label="select"><div class="t"><b title="${esc(r.url)}">${esc(r.label)}</b><small>${esc(r.meta)}</small></div>${r.tag ? `<span class="tag">${esc(r.tag)}</span>` : ""}</li>`).join("");
  $(emptyId).textContent = rows.length ? "" : emptyTxt;
}
const selected = (listId, rows) => [...$(listId).querySelectorAll("input:checked")].map((c) => rows[+c.dataset.i]);
let detRows = [], linkRows = [];

async function load(name) {
  if (name === "det") {
    const r = await call({ type: "detected", tabId: tab.id });
    detRows = (r.items || []).map((x) => ({ url: x.url, label: decodeURIComponent(x.url.split("?")[0].split("/").pop() || x.url), meta: `${x.type || "?"} · ${x.size ? fmt(x.size) : "taille inconnue"}`, tag: x.manifest ? "FLUX" : "MÉDIA" }));
    items("l-det", detRows, "e-det", cfg._perm ? t.noDet : t.detOff); $("n-det").textContent = detRows.length;
  }
  if (name === "links") {
    const r = await call({ type: "links", tabId: tab.id }); const f = $("flt").value.toLowerCase().split(/[\s,]+/).filter(Boolean);
    linkRows = (r.items || []).filter((x) => !f.length || f.some((e) => x.url.toLowerCase().split("?")[0].endsWith(e))).map((x) => ({ url: x.url, label: x.text || x.url.split("/").pop() || x.url, meta: new URL(x.url).hostname }));
    items("l-links", linkRows, "e-links", t.noLinks);
  }
  if (name === "queue") await queue();
  if (name === "set") await settings();
}
async function queue() {
  const r = await call({ type: "native", msg: { cmd: "state" } });
  if (!r.ok) { $("l-queue").innerHTML = ""; $("e-queue").textContent = t.noApp; $("b-qpause").textContent = t.qpause; return; }
  $("s-speed").textContent = fmt(r.speed) + "/s"; $("s-act").textContent = r.counts.active; $("s-day").textContent = fmt(r.caps.today); $("n-q").textContent = r.counts.active + r.counts.queued;
  $("l-queue").innerHTML = r.jobs.map((j) => { const p = j.total ? Math.min(100, (100 * j.done) / j.total) : 0; return `<li><div class="t"><b title="${esc(j.url)}">${esc(j.title || j.url)}</b><small>${esc(j.status)} · ${esc(j.engine)}${j.error ? " · " + esc(j.error) : ""} · ${p.toFixed(0)}%</small><div class="prog"><div style="width:${p}%"></div></div></div>
    ${["active", "starting"].includes(j.status) ? `<button data-a="pause" data-id="${j.id}">❚❚</button>` : ["paused", "error", "queued"].includes(j.status) ? `<button data-a="resume" data-id="${j.id}">▶</button>` : ""}<button data-a="cancel" data-id="${j.id}" aria-label="annuler">✕</button></li>`; }).join("");
  $("e-queue").textContent = r.jobs.length ? "" : t.none;
  $("b-qpause").textContent = r.queue_paused ? t.qresume : t.qpause; $("b-qpause").dataset.p = r.queue_paused ? "0" : "1";
}
$("l-queue").addEventListener("click", async (e) => { const b = e.target.closest("button"); if (!b) return; await call({ type: "native", msg: { cmd: "job", id: b.dataset.id, action: b.dataset.a } }); queue(); });
$("b-qpause").addEventListener("click", async (e) => { await call({ type: "native", msg: { cmd: "queue_pause", paused: e.target.dataset.p === "1" } }); queue(); });
$("b-page").addEventListener("click", async () => {
  const h = host, root = h.split(".").length > 2 ? h.split(".").slice(-2).join(".") : h;       // même règle que le fond (rootOf) pour les cas courants
  let granted = false; try { granted = await api.permissions.request({ permissions: ["cookies"], origins: [`*://*.${root}/*`, `*://${root}/*`] }); } catch {}
  say(t.sending); const r = await call({ type: "page", tab: { url: tab.url, title: tab.title } });
  r.ok ? say(r.cookies ? t.pageSentSession(r.cookies) : t.pageSent, "ok") : say("✗ " + (r.error || t.fail), "err"); setTimeout(queue, 800);
});
$("b-revoke").addEventListener("click", async () => { const r = await call({ type: "revoke" }); say(r.ok ? t.revoked : t.fail, r.ok ? "ok" : "err"); needs(); });
$("b-open").addEventListener("click", () => say(t.openHint));

async function dl(rows, listId) {
  const sel = selected(listId, rows); if (!sel.length) return say(t.pick, "err");
  say(t.sending); const r = await call({ type: "send", urls: sel.map((x) => x.url), referer: tab.url });
  const n = (r.results ? r.results.filter((x) => !x.error).length : 1);
  r.ok ? say(t.sent(n), "ok") : say("✗ " + (r.error || t.fail), "err");
}
$("dl-det").addEventListener("click", () => dl(detRows, "l-det")); $("dl-links").addEventListener("click", () => dl(linkRows, "l-links"));
$("all-det").addEventListener("change", (e) => $("l-det").querySelectorAll("input").forEach((c) => (c.checked = e.target.checked)));
$("all-links").addEventListener("change", (e) => $("l-links").querySelectorAll("input").forEach((c) => (c.checked = e.target.checked)));
$("flt").addEventListener("input", () => load("links"));

async function settings() {
  cfg = (await call({ type: "cfg" })).cfg; cfg._perm = await api.permissions.contains({ permissions: ["webRequest"], origins: ["<all_urls>"] });
  $("s-int").checked = cfg.intercept; $("s-theme").value = cfg.theme || "auto"; $("s-mode").value = cfg.mode; $("s-exts").value = cfg.exts; $("s-excl").value = cfg.exclExts; $("s-sites").value = cfg.disabledSites.join(" "); $("s-min").value = cfg.minSizeMb; $("s-host").textContent = host; $("s-site").checked = !cfg.disabledSites.includes(host);
  $("s-cookie").checked = cfg.cookieSites.includes(host); $("b-perm").disabled = cfg._perm; $("b-perm").textContent = cfg._perm ? t.enabled : t.enable;
  const c = await call({ type: "native", msg: { cmd: "config" } });
  if (c.ok) { $("s-eco").checked = c.config.economy_mode; $("s-prof").innerHTML = Object.keys(c.config.profiles).map((p) => `<option ${p === c.config.network_profile ? "selected" : ""}>${esc(p)}</option>`).join(""); }
}
const setCfg = async (patch) => { await call({ type: "cfg", set: patch }); };
$("s-int").addEventListener("change", (e) => setCfg({ intercept: e.target.checked }));
$("s-theme").addEventListener("change", (e) => { setCfg({ theme: e.target.value }); applyTheme(e.target.value); });
$("s-mode").addEventListener("change", (e) => setCfg({ mode: e.target.value }));
$("s-exts").addEventListener("change", (e) => setCfg({ exts: e.target.value.trim() }));
$("s-excl").addEventListener("change", (e) => setCfg({ exclExts: e.target.value.trim() }));
$("s-sites").addEventListener("change", (e) => setCfg({ disabledSites: e.target.value.split(/[\s,;]+/).map((x) => x.trim().toLowerCase().replace(/^https?:\/\//, "").replace(/\/.*$/, "")).filter(Boolean) }));
$("s-min").addEventListener("change", (e) => setCfg({ minSizeMb: Math.max(0, +e.target.value || 0) }));
$("s-site").addEventListener("change", async (e) => { const s = new Set(cfg.disabledSites); e.target.checked ? s.delete(host) : s.add(host); cfg.disabledSites = [...s]; await setCfg({ disabledSites: cfg.disabledSites }); });
$("s-cookie").addEventListener("change", async (e) => {
  if (e.target.checked && !(await api.permissions.request({ permissions: ["cookies"], origins: [`*://${host}/*`] }))) { e.target.checked = false; return; }
  const s = new Set(cfg.cookieSites); e.target.checked ? s.add(host) : s.delete(host); cfg.cookieSites = [...s]; await setCfg({ cookieSites: cfg.cookieSites });
});
$("s-eco").addEventListener("change", (e) => call({ type: "native", msg: { cmd: "set_config", values: { economy_mode: e.target.checked } } }));
$("s-prof").addEventListener("change", (e) => call({ type: "native", msg: { cmd: "set_config", values: { network_profile: e.target.value } } }));
$("b-perm").addEventListener("click", async () => { if (await api.permissions.request({ permissions: ["webRequest"], origins: ["<all_urls>"] })) { await call({ type: "arm" }); say(t.detOn, "ok"); settings(); } });

const rootOf = (h) => { const p = h.split("."); return p.length > 2 && /^(co|com|org|net|gov|ac|edu)$/.test(p[p.length - 2]) && p[p.length - 1].length === 2 ? p.slice(-3).join(".") : p.slice(-2).join("."); };
let needList = [];
async function needs() {
  const r = await call({ type: "need" }); needList = r.need || [];
  $("need").hidden = !needList.length; $("need-t").textContent = needList.length ? t.needMsg([...new Set(needList.map((n) => n.host))].join(", ")) : "";
}
$("b-need").addEventListener("click", async () => {
  for (const n of needList) { const root = rootOf(n.host); let ok = false; try { ok = await api.permissions.request({ permissions: ["cookies"], origins: [`*://*.${root}/*`, `*://${root}/*`] }); } catch {} if (ok) await call({ type: "allow", host: n.host }); }      // geste utilisateur : une autorisation par site
  await needs(); say(needList.length ? t.needStill : t.needDone, needList.length ? "err" : "ok"); setTimeout(queue, 1200);
});
(async () => {
  [tab] = await api.tabs.query({ active: true, currentWindow: true });
  try { host = new URL(tab.url).hostname; } catch { host = ""; }
  cfg = (await call({ type: "cfg" })).cfg; cfg._perm = await api.permissions.contains({ permissions: ["webRequest"], origins: ["<all_urls>"] });
  t = T(cfg); applyTheme(cfg.theme); applyI18n(t);
  const p = await call({ type: "native", msg: { cmd: "ping", ext: api.runtime.getManifest().version, proto: 2, browser: globalThis.browser ? "firefox" : "chromium" } });
  const EXT_V = api.runtime.getManifest().version, EXT_P = 2; $("ver").textContent = t.verLine(p.ok ? p.version : "—", EXT_V);
  if (p.ok) { const ap = p.proto || 1, bad = ap < EXT_P ? t.compatApp : EXT_P < (p.min_ext_proto || 1) ? t.compatExt : p.version !== EXT_V ? t.compatDiff(p.version, EXT_V) : ""; $("compat").hidden = !bad; $("compat").textContent = bad; }
  $("conn").textContent = p.ok ? t.local + " · v" + p.version : t.offline; $("conn").className = "pill " + (p.ok ? "ok" : "bad");
  if (!p.ok) say(t.noApp, "err");
  needs();
  cfg._perm ? document.querySelector("[data-tab=det]").click() : load("queue");
})();
