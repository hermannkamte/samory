// Samory — arrière-plan commun Chromium (service worker) / Firefox (event page).
// Rôles : pont vers l'application locale (messagerie native), interception des téléchargements, détection des médias, menus contextuels.
import { D, lang } from "./ui.js";
const api = globalThis.browser ?? globalThis.chrome;
const HOST = "com.hka.samory";
const MEDIA_RE = /\.(m3u8|mpd|mp4|webm|mkv|mp3|m4a|aac|ogg|opus|flac|wav|ts|m4s)(\?|#|$)/i;
const MEDIA_TYPES = /^(video|audio)\/|mpegurl|dash\+xml|x-mpegURL/i;
const DEFAULT_EXTS = "bin zip rar 7z tar gz tgz bz2 xz iso img dmg exe msi msix apk pkg deb rpm appimage pdf doc docx xls xlsx ppt pptx odt ods epub mobi csv torrent mp3 flac wav m4a aac ogg opus mp4 mkv avi mov webm wmv m4v jpg jpeg png gif webp bmp tif tiff svg heic psd".split(" ");
const EXT_PROTO = 2, VER = api.runtime.getManifest().version;
const DEFAULTS = { sessionSites: [], intercept: true, mode: "ask", theme: "auto", minSizeMb: 0, exts: "", exclExts: "", exclMime: "text/html application/xhtml+xml", disabledSites: [], cookieSites: [] };
const bypass = new Set();               // téléchargements relancés par le navigateur après échec de l'hôte (évite une boucle)
const detected = new Map();             // tabId -> Map(url -> {url,type,size,t})

const P = (fn, ...a) => new Promise((res, rej) => { try { const r = fn(...a, (v) => { const e = api.runtime.lastError; e ? rej(new Error(e.message)) : res(v); }); if (r && r.then) r.then(res, rej); } catch (e) { rej(e); } });
const get = async (k) => ({ ...DEFAULTS, ...((await api.storage.local.get("cfg")).cfg || {}) });
const tt = (c) => D[lang(c)];
const hostOf = (u) => { try { return new URL(u).hostname; } catch { return ""; } };

// ── pont natif : un port persistant, requêtes corrélées par identifiant ──
let port = null, seq = 0; const pending = new Map();
function ensurePort() {
  if (port) return port;
  port = api.runtime.connectNative(HOST);
  try { port.postMessage({ cmd: "ping", ext: VER, proto: EXT_PROTO, browser: globalThis.browser ? "firefox" : "chromium" }); } catch {}      // l'application note la version de l'extension (compatibilité, mise à jour coordonnée)
  port.onMessage.addListener((m) => { if (m.event === "sessions") { serveSessions(m.items); return; } const p = pending.get(m.id); if (p) { pending.delete(m.id); p.res(m); } });
  port.onDisconnect.addListener((p) => {
    const err = (p && p.error && p.error.message) || (api.runtime.lastError && api.runtime.lastError.message) || "hôte natif déconnecté";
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
// ── vidéo d'une page : la session du navigateur est transmise par l'API officielle `cookies`, avec l'accord de l'utilisateur pour ce site ──
// (aucune lecture de la base de cookies du navigateur : le navigateur reste ouvert ; ce n'est pas un contournement, l'accès est celui du compte de l'utilisateur)
const rootOf = (h) => { const p = h.split("."); return p.length > 2 && /^(co|com|org|net|gov|ac|edu)$/.test(p[p.length - 2]) && p[p.length - 1].length === 2 ? p.slice(-3).join(".") : p.slice(-2).join("."); };
async function pageJar(url) {
  const h = hostOf(url); if (!h || !api.cookies) return [];
  const root = /^[\d.:]+$/.test(h) || h === "localhost" ? h : rootOf(h);
  try {
    if (!(await api.permissions.contains({ permissions: ["cookies"], origins: [`*://*.${root}/*`, `*://${root}/*`] }))) return [];        // pas d'autorisation : aucune session transmise
    const c = await api.cookies.getAll({ domain: root });
    return c.slice(0, 400).map((x) => ({ domain: x.domain, path: x.path, secure: !!x.secure, http: !!x.httpOnly, exp: Math.floor(x.expirationDate || 0), name: x.name, value: x.value }));
  } catch { return []; }
}
// Tâches lancées depuis l'application (lien collé) qui attendent la session du site : si le site est déjà autorisé, la session est envoyée automatiquement ;
// sinon la popup propose « Autoriser et relancer » (un clic, une fois par site).
async function serveSessions(items) {
  const need = [], cfg = await get();
  for (const it of (items || []).slice(0, 10)) {
    const h = hostOf(it.url), allowed = !!h && (cfg.sessionSites || []).includes(rootOf(h));       // jamais d'envoi automatique vers un site que l'utilisateur n'a pas autorisé
    const jar = allowed ? await pageJar(it.url) : [];
    if (jar.length) { const r = await native({ cmd: "job_session", job: it.id, jar }); if (r.ok) { badge("✓", "#1D7A4C"); continue; } }
    need.push({ id: it.id, url: it.url, host: hostOf(it.url) });
  }
  try { await sess().set({ need }); api.action.setBadgeText({ text: need.length ? "!" : "" }); api.action.setBadgeBackgroundColor({ color: "#B7791F" }); } catch {}
  return { need };
}
async function revokeAll() {
  const r = await native({ cmd: "revoke_sessions" }); const c = await get(); await api.storage.local.set({ cfg: { ...c, sessionSites: [] } });
  try { await api.permissions.remove({ permissions: ["cookies"] }); } catch {} try { await sess().set({ need: [] }); api.action.setBadgeText({ text: "" }); } catch {}
  return { ...r, ok: true };
}
const cleanTitle = (s) => String(s || "").replace(/^\(\d+\)\s*/, "").replace(/\s+[-–|]\s+(YouTube|Vimeo|Dailymotion)\s*$/i, "").trim().slice(0, 150);
async function sendPage(tab) {
  const jar = await pageJar(tab.url);
  if (jar.length) { const c = await get(), r = rootOf(hostOf(tab.url)); if (!c.sessionSites.includes(r)) await api.storage.local.set({ cfg: { ...c, sessionSites: [...c.sessionSites, r] } }); }
  const r = await native({ cmd: "add", url: tab.url, mode: "video", title: cleanTitle(tab.title), jar });
  badge(r.ok ? "✓" : "!", r.ok ? "#1D7A4C" : "#B3232F");
  return { ...r, cookies: jar.length };
}
async function send(urls, extra = {}) {
  const one = urls.length === 1;
  const headers = { ...(extra.referer ? { Referer: extra.referer } : {}) };
  const ck = one ? await cookieHeader(urls[0]) : null; if (ck) headers.Cookie = ck;
  const r = one ? await native({ cmd: "add", url: urls[0], headers, filename: extra.filename, mode: extra.mode, force: extra.force }) : await native({ cmd: "add_many", urls, headers, mode: extra.mode });
  badge(r.ok ? "✓" : "!", r.ok ? "#1D7A4C" : "#B3232F");
  return r;
}
function badge(text, color) { try { api.action.setBadgeText({ text }); api.action.setBadgeBackgroundColor({ color }); setTimeout(() => api.action.setBadgeText({ text: "" }), 2500); } catch {} }

// ── interception des téléchargements du navigateur ──
// Seuls les téléchargements que le NAVIGATEUR crée (api.downloads) sont concernés : jamais les ressources d'affichage (images, scripts, polices, flux de lecture).
// Le téléchargement est mis en pause le temps de la décision (le navigateur ne le termine pas pendant la confirmation) :
//   confirmer -> SAMORY · refuser -> le navigateur reprend · annuler -> abandonné. Aucun doublon : un seul des deux télécharge.
const extOf = (item) => { const n = (item.filename || "").split(/[\\/]/).pop(); const src = n.includes(".") ? n : (() => { try { return new URL(item.finalUrl || item.url).pathname.split("/").pop(); } catch { return ""; } })(); return src.includes(".") ? src.split(".").pop().toLowerCase() : ""; };
const list = (v) => String(v || "").split(/[\s,;]+/).filter(Boolean).map((e) => e.replace(/^\./, "").toLowerCase());
const siteMatch = (sites, h) => !!h && sites.some((s) => h === s || h.endsWith("." + s));
function shouldTake(cfg, item) {
  if (!cfg.intercept || !/^(https?|ftp):/i.test(item.url)) return false;
  if (item.byExtensionId) return false;                                            // téléchargement lancé par une extension : jamais détourné
  if (siteMatch(cfg.disabledSites, hostOf(item.url)) || siteMatch(cfg.disabledSites, hostOf(item.referrer || ""))) return false;
  const ext = extOf(item), mime = (item.mime || "").split(";")[0].trim().toLowerCase();
  if (list(cfg.exclExts).includes(ext) || list(cfg.exclMime).includes(mime)) return false;
  const inc = list(cfg.exts); const all = inc.includes("*");
  if (!all && !(ext ? (inc.length ? inc : DEFAULT_EXTS).includes(ext) : /^application\/(?!xhtml)/.test(mime))) return false;      // types non listés : le navigateur s'en charge
  if (item.fileSize > 0 && item.fileSize < cfg.minSizeMb * 1048576) return false;
  return true;
}
const sess = () => api.storage.session || api.storage.local;
const pend = { async all() { return (await sess().get("pend")).pend || {}; }, async set(id, v) { const a = await this.all(); if (v) a[id] = v; else delete a[id]; await sess().set({ pend: a }); } };
async function handoff(item, force) {
  try { const [cur] = await api.downloads.search({ id: item.id }); if (cur && cur.state === "complete") { badge("=", "#7C614C"); return { ok: true, duplicate: "déjà téléchargé par le navigateur" }; } } catch {}      // trop rapide pour être mis en pause : jamais téléchargé deux fois
  const r = await send([item.finalUrl || item.url], { referer: item.referrer, filename: (item.filename || "").split(/[\\/]/).pop() || undefined, force });
  if (!r.ok) { try { await api.downloads.resume(item.id); } catch { bypass.add(item.url); api.downloads.download({ url: item.url }); } return r; }     // SAMORY indisponible : le navigateur reprend le téléchargement normalement
  try { await api.downloads.cancel(item.id); } catch {} try { await api.downloads.erase({ id: item.id }); } catch {}
  if (r.duplicate) badge("=", "#7C614C");                                                    // déjà connu de SAMORY : rien n'est retéléchargé
  return r;
}
api.downloads.onCreated.addListener(async (item) => {
  try {
    if (bypass.delete(item.url)) return;
    const cfg = await get();
    if (!shouldTake(cfg, item)) return;
    try { await api.downloads.pause(item.id); } catch {}
    const [cur] = await api.downloads.search({ id: item.id }); if (!cur || cur.state === "complete") return;     // déjà terminé : on ne touche à rien (pas de doublon)
    if (cfg.mode === "auto") return void handoff(item, false);
    const dup = await native({ cmd: "duplicate", url: item.finalUrl || item.url }, 8000);
    if (!dup.ok) { try { await api.downloads.resume(item.id); } catch {} badge("!", "#B3232F"); return; }       // SAMORY indisponible : aucune fenêtre, le navigateur reprend
    const info = { id: item.id, url: item.finalUrl || item.url, name: (item.filename || "").split(/[\\/]/).pop() || (() => { try { return decodeURIComponent(new URL(item.url).pathname.split("/").pop()); } catch { return item.url; } })(),
      host: hostOf(item.url), size: item.fileSize > 0 ? item.fileSize : item.totalBytes > 0 ? item.totalBytes : 0, ext: extOf(item), mime: item.mime || "", referrer: item.referrer || "", dup: dup.duplicate || "", dupPath: dup.path || "" };
    try { const w = await api.windows.create({ url: api.runtime.getURL("confirm.html?id=" + item.id), type: "popup", width: 580, height: 400, focused: true }); info.win = w.id; }
    catch { try { await api.downloads.resume(item.id); } catch {} return; }              // pas de fenêtre possible : le navigateur reprend (rien n'est perdu)
    await pend.set(item.id, { ...info, item: { id: item.id, url: item.url, finalUrl: item.finalUrl, referrer: item.referrer, filename: item.filename } });
  } catch (e) { console.warn("samory:onCreated", String(e && e.message || e)); }       // ne jamais bloquer le navigateur
});
async function decide(id, action, o = {}) {
  const p = (await pend.all())[id]; if (!p) return { ok: false };
  await pend.set(id, null);
  if (o.remember === "site") { const c = await get(); await api.storage.local.set({ cfg: { ...c, disabledSites: [...new Set([...c.disabledSites, p.host])] } }); }
  if (o.remember === "ext" && p.ext) { const c = await get(); await api.storage.local.set({ cfg: { ...c, exclExts: [...new Set([...list(c.exclExts), p.ext])].join(" ") } }); }
  if (action === "samory") { const r = await handoff(p.item, !!o.force); return { ok: r.ok, duplicate: r.duplicate }; }
  if (action === "browser") { try { await api.downloads.resume(id); } catch {} return { ok: true }; }
  try { await api.downloads.cancel(id); } catch {} try { await api.downloads.erase({ id }); } catch {}                      // annuler
  return { ok: true };
}
api.windows.onRemoved.addListener(async (wid) => { for (const [id, p] of Object.entries(await pend.all())) if (p.win === wid) decide(+id, "browser"); });   // fenêtre fermée sans réponse = le navigateur reprend (seul « Annuler » annule)

// interrupteur immédiat (menu de l'icône) et pastille « OFF »
async function uiState() {
  const c = await get();
  try { api.action.setBadgeText({ text: c.intercept ? "" : "OFF" }); api.action.setBadgeBackgroundColor({ color: "#6C6C72" }); } catch {}
  try { api.contextMenus.update("toggle", { title: tt(c)[c.intercept ? "mOff" : "mOn"] }); } catch {}
}
api.storage.onChanged.addListener((ch, area) => { if (area === "local" && ch.cfg) uiState(); });
uiState();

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
  }, { urls: ["<all_urls>"], types: ["media", "xmlhttprequest", "other"] }, ["responseHeaders"]);      // jamais les pages, scripts, images, styles, polices
  api.tabs.onUpdated.addListener((id, ch) => { if (ch.status === "loading" && ch.url) { detected.delete(id); try { api.action.setBadgeText({ tabId: id, text: "" }); } catch {} } });
  api.tabs.onRemoved.addListener((id) => detected.delete(id));
}
(async () => { try { if (await api.permissions.contains({ permissions: ["webRequest"], origins: ["<all_urls>"] })) arm(); } catch {} })();

// ── menus contextuels ──
api.runtime.onInstalled.addListener(async () => {
  const t = tt(await get()), m = (id, title, contexts) => api.contextMenus.create({ id, title, contexts });
  await Promise.resolve(api.contextMenus.removeAll());
  m("link", t.mLink, ["link"]); m("media", t.mMedia, ["image", "video", "audio"]); m("page", t.mPage, ["page"]); m("sel", t.mSel, ["selection"]); m("toggle", t.mOff, ["action"]); uiState();
});
async function onMenu(i, tab) {
  if (i.menuItemId === "toggle") { const c = await get(); return void api.storage.local.set({ cfg: { ...c, intercept: !c.intercept } }); }
  if (i.menuItemId === "link") return send([i.linkUrl], { referer: tab && tab.url });
  if (i.menuItemId === "media") return send([i.srcUrl], { referer: tab && tab.url });
  if (i.menuItemId === "page") {
    const h = hostOf(i.pageUrl); try { if (h) await api.permissions.request({ permissions: ["cookies"], origins: [`*://*.${rootOf(h)}/*`, `*://${rootOf(h)}/*`] }); } catch {}       // geste utilisateur du menu ; refus = sans session
    return sendPage({ url: i.pageUrl, title: tab && tab.title });
  }
  if (i.menuItemId === "sel" && tab) { const l = await pageLinks(tab.id, true); if (l.length) send(l.map((x) => x.url), { referer: tab.url }); }
}
api.contextMenus.onClicked.addListener(onMenu);
Object.assign(globalThis, { native, send, sendPage, pageJar, serveSessions, rootOf, revokeAll, detected, onMenu, uiState });          // points d'entrée pour les tests de recette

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
      case "page": return sendPage(m.tab);
      case "allow": { const c = await get(); const r = rootOf(String(m.host || "")); if (r && !c.sessionSites.includes(r)) await api.storage.local.set({ cfg: { ...c, sessionSites: [...c.sessionSites, r] } }); return { ok: true }; }
      case "revoke": return revokeAll();
      case "need": { const r = await native({ cmd: "sessions_pending" }); return serveSessions(r.ok ? r.items : []); }
      case "detected": return { items: [...(detected.get(m.tabId) || new Map()).values()] };
      case "links": return { items: await pageLinks(m.tabId, false) };
      case "arm": arm(); return { ok: true };
      case "pending": return { p: (await pend.all())[m.id] || null };
      case "decide": return decide(m.id, m.action, m);
      case "cfg": { const c = await get(); if (m.set) await api.storage.local.set({ cfg: { ...c, ...m.set } }); return { cfg: m.set ? { ...c, ...m.set } : c }; }
    }
    return { ok: false };
  })().then(reply, (e) => reply({ ok: false, error: String(e.message || e) }));
  return true;
});

api.runtime.onStartup.addListener(() => { try { ensurePort(); } catch {} });          // port natif ouvert : l'application peut demander une session sans que la popup soit ouverte
