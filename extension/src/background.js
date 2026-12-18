// Samory — arrière-plan commun Chromium (service worker) / Firefox (event page).
// Rôles : pont vers l'application locale (messagerie native), interception des téléchargements, détection des médias, menus contextuels.
const api = globalThis.browser ?? globalThis.chrome;
const HOST = "com.hka.samory";
const MEDIA_RE = /\.(m3u8|mpd|mp4|webm|mkv|mp3|m4a|aac|ogg|opus|flac|wav|ts|m4s)(\?|#|$)/i;
const MEDIA_TYPES = /^(video|audio)\/|mpegurl|dash\+xml|x-mpegURL/i;
const DEFAULTS = { intercept: true, minSizeMb: 1, exts: "", disabledSites: [], cookieSites: [] };
const bypass = new Set();               // téléchargements relancés par le navigateur après échec de l'hôte (évite une boucle)
const detected = new Map();             // tabId -> Map(url -> {url,type,size,t})

const P = (fn, ...a) => new Promise((res, rej) => { try { const r = fn(...a, (v) => { const e = api.runtime.lastError; e ? rej(new Error(e.message)) : res(v); }); if (r && r.then) r.then(res, rej); } catch (e) { rej(e); } });
const get = async (k) => ({ ...DEFAULTS, ...((await api.storage.local.get("cfg")).cfg || {}) });
const hostOf = (u) => { try { return new URL(u).hostname; } catch { return ""; } };

// ── pont natif : un port persistant, requêtes corrélées par identifiant ──
let port = null, seq = 0; const pending = new Map();
function ensurePort() {
  if (port) return port;
  port = api.runtime.connectNative(HOST);
  port.onMessage.addListener((m) => { const p = pending.get(m.id); if (p) { pending.delete(m.id); p.res(m); } });
  port.onDisconnect.addListener(() => {
    const err = (api.runtime.lastError && api.runtime.lastError.message) || "hôte natif déconnecté";
    port = null; for (const [, p] of pending) p.res({ ok: false, error: err }); pending.clear();
  });
  return port;
}
function native(msg, timeout = 20000) {
  return new Promise((res) => {
    const id = ++seq; const t = setTimeout(() => { pending.delete(id); res({ ok: false, error: "délai dépassé" }); }, timeout);
    pending.set(id, { res: (m) => { clearTimeout(t); res(m); } });
    try { ensurePort().postMessage({ ...msg, id }); } catch (e) { clearTimeout(t); pending.delete(id); port = null; res({ ok: false, error: String(e.message || e) }); }
  });
}

async function cookieHeader(url) {
  const cfg = await get();
  if (!cfg.cookieSites.includes(hostOf(url)) || !api.cookies) return null;       // opt-in explicite par site
  try { const c = await api.cookies.getAll({ url }); return c.length ? c.map((x) => `${x.name}=${x.value}`).join("; ") : null; } catch { return null; }
}
async function send(urls, extra = {}) {
  const one = urls.length === 1;
  const headers = { ...(extra.referer ? { Referer: extra.referer } : {}) };
  const ck = one ? await cookieHeader(urls[0]) : null; if (ck) headers.Cookie = ck;
  const r = one ? await native({ cmd: "add", url: urls[0], headers, filename: extra.filename, mode: extra.mode }) : await native({ cmd: "add_many", urls, headers, mode: extra.mode });
  badge(r.ok ? "✓" : "!", r.ok ? "#1D7A4C" : "#B3232F");
  return r;
}
function badge(text, color) { try { api.action.setBadgeText({ text }); api.action.setBadgeBackgroundColor({ color }); setTimeout(() => api.action.setBadgeText({ text: "" }), 2500); } catch {} }

// ── interception des téléchargements du navigateur ──
api.downloads.onCreated.addListener(async (item) => {
  try {
    if (bypass.delete(item.url)) return;
    const cfg = await get();
    if (!cfg.intercept || !/^(https?|ftp):/i.test(item.url)) return;
    const h = hostOf(item.url), ref = hostOf(item.referrer || "");
    if (cfg.disabledSites.includes(h) || cfg.disabledSites.includes(ref)) return;
    if (item.fileSize > 0 && item.fileSize < cfg.minSizeMb * 1048576) return;
    const exts = cfg.exts.split(/[\s,]+/).filter(Boolean).map((e) => e.replace(/^\./, "").toLowerCase());
    if (exts.length) { const ext = (item.filename || item.url).split("?")[0].split(".").pop().toLowerCase(); if (!exts.includes(ext)) return; }
    await api.downloads.cancel(item.id); try { await api.downloads.erase({ id: item.id }); } catch {}
    const r = await send([item.finalUrl || item.url], { referer: item.referrer, filename: (item.filename || "").split(/[\\/]/).pop() || undefined });
    if (!r.ok) { bypass.add(item.url); api.downloads.download({ url: item.url }); }       // repli : le navigateur télécharge lui-même
  } catch (e) { /* ne jamais bloquer le navigateur */ }
});

// ── détection des ressources téléchargeables (nécessite la permission optionnelle webRequest) ──
function arm() {
  if (!api.webRequest || arm.done) return; arm.done = true;
  api.webRequest.onHeadersReceived.addListener((d) => {
    if (d.tabId < 0 || d.statusCode >= 400) return;
    const h = Object.fromEntries((d.responseHeaders || []).map((x) => [x.name.toLowerCase(), x.value || ""]));
    const type = (h["content-type"] || "").split(";")[0].trim(), size = parseInt(h["content-length"] || "0", 10);
    const manifest = /mpegurl|dash\+xml/i.test(type) || /\.(m3u8|mpd)(\?|$)/i.test(d.url);
    const media = manifest || MEDIA_TYPES.test(type) || (MEDIA_RE.test(d.url) && size > 100000);
    if (!media || (!manifest && size && size < 50000)) return;
    let m = detected.get(d.tabId); if (!m) detected.set(d.tabId, (m = new Map()));
    if (m.size > 200 || m.has(d.url)) return;
    m.set(d.url, { url: d.url, type, size, manifest, t: Date.now() });
    try { api.action.setBadgeText({ tabId: d.tabId, text: String(m.size) }); api.action.setBadgeBackgroundColor({ color: "#7C614C" }); } catch {}
  }, { urls: ["<all_urls>"] }, ["responseHeaders"]);
  api.tabs.onUpdated.addListener((id, ch) => { if (ch.status === "loading" && ch.url) { detected.delete(id); try { api.action.setBadgeText({ tabId: id, text: "" }); } catch {} } });
  api.tabs.onRemoved.addListener((id) => detected.delete(id));
}
(async () => { try { if (await api.permissions.contains({ permissions: ["webRequest"], origins: ["<all_urls>"] })) arm(); } catch {} })();

// ── menus contextuels ──
api.runtime.onInstalled.addListener(() => {
  const m = (id, title, contexts) => api.contextMenus.create({ id, title, contexts });
  api.contextMenus.removeAll(() => {
    m("link", "Télécharger le lien avec Samory", ["link"]);
    m("media", "Télécharger ce média avec Samory", ["image", "video", "audio"]);
    m("page", "Télécharger le média de cette page (yt-dlp)", ["page"]);
    m("sel", "Télécharger les liens sélectionnés", ["selection"]);
  });
});
api.contextMenus.onClicked.addListener(async (i, tab) => {
  if (i.menuItemId === "link") return send([i.linkUrl], { referer: tab && tab.url });
  if (i.menuItemId === "media") return send([i.srcUrl], { referer: tab && tab.url });
  if (i.menuItemId === "page") return send([i.pageUrl], { mode: "video" });
  if (i.menuItemId === "sel" && tab) { const l = await pageLinks(tab.id, true); if (l.length) send(l.map((x) => x.url), { referer: tab.url }); }
});

async function pageLinks(tabId, selectionOnly) {
  const [r] = await api.scripting.executeScript({ target: { tabId }, args: [!!selectionOnly], func: (sel) => {
    const s = window.getSelection(); const out = new Map();
    for (const a of document.querySelectorAll("a[href],source[src],video[src],audio[src]")) {
      if (sel && !(s && s.rangeCount && s.containsNode(a, true))) continue;
      const u = a.href || a.src; if (/^(https?|ftp):/i.test(u) && !out.has(u)) out.set(u, { url: u, text: (a.textContent || a.getAttribute("title") || "").trim().slice(0, 80) });
    }
    return [...out.values()].slice(0, 1000);
  } });
  return (r && r.result) || [];
}

// ── messages de la popup ──
api.runtime.onMessage.addListener((m, sender, reply) => {
  (async () => {
    switch (m.type) {
      case "native": return native(m.msg);
      case "send": return send(m.urls, m);
      case "detected": return { items: [...(detected.get(m.tabId) || new Map()).values()] };
      case "links": return { items: await pageLinks(m.tabId, false) };
      case "arm": arm(); return { ok: true };
      case "cfg": { const c = await get(); if (m.set) await api.storage.local.set({ cfg: { ...c, ...m.set } }); return { cfg: m.set ? { ...c, ...m.set } : c }; }
    }
    return { ok: false };
  })().then(reply, (e) => reply({ ok: false, error: String(e.message || e) }));
  return true;
});
