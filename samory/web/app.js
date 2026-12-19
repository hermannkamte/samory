"use strict";
/* SAMORY — interface locale (proposition D). Toutes les données viennent de l'API du service ; aucune valeur fictive. */
const $ = (s, r = document) => r.querySelector(s);
const SVG = { user: '<circle cx="12" cy="8" r="4"/><path d="M4 21c0-4.4 3.6-7 8-7s8 2.6 8 7"/>', dl: '<path d="M12 3v12m0 0l-4-4m4 4l4-4M4 20h16"/>', pause: '<path d="M8 5v14M16 5v14"/>', play: '<path d="M7 4l13 8-13 8z"/>', x: '<path d="M6 6l12 12M18 6L6 18"/>',
  trash: '<path d="M4 7h16M9 7V4h6v3M6 7l1 13h10l1-13"/>', folder: '<path d="M3 6h6l2 2h10v11H3z"/>', plus: '<path d="M12 5v14M5 12h14"/>', clock: '<circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 2"/>',
  gauge: '<path d="M4 18a9 9 0 1116 0"/><path d="M12 18l4-6"/>', puzzle: '<path d="M9 4h4v3a2 2 0 104 0V4h3v6h-3a2 2 0 100 4h3v6H4V4z"/>', hist: '<path d="M4 12a8 8 0 108-8H8"/><path d="M8 4L4 8M12 8v4l3 2"/>',
  cog: '<circle cx="12" cy="12" r="3"/><path d="M12 2v3M12 19v3M2 12h3M19 12h3M5 5l2 2M17 17l2 2M5 19l2-2M17 7l2-2"/>', net: '<circle cx="12" cy="12" r="9"/><path d="M3 12h18M12 3c3 3 3 15 0 18M12 3c-3 3-3 15 0 18"/>',
  search: '<circle cx="11" cy="11" r="7"/><path d="M20 20l-4-4"/>', link: '<path d="M10 14a4 4 0 005 0l3-3a4 4 0 00-6-5l-1 1M14 10a4 4 0 00-5 0l-3 3a4 4 0 006 5l1-1"/>',
  eco: '<path d="M5 19c0-9 5-14 15-14 0 9-5 14-15 14zM5 19l8-8"/>', list: '<path d="M8 6h13M8 12h13M8 18h13M3 6h.01M3 12h.01M3 18h.01"/>', chev: '<path d="M15 6l-6 6 6 6"/>',
  copy: '<rect x="9" y="9" width="11" height="11" rx="2"/><path d="M5 15V6a2 2 0 012-2h9"/>', up: '<path d="M12 19V5M6 11l6-6 6 6"/>', down: '<path d="M12 5v14M6 13l6 6 6-6"/>',
  open: '<path d="M14 4h6v6M20 4l-9 9M18 14v5H5V6h5"/>', sliders: '<path d="M4 7h10M18 7h2M4 17h2M10 17h10"/><circle cx="16" cy="7" r="2"/><circle cx="8" cy="17" r="2"/>',
  video: '<rect x="3" y="6" width="13" height="12" rx="2"/><path d="M16 10l5-3v10l-5-3"/>', music: '<path d="M9 18V5l11-2v13"/><circle cx="6" cy="18" r="3"/><circle cx="17" cy="16" r="3"/>',
  zip: '<path d="M5 3h10l4 4v14H5z"/><path d="M12 3v8M10 7h2M10 11h2"/>', doc: '<path d="M6 3h8l4 4v14H6z"/><path d="M9 12h6M9 16h6"/>', prog: '<rect x="4" y="5" width="16" height="14" rx="2"/><path d="M8 10l3 2-3 2M13 14h3"/>',
  all: '<path d="M4 6h16M4 12h16M4 18h16"/>', power: '<path d="M12 3v9"/><path d="M6.5 7a8 8 0 1011 0"/>', other: '<circle cx="12" cy="12" r="9"/><path d="M12 8v4M12 16h.01"/>' };
const ic = (n, c = "") => { const s = document.createElementNS("http://www.w3.org/2000/svg", "svg"); s.setAttribute("viewBox", "0 0 24 24"); s.setAttribute("class", "i " + c); s.innerHTML = SVG[n] || ""; return s; };
function h(tag, p, ...kids) {
  const e = document.createElement(tag);
  for (const [k, v] of Object.entries(p || {})) {
    if (v == null || v === false) continue;
    if (k === "class") e.className = v; else if (k.startsWith("on")) e.addEventListener(k.slice(2), v); else if (k === "text") e.textContent = v; else if (k === "disabled") e.disabled = !!v; else e.setAttribute(k, v === true ? "" : v);
  }
  for (const c of kids.flat()) if (c != null && c !== false) e.append(c.nodeType ? c : document.createTextNode(c));
  return e;
}
const EN = { "Ajouter": "Add", "Reprendre": "Resume", "Pause": "Pause", "Annuler": "Cancel", "Dossier": "Folder", "Effacer fin.": "Clear done", "Planifier": "Schedule", "Économie": "Economy", "Limite": "Limit", "Rechercher…": "Search…",
  "Télécharger": "Download", "Options": "Options", "Catégories": "Categories", "Navigation": "Navigation", "Vidéo": "Video", "Audio": "Audio", "Archives": "Archives", "Documents": "Documents", "Programmes": "Programs", "Autres": "Other",
  "Toutes": "All", "Nom": "Name", "Taille": "Size", "Progression": "Progress", "Vitesse": "Speed", "Reste": "Left", "Moteur": "Engine", "État": "State", "Détails": "Details", "Journal": "Log", "Transfert": "Transfer", "Enregistrement": "Saving",
  "Tous": "All", "Actifs": "Active", "En attente": "Waiting", "En pause": "Paused", "Terminés": "Done", "Interrompus": "Failed", "Clair": "Light", "Sombre": "Dark", "Auto": "Auto", "Quitter SAMORY": "Quit SAMORY",
  "Ouvrir": "Open", "Ouvrir le dossier": "Open folder", "Copier le lien": "Copy link", "Copier le chemin": "Copy path", "Priorité +": "Priority +", "Priorité −": "Priority −", "Programmer…": "Schedule…", "Retélécharger": "Download again",
  "Retirer de la liste": "Remove from list", "Supprimer avec le fichier": "Delete with file", "Résolution": "Resolution", "Format": "Format", "Meilleure disponible": "Best available", "Analyser": "Analyze", "Sous-dossier": "Subfolder",
  "Type": "Type", "Vidéo MP4": "Video", "Playlist vidéo": "Video playlist", "Playlist audio": "Audio playlist", "Enregistrer": "Save", "Historique": "History", "Réseau": "Network", "Moteurs": "Engines", "Réglages": "Settings", "Extension": "Extension",
  "Téléchargements": "Downloads", "Débit": "Rate", "Aujourd'hui": "Today", "Actifs / file": "Active / queue" };
let LANG = "fr", T = {};
const _ = s => (LANG === "en" && EN[s]) || s;
const t = (k, d) => T[k] || d || k;

/* ---------- API ---------- */
let TOKEN = sessionStorage.getItem("samory_t") || "";
async function exchange() {            // le lanceur donne un billet à usage unique (30 s) ; le jeton réel ne transite jamais par la ligne de commande
  if (!location.hash.startsWith("#t=")) return;
  const tk = location.hash.slice(3); history.replaceState(null, "", location.pathname);
  const r = await fetch("/api/exchange", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ ticket: tk }) });
  if (r.ok) { TOKEN = (await r.json()).token; sessionStorage.setItem("samory_t", TOKEN); }
}
async function api(path, body, method) {
  const r = await fetch(path, { method: method || (body === undefined ? "GET" : "POST"), headers: { Authorization: "Bearer " + TOKEN, "Content-Type": "application/json" }, body: body === undefined ? undefined : JSON.stringify(body) });
  const j = await r.json().catch(() => ({}));
  if (!r.ok) throw new Error(j.error || r.statusText);
  return j;
}
const post = (p, b) => api(p, b || {});
function toast(msg, bad) { const e = h("div", { class: "toast" + (bad ? " bad" : ""), text: msg }); document.body.append(e); setTimeout(() => e.remove(), bad ? 6000 : 2600); }
const run = async (fn, ok) => { try { const r = await fn(); if (ok) toast(ok); poll(); return r; } catch (e) { toast(e.message, true); } };

/* ---------- formats ---------- */
const nf = new Intl.NumberFormat("fr-FR", { maximumFractionDigits: 1, minimumFractionDigits: 0 });
function human(n) { n = +n || 0; const u = [["Go", 2 ** 30], ["Mo", 2 ** 20], ["Ko", 1024]]; for (const [s, v] of u) if (n >= v) return nf.format(n / v) + " " + (LANG === "fr" ? s : s.replace("o", "B")); return n + " " + (LANG === "fr" ? "o" : "B"); }
const hs = n => n ? human(n) + "/s" : "—";
function dur(s) { if (s == null) return "—"; s = Math.round(s); const hh = Math.floor(s / 3600), m = Math.floor(s % 3600 / 60), ss = s % 60; return hh ? `${hh}:${String(m).padStart(2, "0")}:${String(ss).padStart(2, "0")}` : `${m}:${String(ss).padStart(2, "0")}`; }
const clock = ts => ts ? new Date(ts * 1000).toLocaleString(LANG === "fr" ? "fr-FR" : undefined, { dateStyle: "short", timeStyle: "short" }) : "—";
const ST = { active: ["run", "st_active"], starting: ["run", "st_starting"], queued: ["neutral", "st_queued"], scheduled: ["neutral", "st_scheduled"], paused: ["neutral", "st_paused"], done: ["ok", "st_done"], error: ["bad", "st_error"], cancelled: ["neutral", "st_cancelled"] };
const PHASE = { analyse: "Analyse du lien", connexion: "Connexion", fusion: "Fusion FFmpeg", conversion: "Conversion" };
const CATS = [["all", "Toutes", "all"], ["video", "Vidéo", "video"], ["audio", "Audio", "music"], ["archive", "Archives", "zip"], ["document", "Documents", "doc"], ["program", "Programmes", "prog"], ["other", "Autres", "other"]];

/* ---------- état ---------- */
let S = null, CFG = {}, view = "dl", UI = {}, sel = new Set(), lastSel = null, filter = "all", cat = "all", q = "", sort = ["created", 1], tab = "details", dtab = true, pending = 0;
const COLS = [["name", "Nom", 330, ""], ["size", "Taille", 100, "r col-size"], ["prog", "Progression", 170, ""], ["spd", "Vitesse", 100, "r col-spd"], ["eta", "Reste", 80, "r col-eta"], ["eng", "Moteur", 110, "col-eng"], ["st", "État", 190, ""], ["act", "", 78, "r"]];
const colw = k => (UI.cols && UI.cols[k]) || COLS.find(c => c[0] === k)[2];
let saveT; const saveUI = () => { clearTimeout(saveT); saveT = setTimeout(() => post("/api/config", { ui: UI }).catch(() => {}), 400); };

function applyTheme() {
  const m = CFG.theme || "auto", dark = m === "dark" || (m === "auto" && matchMedia("(prefers-color-scheme: dark)").matches);
  document.documentElement.dataset.theme = dark ? "dark" : "light";
}
matchMedia("(prefers-color-scheme: dark)").addEventListener("change", applyTheme);
function applyLayout() {
  const w = innerWidth, auto = w < 1100, col = UI.collapsed === undefined ? auto : !!UI.collapsed;
  $("#app").classList.toggle("collapsed", col);
  document.documentElement.style.setProperty("--sbw", col ? "64px" : (UI.sbw || 252) + "px");
  document.documentElement.style.setProperty("--dh", (UI.dh || 210) + "px");
}
addEventListener("resize", applyLayout);

/* ---------- barre latérale ---------- */
const NAV = [["dl", "Téléchargements", "dl"], ["hist", "Historique", "hist"], ["net", "Réseau", "net"], ["eng", "Moteurs", "gauge"], ["set", "Réglages", "cog"], ["ext", "Extension", "puzzle"]];
const NAVK = { dl: "nav_dl", hist: "nav_hist", net: "nav_net", eng: "nav_eng", set: "nav_set", ext: "nav_ext" };
function drawSide() {
  const s = $("#side"), c = S ? S.counts : {}, jobs = S ? S.jobs : [];
  const nav = h("nav", { class: "nav" }, NAV.map(([k, l, i]) => h("button", { class: view === k ? "on" : "", title: t(NAVK[k], _(l)), onclick: () => go(k) }, ic(i), h("span", { text: t(NAVK[k], _(l)) }),
    k === "dl" && jobs.length ? h("span", { class: "cnt" + (c.failed ? " alert" : ""), text: String(c.active + c.queued + c.paused || jobs.length) }) : null)));
  const counts = {}; for (const j of jobs) counts[j.cat] = (counts[j.cat] || 0) + 1;
  const cats = h("nav", { class: "nav cats" }, CATS.map(([k, l, i]) => h("button", { class: view === "dl" && cat === k ? "on" : "", title: _(l), onclick: () => { cat = k; go("dl"); } }, ic(i), h("span", { text: _(l) }), h("span", { class: "cnt", text: String(k === "all" ? jobs.length : (counts[k] || 0)) }))));
  const eng = S ? S.engines : {}, ok = S && eng.aria2.available && eng.ytdlp.available;
  const th = h("div", { class: "theme" }, [["auto", "Auto"], ["light", "Clair"], ["dark", "Sombre"]].map(([k, l]) => h("button", { class: (CFG.theme || "auto") === k ? "on" : "", onclick: () => setCfg({ theme: k }) }, t("th_" + k, _(l)))));
  const ver = S ? [`aria2 ${eng.aria2.version || "—"}`, `yt-dlp ${eng.ytdlp.version || "—"}`, `FFmpeg ${S.ffmpeg_version || "—"}`, `deno ${S.deno ? "✓" : "—"}`] : [];
  s.replaceChildren(
    h("div", { class: "brand" }, h("div", { class: "mark", role: "img", "aria-label": "HKA" }, h("i")), h("div", {}, h("div", { class: "brand-t", text: "SAMORY" }), h("div", { class: "brand-s", text: "Download Controller" })),
      h("button", { class: "collapse", title: "Réduire / agrandir le menu (Ctrl+B)", onclick: toggleSide }, ic("chev", "s"))),
    h("div", { class: "nav-h", text: _("Navigation") }), nav, h("div", { class: "nav-h", text: _("Catégories") }), cats,
    h("div", { class: "side-foot" },
      h("div", { class: "live " + (S ? (ok ? "ok" : "warn") : "bad") }, h("span", { class: "dot" }), h("span", { class: "t", text: !S ? "Service injoignable" : ok ? "Moteurs prêts" : "Moteur manquant" })),
      h("div", { class: "side-meta" }, ver.map(v => h("div", { text: v })), h("div", { text: "Local · aucune télémétrie" })), th,
      h("button", { class: "quit", title: _("Quitter SAMORY"), onclick: quit }, ic("power", "s"), h("span", { text: _("Quitter SAMORY") }))));
}
function toggleSide() { UI.collapsed = !$("#app").classList.contains("collapsed"); applyLayout(); saveUI(); }
async function quit() {
  const n = S ? S.counts.active : 0;
  if (n && !confirm(t("quit_msg"))) return;
  try { await post("/api/shutdown"); } catch (e) {}
  document.body.replaceChildren(h("div", { class: "empty", style: "margin-top:20vh" }, h("b", { text: "SAMORY est arrêté." }), "Vous pouvez fermer cette fenêtre."));
  setTimeout(() => window.close(), 400);
}
function go(v) { view = v; sel.clear(); drawSide(); drawView(); if (v === "dl") drawList(); }
async function setCfg(c) { try { CFG = await post("/api/config", c); LANG = CFG.language || "fr"; applyTheme(); if (c.language) { T = await api("/api/i18n"); } drawSide(); drawView(); poll(); } catch (e) { toast(e.message, true); } }

/* ---------- vue Téléchargements ---------- */
let L = {};   // références DOM de la vue
const stateOf = { all: () => true, active: j => ["active", "starting"].includes(j.status), queued: j => ["queued", "scheduled"].includes(j.status), paused: j => j.status === "paused", done: j => j.status === "done", failed: j => ["error", "cancelled"].includes(j.status) };
function drawView() {
  const v = $("#view"); v.replaceChildren(); L = {};
  if (view === "dl") return drawDl(v);
  const page = h("div", { class: "page" }); v.append(page);
  ({ hist: pHist, net: pNet, eng: pEng, set: pSet, ext: pExt })[view](page);
}
function drawDl(v) {
  const tools = [["plus", "Ajouter", () => { L.url.focus(); L.url.select(); }, 0, "p", true], ["play", "Reprendre", () => act("resume"), "sel"], ["pause", "Pause", () => act("pause"), "sel"], ["x", "Annuler", () => act("cancel"), "sel"], "|",
    ["folder", "Dossier", () => openSel("folder"), "sel"], ["trash", "Effacer fin.", () => run(() => post("/api/clear_finished"), "Liste nettoyée")], "|",
    ["clock", "Planifier", e => schedulePop(e.currentTarget), "sel"], ["eco", "Économie", toggleEco, 0, "eco"], ["gauge", "Limite", e => limitPop(e.currentTarget)]];
  L.tb = h("div", { class: "toolbar" }, tools.map(x => x === "|" ? h("span", { class: "vsep" }) : h("button", { class: "tb " + (x[4] === "p" ? "p" : ""), "data-need": x[3] || "", "data-k": x[4] || "", title: _(x[1]), onclick: x[2] }, ic(x[0]), h("span", { text: _(x[1]) }))),
    h("div", { class: "search" }, ic("search", "s"), L.q = h("input", { placeholder: _("Rechercher…"), "aria-label": "Rechercher", oninput: e => { q = e.target.value.toLowerCase(); drawList(); } })));
  L.strip = h("div", { class: "strip" });
  L.url = h("input", { placeholder: "Collez un lien, un magnet ou un flux (Ctrl+V)", "aria-label": "Adresse", onkeydown: e => { if (e.key === "Enter") addUrl(); } });
  L.opt = h("button", { class: "btn", title: "Qualité, résolution et format", onclick: e => optPop(e.currentTarget) }, ic("sliders", "s"), _("Options"));
  L.chips = h("div", { class: "chips" });
  L.wrap = h("div", { class: "listwrap" });
  L.split = h("div", { class: "hsplit" }); dragger(L.split, "y", d => { UI.dh = Math.max(60, Math.min(innerHeight - 260, (UI.dh || 210) - d)); applyLayout(); }, saveUI);
  L.detail = h("div", { class: "detail" });
  v.append(L.tb, L.strip, h("div", { class: "urlbar" }, h("div", { class: "field" }, ic("link", "s"), L.url), L.opt, h("button", { class: "btn primary", onclick: addUrl }, _("Télécharger"))), L.chips, L.wrap, L.split, L.detail);
  drawList(); drawStrip(); drawChips(); drawDetail(); updateTb();
}
let OPT = { mode: "auto", quality: "", fmt: "", sub: "", info: null };
async function addUrl() {
  const raw = L.url.value.trim(); if (!raw) return L.url.focus();
  const urls = raw.split(/\s+/).filter(Boolean), body = { mode: OPT.mode, quality: OPT.quality || null, fmt: OPT.fmt || null, dest_sub: OPT.sub || null };
  try {
    const r = urls.length > 1 ? (await post("/api/add_many", { ...body, urls })).results : [await post("/api/add", { ...body, url: urls[0] })];
    const bad = r.find(x => x.error); if (bad) throw new Error(bad.error);
    const dup = r.find(x => x.duplicate);
    L.url.value = ""; toast(dup ? t("dup") + dup.duplicate : `${r.length} ${r.length > 1 ? "téléchargements ajoutés" : "téléchargement ajouté"}`); poll();
  } catch (e) { toast(e.message, true); }
}
function drawStrip() {
  if (!L.strip || !S) return;
  const c = S.counts, caps = S.caps, e = S.effective, sp = S.series;
  const mini = (title, icn, val, unit, sub) => h("div", { class: "mini" }, h("div", { class: "k-top" }, ic(icn, "s"), title), h("div", { class: "mv" }, val, unit ? h("small", { text: unit }) : null), h("div", { class: "k-s", text: sub, title: sub }));
  const sv = (S.speed / 1048576), day = caps.today / 1073741824;
  const path = () => { const n = sp.length; if (n < 2) return ""; const mx = Math.max(...sp, 1); return sp.map((v, i) => `${i ? "L" : "M"}${(i / (n - 1) * 300).toFixed(1)} ${(42 - v / mx * 38).toFixed(1)}`).join(" "); };
  const d = path();
  L.strip.replaceChildren(
    mini(_("Vitesse"), "gauge", nf.format(sv), "Mo/s", `moy. ${nf.format(S.avg_speed / 1048576)} · pic ${nf.format(S.peak / 1048576)}`),
    mini(_("Actifs / file"), "list", `${c.active} / ${c.queued}`, "", `${c.paused} pause · ${c.failed} interrompu${c.failed > 1 ? "s" : ""}`),
    mini(_("Aujourd'hui"), "net", nf.format(day), "Go", caps.daily_cap ? `sur ${nf.format(caps.daily_cap / 1073741824)} Go · mois ${nf.format(caps.month / 1073741824)}${caps.monthly_cap ? "/" + nf.format(caps.monthly_cap / 1073741824) : ""}` : `aucun plafond · mois ${nf.format(caps.month / 1073741824)} Go`),
    mini(_("Économie"), "eco", CFG.economy_mode || e.economy ? "On" : "Off", "", `profil ${CFG.network_profile || "normal"} · limite ${e.speed_limit_kbps ? e.speed_limit_kbps + " Ko/s" : "—"}`),
    h("div", { class: "mini spark" }, h("div", { class: "k-top", text: `${_("Débit")} · ${S.series_secs >= 60 ? Math.round(S.series_secs / 60) + " min" : S.series_secs + " s"} (mesuré)` }),
      (() => { const s = document.createElementNS("http://www.w3.org/2000/svg", "svg"); s.setAttribute("viewBox", "0 0 300 46"); s.setAttribute("preserveAspectRatio", "none");
        s.innerHTML = d ? `<path d="${d} L300 46 L0 46Z" fill="var(--accent-soft)"/><path d="${d}" fill="none" stroke="var(--accent)" stroke-width="1.6" vector-effect="non-scaling-stroke"/>` : ""; return s; })()));
}
function drawChips() {
  if (!L.chips || !S) return; const c = S.counts, total = S.jobs.length;
  const items = [["all", "Tous", total], ["active", "Actifs", c.active], ["queued", "En attente", c.queued], ["paused", "En pause", c.paused], ["done", "Terminés", c.done], ["failed", "Interrompus", c.failed]];
  L.chips.replaceChildren(...items.map(([k, l, n]) => h("button", { class: "chip" + (filter === k ? " on" : ""), onclick: () => { filter = k; drawChips(); drawList(); } }, t("f_" + (k === "queued" ? "queue" : k === "failed" ? "fail" : k), _(l)), h("b", { text: String(n) }))));
}
function visible() {
  let a = S ? S.jobs.filter(stateOf[filter]) : [];
  if (cat !== "all") a = a.filter(j => j.cat === cat);
  if (q) a = a.filter(j => ((j.title || "") + " " + j.url).toLowerCase().includes(q));
  const [k, dir] = sort, key = { name: j => (j.title || j.url).toLowerCase(), size: j => j.total || 0, prog: j => j.total ? j.done / j.total : 0, spd: j => j.speed || 0, eta: j => j.eta ?? 1e12, eng: j => j.engine, st: j => j.status, created: j => j.created }[k] || (j => j.created);
  return a.slice().sort((x, y) => (key(x) > key(y) ? 1 : key(x) < key(y) ? -1 : 0) * dir);
}
const rows = new Map();
function drawList() {
  if (!L.wrap) return;
  if (!L.table) {
    L.table = h("table", {}, h("colgroup", {}, COLS.map(c => h("col", { "data-k": c[0], class: c[3].replace(/\br\b/, "").trim() }))), h("thead", {}, h("tr", {}, COLS.map(([k, l, , cls]) => h("th", { class: cls, "data-k": k, onclick: ev => { if (ev.target.classList.contains("rz") || k === "act") return; sort = [k, sort[0] === k ? -sort[1] : 1]; drawList(); } }, _(l) + (sort[0] === k ? (sort[1] > 0 ? " ↑" : " ↓") : ""), k === "act" ? null : h("span", { class: "rz", title: "Glisser pour redimensionner · double-clic : taille d'origine" }))))), L.tbody = h("tbody"));
    L.table.querySelectorAll(".rz").forEach(rz => { const k = rz.parentNode.dataset.k; dragger(rz, "x", d => { UI.cols = { ...(UI.cols || {}), [k]: Math.max(50, colw(k) + d) }; sizeCols(); }, saveUI); rz.addEventListener("dblclick", () => { if (UI.cols) delete UI.cols[k]; sizeCols(); saveUI(); }); });
    L.empty = h("div", { class: "empty" }, h("b", { text: "Aucun téléchargement" }), "Collez une adresse ci-dessus, ou utilisez l'extension du navigateur.");
    L.wrap.replaceChildren(L.table, L.empty); sizeCols();
  }
  L.table.querySelectorAll("th").forEach(th => { const k = th.dataset.k, c = COLS.find(x => x[0] === k); th.classList.toggle("sorted", sort[0] === k); th.firstChild.textContent = _(c[1]) + (sort[0] === k ? (sort[1] > 0 ? " ↑" : " ↓") : ""); });
  const list = visible(), ids = new Set(list.map(j => j.id));
  for (const [id, tr] of rows) if (!ids.has(id)) { tr.remove(); rows.delete(id); }
  let prev = null;
  list.forEach(j => { let r = rows.get(j.id); if (!r) { r = mkRow(j); rows.set(j.id, r.tr); r = r.tr; } fillRow(r, j); const want = prev ? prev.nextSibling : L.tbody.firstChild; if (want !== r) L.tbody.insertBefore(r, want); prev = r; });
  L.empty.style.display = list.length ? "none" : ""; L.table.style.display = list.length ? "" : "none";
  if (!list.length && S && S.jobs.length) L.empty.firstChild.textContent = "Aucun résultat pour ce filtre";
  else L.empty.firstChild.textContent = t("empty", "Aucun téléchargement").split(".")[0];
}
function sizeCols() { L.table.querySelectorAll("col").forEach(c => c.style.width = colw(c.dataset.k) + "px"); L.table.style.minWidth = "520px"; }
function mkRow(j) {
  const tr = h("tr", { "data-id": j.id }); const td = (k, cls) => { const e = h("td", { class: cls || "" }); tr.append(e); return e; };
  tr.c = { name: td("name", "name"), size: td("", "r col-size"), prog: td(), spd: td("", "r col-spd"), eta: td("", "r col-eta"), eng: td("", "col-eng"), st: td(), act: td("", "r") };
  tr.c.prog.append(h("div", { class: "pg" }, tr.bar = h("div", { class: "bar" }, h("i")), tr.pct = h("span"))); tr.c.st.append(tr.pill = h("span", { class: "pill" })); tr.c.eng.append(tr.tag = h("span", { class: "tag" }));
  tr.addEventListener("click", e => { if (e.target.closest(".rowbtn")) return; pick(j.id, e); });
  tr.addEventListener("dblclick", () => { const x = job(j.id); if (x && x.status === "done") run(() => post(`/api/job/${j.id}/open`, { what: "file" })); });
  tr.addEventListener("contextmenu", e => { e.preventDefault(); if (!sel.has(j.id)) { sel = new Set([j.id]); lastSel = j.id; markSel(); } ctxMenu(e.clientX, e.clientY, j.id); });
  return { tr };
}
const job = id => S && S.jobs.find(j => j.id === id);
function dname(j) { if (j.title) return j.title; try { const u = new URL(j.url); if (j.engine === "ytdlp") return u.hostname.replace(/^www\./, "") + " — " + _("vidéo en cours d'analyse"); const p = u.pathname.split("/").filter(Boolean).pop(); return p ? decodeURIComponent(p) : j.url; } catch (e) { return j.url; } }
function fillRow(tr, j) {
  const [k, key] = ST[j.status] || ["neutral", ""], p = j.total ? Math.min(1, j.done / j.total) : (j.status === "done" ? 1 : 0), live = ["active", "starting"].includes(j.status);
  tr.c.name.textContent = dname(j); tr.c.name.title = (j.title || "") + "\n" + j.url;
  tr.c.size.textContent = j.total ? human(j.total) : (j.est_size ? "≈ " + human(j.est_size) : "—");
  tr.bar.className = "bar " + ({ done: "ok", error: "bad", paused: "neutral", queued: "neutral", scheduled: "neutral" }[j.status] || (j.phase === "fusion" || j.phase === "conversion" ? "warn" : "")); tr.bar.firstChild.style.width = (p * 100) + "%";
  tr.pct.textContent = j.total || j.status === "done" ? Math.round(p * 100) + "%" : "—";
  tr.c.spd.textContent = live ? hs(j.speed) : "—"; tr.c.eta.textContent = live && j.eta != null ? dur(j.eta) : "—";
  tr.tag.textContent = (j.engine === "aria2" ? "ARIA2" : "YT-DLP") + (live && j.engine === "aria2" && j.conns ? ` · ${j.conns} CONN.` : "");
  let label = t(key, j.status), cls = k;
  if (live && PHASE[j.phase] && (j.phase !== "telechargement" || !j.total)) label = PHASE[j.phase] + (j.phase === "fusion" || j.phase === "conversion" ? "" : ""), cls = j.phase === "fusion" || j.phase === "conversion" ? "warn" : k;
  if (j.status === "scheduled" && j.start_at) label = "Programmé " + new Date(j.start_at * 1000).toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" });
  if (j.status === "error") label = "Erreur : " + (j.error || ""), tr.c.st.title = j.error;
  else tr.c.st.title = (j.reason || "") + (j.detail && live ? " — " + j.detail : "");
  tr.pill.className = "pill " + cls; tr.pill.textContent = label; tr.pill.style.maxWidth = "100%"; tr.pill.style.overflow = "hidden"; tr.pill.style.textOverflow = "ellipsis";
  tr.classList.toggle("sel", sel.has(j.id));
  const sig = j.status + (j.err_kind || ""); if (tr.sig !== sig) { tr.sig = sig; const b = [];
    tr.pill.style.cursor = j.err_kind ? "pointer" : ""; tr.pill.onclick = j.err_kind ? () => sessionDialog(j) : null;
    if (j.status === "error" && j.err_kind) b.push(["user", j.err_kind === "auth" ? "Utiliser ma session de navigateur…" : "Choisir un autre navigateur…", () => sessionDialog(j)]);
    if (live) b.push(["pause", "Pause", () => act1(j.id, "pause")]); else if (["paused", "error", "cancelled"].includes(j.status)) b.push(["play", "Reprendre", () => act1(j.id, "resume")]); else if (j.status === "done") b.push(["folder", "Ouvrir le dossier", () => run(() => post(`/api/job/${j.id}/open`, { what: "folder" }))]);
    b.push(["x", ["done", "error", "cancelled"].includes(j.status) ? "Retirer de la liste" : "Annuler", () => act1(j.id, ["done", "error", "cancelled"].includes(j.status) ? "remove" : "cancel")]);
    tr.c.act.replaceChildren(...b.map(([i, tt, f]) => h("button", { class: "rowbtn", title: _(tt), "aria-label": _(tt), onclick: f }, ic(i, "s")))); }
}
const act1 = (id, a, body) => run(() => post(`/api/job/${id}/${a}`, body));
function act(a) { for (const id of sel) act1(id, a); }
function openSel(what) { const id = [...sel][0]; if (id) run(() => post(`/api/job/${id}/open`, { what })); }
function pick(id, e) {
  if (e.shiftKey && lastSel) { const ids = visible().map(j => j.id), a = ids.indexOf(lastSel), b = ids.indexOf(id); if (a >= 0 && b >= 0) sel = new Set(ids.slice(Math.min(a, b), Math.max(a, b) + 1)); }
  else if (e.ctrlKey || e.metaKey) { sel.has(id) ? sel.delete(id) : sel.add(id); lastSel = id; } else { sel = new Set([id]); lastSel = id; }
  markSel(); drawDetail(); updateTb();
}
function markSel() { rows.forEach((tr, id) => tr.classList.toggle("sel", sel.has(id))); }
function updateTb() {
  if (!L.tb || !S) return; const one = [...sel].map(job).filter(Boolean);
  L.tb.querySelectorAll(".tb").forEach(b => { if (b.dataset.need === "sel") b.disabled = !one.length; if (b.dataset.k === "eco") b.classList.toggle("on", !!CFG.economy_mode); });
}
async function toggleEco() { await setCfg({ economy_mode: !CFG.economy_mode }); toast(CFG.economy_mode ? "Mode économique activé (480p, débit réduit)" : "Mode économique désactivé"); }

/* panneau de détail */
function drawDetail() {
  if (!L.detail) return; const j = [...sel].length === 1 ? job([...sel][0]) : null;
  const tabs = h("div", { class: "tabs" }, [["details", "Détails"], ["log", "Journal"]].map(([k, l]) => h("button", { class: tab === k ? "on" : "", onclick: () => { tab = k; drawDetail(); } }, _(l))), h("span", { class: "hide faint", style: "font-size:11.5px;padding-right:6px", text: j ? "" : "Sélectionnez un téléchargement" }));
  const body = h("div", { class: "dbody" });
  if (j && tab === "details") {
    const pc = j.total ? j.done / j.total : 0;
    let seg;
    if (j.bitmap && j.bitmap.length) seg = h("div", { class: "seg" }, j.bitmap.map(v => h("i", {}, h("b", { style: `opacity:${v}` }))));
    else seg = h("div", { class: "seg solid" }, h("i", {}, h("b", { style: `width:${pc * 100}%;opacity:1;right:auto` })));
    const full = j.bitmap ? j.bitmap.filter(v => v >= .99).length : 0;
    body.append(h("div", { class: "dgrid" },
      h("div", {}, h("div", { class: "label", text: dname(j) }), h("div", { class: "mono muted", style: "margin:6px 0;overflow-wrap:anywhere", text: j.url }), seg,
        h("div", { class: "muted", text: [j.bitmap ? `${full}/${j.bitmap.length} blocs complets` : "", j.engine === "aria2" ? "aria2" : "yt-dlp", j.conns ? j.conns + " connexions" : "", j.reason, j.engine === "aria2" ? "reprise possible" : ""].filter(Boolean).join(" · ") })),
      h("div", {}, h("div", { class: "label", text: _("Transfert") }), h("div", { class: "l" }, "Reçu ", h("b", { text: human(j.done) }), j.total ? " / " + human(j.total) : "", h("br"), "Vitesse ", h("b", { text: hs(j.speed) }), j.avg_speed ? " · moy. " + hs(j.avg_speed) : "", h("br"), "Reste ", h("b", { text: j.eta != null ? dur(j.eta) : "—" }))),
      h("div", {}, h("div", { class: "label", text: _("Enregistrement") }), h("div", { class: "l" }, j.path || j.dest, h("br"), "SHA-256 : ", h("span", { class: j.checksum ? "ok-t" : "muted", text: j.checksum ? "vérifié à la fin" : "non fournie" }), h("br"),
        "Ajouté " + clock(j.created), j.quality || j.fmt ? h("br") : null, j.quality || j.fmt ? `Choix : ${j.quality ? j.quality + "p max" : "meilleure"}${j.fmt ? " · " + j.fmt : ""}` : null))));
  } else if (j) {
    const lg = j.log || []; body.append(h("div", { class: "logl" }, lg.length ? lg.slice().reverse().map(([ts, m]) => h("div", {}, h("span", { text: new Date(ts * 1000).toLocaleTimeString() }), m)) : h("div", { class: "muted", text: "Aucun évènement" })));
  } else if (sel.size > 1) body.append(h("div", { class: "muted", text: `${sel.size} téléchargements sélectionnés` }));
  L.detail.replaceChildren(tabs, body);
}

/* barre d'état */
function drawStatus() {
  const e = $("#status"); if (!S) { e.replaceChildren(h("span", { text: "● Service injoignable" })); return; }
  const c = S.counts, caps = S.caps, eng = S.engines, ct = CFG.theme || "auto";
  e.replaceChildren(...[h("span", { text: `● ${c.active} actif${c.active > 1 ? "s" : ""}` }), h("span", { text: `↓ ${hs(S.speed)}` }),
    h("span", { text: `Aujourd'hui ${human(caps.today)}${caps.daily_cap ? " / " + human(caps.daily_cap) : ""}` }), S.queue_paused ? h("span", { class: "warn-t", text: "File en pause" }) : null,
    h("span", { class: "sp", text: `Thème : ${ct === "auto" ? "Auto (suit Windows)" : ct === "dark" ? "Sombre" : "Clair"} · aria2 ${eng.aria2.version || "—"} · yt-dlp ${eng.ytdlp.version || "—"} · FFmpeg ${S.ffmpeg_version || "—"}` })].filter(Boolean));
}

/* ---------- fenêtres flottantes ---------- */
let popEl = null;
function closePop() { popEl && popEl.remove(); popEl = null; $("#ctx") && $("#ctx").remove(); }
document.addEventListener("mousedown", e => { if (popEl && !popEl.contains(e.target) && !e.target.closest("[data-pop]")) closePop(); if ($("#ctx") && !$("#ctx").contains(e.target)) $("#ctx").remove(); });
document.addEventListener("keydown", e => { if (e.key === "Escape") closePop(); });
function floating(anchor, content, align) {
  closePop(); const r = anchor.getBoundingClientRect(); popEl = h("div", { class: "pop", style: "position:fixed;visibility:hidden" }, content); document.body.append(popEl);
  const w = popEl.offsetWidth, hh = popEl.offsetHeight; let x = align === "right" ? r.right - w : r.left, y = r.bottom + 6; x = Math.max(8, Math.min(innerWidth - w - 8, x)); if (y + hh > innerHeight - 8) y = Math.max(8, r.top - hh - 6);
  popEl.style.left = x + "px"; popEl.style.top = y + "px"; popEl.style.visibility = ""; return popEl;
}
const heights = [2160, 1440, 1080, 720, 480, 360, 240];
function optPop(anchor) {
  anchor.dataset.pop = 1; const video = () => OPT.mode.endsWith("audio") ? false : true;
  const draw = () => {
    const vid = video(), fm = vid ? ["mp4", "mkv", "webm"] : ["mp3", "m4a", "opus", "flac", "wav"], inf = OPT.info, hs_ = inf && inf.heights && inf.heights.length ? inf.heights : heights;
    const modes = [["auto", "Auto"], ["video", "Vidéo MP4"], ["audio", "Audio"], ["playlist_video", "Playlist vidéo"], ["playlist_audio", "Playlist audio"]];
    const box = h("div", { style: "display:flex;flex-direction:column;gap:10px;width:min(430px,86vw)" },
      h("div", { class: "label", text: _("Type") }), h("div", { class: "seg3" }, modes.map(([k, l]) => h("button", { class: OPT.mode === k ? "on" : "", onclick: () => { OPT.mode = k; OPT.fmt = ""; OPT.quality = ""; draw(); } }, k === "audio" ? t("mode_audio", "Audio MP3").replace(" MP3", "") : _(l)))),
      h("div", { class: "row" }, h("label", { class: "lab", style: "flex-basis:110px", text: _("Résolution") }), h("select", { class: "inp", disabled: !vid || OPT.mode === "auto" && false, onchange: e => OPT.quality = e.target.value },
        h("option", { value: "", text: _("Meilleure disponible") }), hs_.filter(x => x).map(x => h("option", { value: x, selected: String(OPT.quality) === String(x), text: (inf && inf.heights && inf.heights.length ? "" : "max. ") + x + "p" })))),
      h("div", { class: "row" }, h("label", { class: "lab", style: "flex-basis:110px", text: _("Format") }), h("select", { class: "inp", onchange: e => OPT.fmt = e.target.value }, h("option", { value: "", text: vid ? "MP4 (par défaut)" : "MP3 (par défaut)" }), fm.map(x => h("option", { value: x, selected: OPT.fmt === x, text: x.toUpperCase() })))),
      h("div", { class: "row" }, h("label", { class: "lab", style: "flex-basis:110px", text: _("Sous-dossier") }), h("input", { class: "inp", value: OPT.sub, placeholder: "(facultatif)", oninput: e => OPT.sub = e.target.value })),
      inf ? h("div", { class: "hint", text: `${inf.title || ""}${inf.duration ? " · " + dur(inf.duration) : ""}${inf.extractor ? " · " + inf.extractor : ""}${inf.heights && inf.heights.length ? " — résolutions réelles : " + inf.heights.map(x => x + "p").join(", ") : ""}` }) : h("div", { class: "hint", text: "S'applique aux médias (yt-dlp). « Analyser » lit les résolutions réellement proposées par la source, sans rien télécharger." }),
      h("div", { class: "actions" }, h("button", { class: "btn sm", onclick: async e => { const u = L.url.value.trim().split(/\s+/)[0]; if (!u) return toast("Collez d'abord un lien", true); e.currentTarget.classList.add("busy"); try { OPT.info = await api("/api/formats?url=" + encodeURIComponent(u)); OPT.quality = ""; draw(); } catch (er) { toast(er.message, true); draw(); } } }, ic("search", "s"), _("Analyser")),
        h("button", { class: "btn sm ghost", onclick: () => { OPT = { mode: "auto", quality: "", fmt: "", sub: "", info: null }; draw(); } }, "Réinitialiser"), h("button", { class: "btn sm primary", style: "margin-left:auto", onclick: closePop }, "OK")));
    if (popEl) popEl.replaceChildren(box); else floating(anchor, box, "right");
  };
  closePop(); draw();
}
function limitPop(anchor) {
  anchor.dataset.pop = 1; const inp = h("input", { class: "inp", type: "number", min: 0, value: CFG.speed_limit_kbps || 0, style: "width:110px" });
  floating(anchor, h("div", { style: "display:flex;flex-direction:column;gap:10px;width:260px" }, h("div", { class: "label", text: "Limite de vitesse (Ko/s)" }), inp, h("div", { class: "hint", text: "0 = illimité. S'applique à tous les téléchargements." }),
    h("button", { class: "btn sm primary", onclick: async () => { await setCfg({ speed_limit_kbps: Math.max(0, +inp.value || 0) }); closePop(); toast("Limite enregistrée"); } }, "Appliquer")));
}
function schedulePop(anchor) {
  anchor.dataset.pop = 1; const d = new Date(Date.now() + 3600e3); d.setMinutes(0, 0, 0); const loc = new Date(d - d.getTimezoneOffset() * 60000).toISOString().slice(0, 16), inp = h("input", { class: "inp", type: "datetime-local", value: loc });
  floating(anchor, h("div", { style: "display:flex;flex-direction:column;gap:10px;width:270px" }, h("div", { class: "label", text: "Démarrer à" }), inp,
    h("div", { class: "actions" }, h("button", { class: "btn sm primary", onclick: () => { const ts = new Date(inp.value).getTime() / 1000; if (!ts) return; for (const id of sel) act1(id, "schedule", { start_at: ts }); closePop(); toast("Téléchargement programmé"); } }, "Programmer"),
      h("button", { class: "btn sm", onclick: () => { for (const id of sel) act1(id, "schedule", { start_at: null }); closePop(); } }, "Retirer l'horaire"))));
}

/* menu contextuel */
function ctxMenu(x, y, id) {
  closePop(); const j = job(id); if (!j) return; const many = sel.size > 1, done = j.status === "done", live = ["active", "starting"].includes(j.status), fin = ["done", "error", "cancelled"].includes(j.status);
  const it = (icn, label, fn, o = {}) => o.sep ? h("hr") : h("button", { class: o.danger ? "danger" : "", disabled: o.off, onclick: () => { $("#ctx").remove(); fn(); } }, ic(icn, "s"), label, o.kbd ? h("kbd", { text: o.kbd }) : null);
  const all = f => () => sel.forEach(f);
  const m = h("div", { class: "menu", id: "ctx" },
    it("open", _("Ouvrir"), () => openSel("file"), { off: !done || many, kbd: "Entrée" }), it("folder", _("Ouvrir le dossier"), () => openSel("folder"), { off: many }), it("copy", _("Copier le lien"), () => copy([...sel].map(i => job(i).url).join("\n"))),
    it("copy", _("Copier le chemin"), () => copy(j.path), { off: !j.path || many }), it("", "", null, { sep: 1 }),
    live ? it("pause", _("Pause"), all(i => act1(i, "pause")), { kbd: "Espace" }) : it("play", _("Reprendre"), all(i => act1(i, "resume")), { off: fin && j.status === "done", kbd: "Espace" }),
    it("up", _("Priorité +"), all(i => act1(i, "priority", { priority: (job(i).priority || 0) + 1 })), { off: fin }), it("down", _("Priorité −"), all(i => act1(i, "priority", { priority: (job(i).priority || 0) - 1 })), { off: fin }),
    it("clock", _("Programmer…"), () => schedulePop(rows.get(id) || document.body), { off: fin }), it("dl", _("Retélécharger"), () => redo(j), { off: !fin || many }), it("", "", null, { sep: 1 }),
    it("x", live || !fin ? _("Annuler") : _("Retirer de la liste"), all(i => act1(i, fin ? "remove" : "cancel")), { kbd: "Suppr" }),
    it("trash", _("Supprimer avec le fichier"), () => { if (confirm("Supprimer aussi le fichier du disque ?")) sel.forEach(i => act1(i, "remove", { delete_file: true })); }, { danger: 1, off: !done && !j.path }));
  document.body.append(m); const w = m.offsetWidth, hh = m.offsetHeight; m.style.left = Math.min(x, innerWidth - w - 8) + "px"; m.style.top = Math.min(y, innerHeight - hh - 8) + "px";
}
function copy(s) { navigator.clipboard.writeText(s).then(() => toast("Copié"), () => toast("Copie impossible", true)); }
function redo(j) { run(() => post("/api/add", { url: j.url, mode: j.mode === "file" ? "auto" : j.mode, quality: j.quality, fmt: j.fmt, force: true }), "Relancé"); }

/* redimensionnement par glisser */
function dragger(el, axis, onmove, onend) {
  el.addEventListener("pointerdown", e => { e.preventDefault(); e.stopPropagation(); el.setPointerCapture(e.pointerId); el.classList.add("drag"); let last = axis === "x" ? e.clientX : e.clientY;
    const mv = ev => { const p = axis === "x" ? ev.clientX : ev.clientY; onmove(p - last); last = p; }, up = () => { el.classList.remove("drag"); el.removeEventListener("pointermove", mv); el.removeEventListener("pointerup", up); onend && onend(); };
    el.addEventListener("pointermove", mv); el.addEventListener("pointerup", up); });
}

/* ---------- autres vues ---------- */
const card = (title, ...body) => h("div", { class: "card" }, h("div", { class: "card-h" }, h("h2", { text: title })), h("div", { class: "card-b" }, body));
const head = (title, lead) => [h("h1", { text: title }), h("p", { class: "lead", text: lead || "" })];
async function pHist(p) {
  p.append(...head(t("nav_hist", "Historique"), "Fichiers réellement téléchargés par SAMORY."));
  const hist = (await api("/api/history")).history, body = h("div");
  const draw = () => body.replaceChildren(hist.length ? h("table", { class: "plain" }, h("thead", {}, h("tr", {}, ["Date", "Nom", "Taille", "Moteur", ""].map(x => h("th", { text: x })))),
    h("tbody", {}, hist.map(e => h("tr", {}, h("td", { text: e.time }), h("td", { class: "name", title: e.path, text: e.title }), h("td", { text: human(e.size) }), h("td", {}, h("span", { class: "tag", text: e.engine.toUpperCase() })),
      h("td", { class: "r" }, h("button", { class: "rowbtn", title: "Retélécharger", onclick: () => run(() => post("/api/add", { url: e.url, mode: e.mode === "file" ? "auto" : e.mode, force: true }), "Relancé") }, ic("dl", "s")),
        h("button", { class: "rowbtn", title: "Copier le lien", onclick: () => copy(e.url) }, ic("copy", "s"))))))) : h("div", { class: "empty", text: t("hist_empty", "Aucun historique") }));
  draw(); p.append(h("div", { class: "card" }, h("div", { class: "card-h" }, h("h2", { text: `${hist.length} élément${hist.length > 1 ? "s" : ""}` }), h("div", { class: "end" }, h("button", { class: "btn sm danger", onclick: async () => { if (confirm(t("confirm_clr", "Vider l'historique ?"))) { await post("/api/clear_history"); hist.length = 0; draw(); } } }, t("hist_clear", "Vider l'historique")))), h("div", { class: "card-b flush", style: "overflow:auto" }, body)));
}
const fld = (label, el, hint) => h("div", { class: "row" }, h("label", { class: "lab", text: label }), h("div", { class: "grow" }, el, hint ? h("div", { class: "hint", text: hint }) : null));
const chk = (id, on) => h("input", { type: "checkbox", id, checked: !!on, style: "width:18px;height:18px;accent-color:var(--accent)" });
function pNet(p) {
  p.append(...head(t("nav_net", "Réseau"), "Consommation réelle, plafonds, profils et proxy. SAMORY reste compatible avec HKA Network Governor."));
  const caps = S.caps, mx = Math.max(...S.hours24, 1), prof = h("select", { class: "inp" }, Object.keys(CFG.profiles).map(k => h("option", { value: k, selected: CFG.network_profile === k, text: k })));
  const lim = h("input", { class: "inp", type: "number", min: 0, value: CFG.speed_limit_kbps }), eco = chk("eco", CFG.economy_mode), dcap = h("input", { class: "inp", type: "number", min: 0, value: CFG.daily_cap_mb }), mcap = h("input", { class: "inp", type: "number", min: 0, value: CFG.monthly_cap_mb });
  const px = h("input", { class: "inp", value: CFG.proxy, placeholder: "http://hôte:port" }), pu = h("input", { class: "inp", value: CFG.proxy_user }), pw = h("input", { class: "inp", type: "password", value: CFG.proxy_pass });
  const g = S.governor || {};
  p.append(h("div", { class: "cards" },
    card(t("net_title", "Consommation Internet"), h("div", { class: "kv" }, h("div", { text: "Aujourd'hui" }), h("div", { text: human(caps.today) + (caps.daily_cap ? " / " + human(caps.daily_cap) : "") }), h("div", { text: "Ce mois" }), h("div", { text: human(caps.month) + (caps.monthly_cap ? " / " + human(caps.monthly_cap) : "") })),
      h("div", { class: "label", text: t("net_24h", "24 dernières heures") }), h("div", { class: "bars" }, S.hours24.map((v, i) => h("i", { class: v ? "" : "z", style: `height:${Math.max(3, v / mx * 100)}%`, title: `${(23 - i)} h : ${human(v)}` }))), h("div", { class: "hint", text: "Octets réellement transférés (téléchargés + envoyés)." })),
    card("Réglages réseau", fld(t("net_profile", "Profil"), prof), fld(t("net_limit", "Limite (Ko/s)"), lim), fld("Mode économique", h("label", { style: "display:flex;gap:8px;align-items:center" }, eco, t("net_eco", "1 téléchargement, 480p, débit réduit"))),
      fld(t("net_daily", "Plafond journalier") + " (Mo)", dcap, "0 = aucun. Les transferts sont mis en pause à l'atteinte du plafond."), fld(t("net_monthly", "Plafond mensuel") + " (Mo)", mcap), fld("Proxy", px), fld("Identifiant proxy", pu), fld("Mot de passe proxy", pw),
      h("button", { class: "btn primary", onclick: () => setCfg({ network_profile: prof.value, speed_limit_kbps: +lim.value || 0, economy_mode: eco.checked, daily_cap_mb: +dcap.value || 0, monthly_cap_mb: +mcap.value || 0, proxy: px.value.trim(), proxy_user: pu.value, proxy_pass: pw.value }).then(() => toast(t("saved", "Enregistré"))) }, t("save", "Enregistrer"))),
    card(t("gov_title", "HKA Network Governor"), h("div", { class: "kv" }, h("div", { text: "État" }), h("div", { text: g.available ? (g.stale ? t("gov_stale", "Instantané périmé") : t("gov_on", "Connecté")) : (g.reason === "not_installed" ? t("gov_off", "Non installé — autonome") : String(g.reason || "—")) }),
      g.available && g.mode ? [h("div", { text: t("gov_mode", "Mode") }), h("div", { text: String(g.mode) })] : null), h("div", { class: "hint", text: "SAMORY déclare ses octets au gouverneur et lui demande l'admission des gros transferts ; il ne reproduit pas sa gouvernance. Gouverneur absent ⇒ aucun ralentissement." }))));
}
function pEng(p) {
  p.append(...head(t("nav_eng", "Moteurs"), "Composants réellement détectés sur cet ordinateur."));
  const e = S.engines, row = (n, ok, v, path) => h("tr", {}, h("td", { class: "name", text: n }), h("td", {}, h("span", { class: "pill " + (ok ? "ok" : "bad"), text: ok ? t("eng_ok", "disponible") : t("eng_ko", "introuvable") })), h("td", { class: "mono", text: v || "—" }));
  const paths = ["aria2_path", "ytdlp_path", "ffmpeg_path", "deno_path"].map(k => [k, h("input", { class: "inp", value: CFG[k] || "", placeholder: "(automatique)" })]);
  p.append(h("div", { class: "cards" }, card("Moteurs", h("table", { class: "plain" }, h("thead", {}, h("tr", {}, ["Composant", "État", "Version"].map(x => h("th", { text: x })))), h("tbody", {}, row("aria2 (HTTP, FTP, BitTorrent)", e.aria2.available, e.aria2.version), row("yt-dlp (sites vidéo, HLS, DASH)", e.ytdlp.available, e.ytdlp.version), row("FFmpeg (fusion, conversion)", S.ffmpeg, S.ffmpeg_version), row("deno (JavaScript pour YouTube)", S.deno, S.deno ? "détecté" : ""))),
      h("div", { class: "hint", text: "Aucune installation manuelle : les moteurs sont fournis avec SAMORY et vérifiés par SHA-256 à la fabrication." })),
    card("Chemins personnalisés", ...paths.map(([k, el]) => fld(k.replace("_path", ""), el)), h("button", { class: "btn primary", onclick: () => setCfg(Object.fromEntries(paths.map(([k, el]) => [k, el.value.trim()]))).then(() => toast("Enregistré — redémarrez SAMORY pour appliquer")) }, t("save", "Enregistrer"))),
    card(t("eng_adapters", "Sources"), h("div", { class: "hint", text: (S.adapters || []).join(", ") || "—" }), h("div", { class: "label", text: t("eng_plugins", "Extensions de sources") }), h("div", { class: "hint", text: (S.plugins || []).map(x => x.name || x).join(", ") || "aucune" }))));
}
function pSet(p) {
  p.append(...head(t("nav_set", "Réglages")));
  const lang = h("select", { class: "inp" }, Object.entries({ fr: "Français", en: "English", es: "Español", ar: "العربية", zh: "中文", ru: "Русский" }).map(([k, v]) => h("option", { value: k, selected: CFG.language === k, text: v })));
  const th = h("select", { class: "inp" }, [["auto", "Auto"], ["light", "Clair"], ["dark", "Sombre"]].map(([k, v]) => h("option", { value: k, selected: (CFG.theme || "auto") === k, text: t("th_" + k, v) })));
  const dir = h("input", { class: "inp", value: CFG.output_dir }), mc = h("input", { class: "inp", type: "number", min: 1, max: 10, value: CFG.max_concurrent }), cn = h("input", { class: "inp", type: "number", min: 1, max: 16, value: CFG.connections_per_server });
  const dup = chk("dup", CFG.skip_duplicates), vc = chk("vc", CFG.verify_checksum), ic_ = chk("icpt", CFG.browser.intercept), ms = h("input", { class: "inp", type: "number", min: 0, value: CFG.browser.min_size_mb });
  const ckl = [["", "Aucun (recommandé)"], ["chrome", "Chrome"], ["edge", "Edge"], ["firefox", "Firefox"], ["brave", "Brave"]]; if (CFG.cookies_from_browser && !ckl.some(x => x[0] === CFG.cookies_from_browser)) ckl.push([CFG.cookies_from_browser, CFG.cookies_from_browser.replace(":", " — profil ")]);
  const ck = h("select", { class: "inp" }, ckl.map(([k, v]) => h("option", { value: k, selected: (CFG.cookies_from_browser || "") === k, text: v })));
  p.append(h("div", { class: "cards" },
    card("Général", fld(t("set_lang", "Langue"), lang), fld(t("set_theme", "Thème"), th), fld(t("set_dir", "Dossier de téléchargement"), h("div", { class: "row" }, dir, h("button", { class: "btn", onclick: async () => { try { const r = await post("/api/pick_folder", { start: dir.value }); if (r.path) dir.value = r.path; } catch (e) { toast(e.message, true); } } }, t("browse", "Parcourir…")))),
      fld(t("set_max", "Simultanés"), mc), fld(t("set_conn", "Connexions par serveur"), cn), fld(t("set_dup", "Éviter les doublons"), dup), fld("Intégrité", h("label", { style: "display:flex;gap:8px;align-items:center" }, vc, t("set_chk", "Vérifier quand une empreinte est connue")))),
    card("Navigateur et plateformes", fld("Intercepter les téléchargements", ic_), fld("Taille minimale (Mo)", ms, "En dessous, le navigateur garde le téléchargement."),
      fld("Session navigateur (cookies)", ck, "Seulement si une plateforme exige une connexion (« Sign in to confirm you're not a bot »). yt-dlp lit alors les cookies de ce navigateur, localement ; rien n'est envoyé ailleurs.")),
    card("Données", h("div", { class: "kv" }, h("div", { text: "Dossier de données" }), h("div", { class: "mono", text: "%LOCALAPPDATA%\\Samory" }), h("div", { text: "Version" }), h("div", { text: S.version || "" }), h("div", { text: "Licence" }), h("div", { text: "Apache 2.0" })), h("div", { class: "hint", text: "Hermann Kamté — Yaoundé, Cameroun · github.com/hermannkamte/samory" })),
    aboutCard(),
    h("div", {}, h("button", { class: "btn primary", onclick: () => setCfg({ language: lang.value, theme: th.value, output_dir: dir.value.trim(), max_concurrent: Math.max(1, +mc.value || 1), connections_per_server: Math.min(16, Math.max(1, +cn.value || 1)), skip_duplicates: dup.checked, verify_checksum: vc.checked,
      browser: { ...CFG.browser, intercept: ic_.checked, min_size_mb: +ms.value || 0 }, cookies_from_browser: ck.value }).then(() => toast(t("saved", "Enregistré"))) }, t("save", "Enregistrer")))));
}
async function pExt(p) {
  p.append(...head(t("nav_ext", "Extension"), "SAMORY est déjà relié à vos navigateurs ; un seul geste est exigé par le navigateur lui-même."));
  const info = await api("/api/ext/info"), msg = h("div", { class: "hint", style: "color:var(--ink)" });
  const names = [["chrome", "Chrome"], ["edge", "Edge"], ["brave", "Brave"], ["opera", "Opera"], ["vivaldi", "Vivaldi"], ["firefox", "Firefox"]];
  const seen = info.seen || {}, bund = info.bundled.chromium || info.bundled.firefox || "";
  const verdict = !seen.version ? "Aucune extension connectée pour l'instant (ouvrez la popup de l'extension)." : (seen.proto || 1) < info.min_ext_proto ? "Extension incompatible : rechargez-la depuis le dossier fourni (version à jour ci-dessous)." : seen.version !== info.app ? `Versions différentes : l'application est en ${info.app}, l'extension en ${seen.version}. Rechargez l'extension (le dossier est déjà à jour avec l'application) — aucun moteur n'est retéléchargé.` : "Application et extension sont à la même version.";
  p.append(h("div", { class: "cards" }, card("Versions et sessions",
    h("div", { class: "mono", text: `Application ${info.app} · protocole ${info.proto}` }),
    h("div", { class: "mono", text: `Extension connectée : ${seen.version ? seen.version + (seen.browser ? " (" + seen.browser + ")" : "") : "—"} · fournie avec l'application : ${bund || "—"}` }),
    h("div", { class: "hint", style: "color:var(--ink-2);font-size:13px", text: verdict }),
    h("div", { class: "hint", text: "Sessions transmises par l'extension : chiffrées pour votre compte Windows, limitées au site demandé, effacées à la fin de la tâche, 10 min après un échec, ou à tout moment ci-dessous." }),
    h("div", { class: "actions" }, h("button", { class: "btn", onclick: () => run(async () => toast(`Sessions effacées : ${(await post("/api/sessions/revoke", {})).revoked}`)) }, "Révoquer toutes les sessions transmises")))));
  p.append(h("div", { class: "cards" }, card(t("ext_title", "Installation guidée"), h("div", { class: "hint", style: "color:var(--ink-2);font-size:13px", text: t("ext_steps") }),
    h("div", { class: "actions" }, names.map(([k, l]) => h("button", { class: "btn", disabled: !info.browsers[k], title: info.browsers[k] ? "" : "Navigateur non détecté", onclick: async () => { try { const r = await post("/api/ext/open", { browser: k }); try { await navigator.clipboard.writeText(r.message); } catch (e) {} msg.textContent = k === "firefox" ? t("ext_do_firefox") : t("ext_do"); } catch (e) { msg.textContent = e.message; msg.style.color = "var(--bad)"; } } }, l))), msg,
    h("div", { class: "mono muted", text: `${t("ext_host", "Hôte natif")} : ${info.host} · ID : ${info.id}` }),
    h("div", { class: "actions" }, h("button", { class: "btn", onclick: () => run(async () => msg.textContent = t("ext_done") + (await post("/api/ext/register")).registered.join(", ")) }, t("ext_reg", "Enregistrer pour les navigateurs")), h("button", { class: "btn", onclick: () => run(async () => msg.textContent = (await post("/api/ext/unregister")).removed.join(", ") || "—") }, t("ext_unreg", "Retirer")),
      h("button", { class: "btn primary", style: "margin-left:auto", onclick: async () => { await setCfg({ first_run_done: true }); go("dl"); } }, t("ext_finish", "Terminé"))),
    h("div", { class: "hint", text: "Restrictions des navigateurs : l'activation d'une extension non publiée exige le « Mode développeur » (Chrome/Edge) ; Firefox ne garde un module non signé que pour la session." }))));
}

/* ---------- raccourcis ---------- */
addEventListener("keydown", e => {
  if (view !== "dl" || e.target.matches("input,select,textarea")) { if (e.ctrlKey && e.key === "b") { e.preventDefault(); toggleSide(); } return; }
  if (e.ctrlKey && e.key === "a") { e.preventDefault(); sel = new Set(visible().map(j => j.id)); markSel(); drawDetail(); updateTb(); }
  else if (e.ctrlKey && e.key === "b") { e.preventDefault(); toggleSide(); }
  else if (e.key === "Delete" && sel.size) sel.forEach(i => { const j = job(i); act1(i, j && ["done", "error", "cancelled"].includes(j.status) ? "remove" : "cancel"); });
  else if (e.key === " " && sel.size) { e.preventDefault(); sel.forEach(i => { const j = job(i); if (j) act1(i, ["active", "starting"].includes(j.status) ? "pause" : "resume"); }); }
  else if (e.key === "Enter" && sel.size === 1) openSel("file");
});
addEventListener("paste", e => { if (view !== "dl" || e.target.matches("input,textarea")) return; const s = (e.clipboardData.getData("text") || "").trim(); if (/^(https?|ftp|magnet):/i.test(s)) { L.url.value = s; L.url.focus(); } });

/* ---------- boucle ---------- */
async function poll() {
  try {
    const [s, c] = await Promise.all([api("/api/state"), CFG.language ? null : api("/api/config")]); S = s; if (c) CFG = c; $("#banner").classList.remove("show");
  } catch (e) { S = null; const b = $("#banner"); b.textContent = TOKEN ? "Le service SAMORY ne répond pas. Rouvrez SAMORY depuis son icône." : "Session absente : ouvrez SAMORY depuis son icône."; b.classList.add("show"); drawStatus(); drawSide(); return; }
  S.version = S.version || ""; drawSide(); drawStatus();
  if (view === "dl") { drawStrip(); drawChips(); drawList(); if (!popEl || true) { const j = [...sel].length === 1 ? job([...sel][0]) : null; if (j) { const keep = L.detail.querySelector(".dbody"), top = keep ? keep.scrollTop : 0; drawDetail(); const nb = L.detail.querySelector(".dbody"); if (nb) nb.scrollTop = top; } } updateTb(); }
}
(async function init() {
  await exchange().catch(() => {});
  try { CFG = await api("/api/config"); UI = CFG.ui || {}; LANG = CFG.language || "fr"; T = await api("/api/i18n"); const pg = await api("/api/ping"); window._ver = pg.version; } catch (e) { $("#banner").textContent = "Session absente ou service arrêté : ouvrez SAMORY depuis son icône."; $("#banner").classList.add("show"); }
  document.documentElement.lang = LANG; applyTheme(); applyLayout(); dragger($("#gripv"), "x", d => { UI.sbw = Math.max(200, Math.min(380, (UI.sbw || 252) + d)); applyLayout(); }, saveUI);
  await poll(); if (S) S.version = window._ver; view = CFG.first_run_done ? "dl" : "ext"; drawSide(); drawView(); drawStatus();
  setInterval(poll, 1000);
})();

function diagCard() {
  const url = h("input", { class: "inp", placeholder: "Lien problématique (facultatif)" }), out = h("textarea", { class: "inp mono", rows: 8, readonly: true, style: "width:100%;display:none" });
  const go = h("button", { class: "btn", onclick: async () => { go.disabled = true; out.style.display = ""; out.value = "Analyse…"; try { out.value = (await api("/api/diagnostic" + (url.value.trim() ? "?url=" + encodeURIComponent(url.value.trim()) : ""))).text; } catch (e) { out.value = e.message; } go.disabled = false; } }, "Générer");
  const cp = h("button", { class: "btn", onclick: () => { out.select(); navigator.clipboard?.writeText(out.value); toast("Copié"); } }, "Copier");
  return card("Diagnostic", h("div", { class: "hint", text: "Versions, derniers téléchargements et journal (secrets masqués). Rien n'est envoyé : vous le copiez vous-même." }), fld("lien", url), h("div", { class: "row" }, go, cp), out);
}
function updCard() {
  const msg = h("div", { class: "hint", text: "Version installée : " + S.version }), act = h("div", { class: "row" });
  let timer = null;
  const poll2 = async () => { const st = await api("/api/update/status"); msg.textContent = st.error ? "Erreur : " + st.error : st.message || msg.textContent; if (st.running) timer = setTimeout(poll2, 800); else if (st.done?.length || st.staged) { act.replaceChildren(h("button", { class: "btn primary", onclick: () => post("/api/restart", { apply_app: !!st.staged }) }, "Redémarrer pour appliquer")); } };
  const chk = h("button", { class: "btn", onclick: async () => {
    msg.textContent = "Recherche…"; act.replaceChildren(chk);
    try {
      const r = await api("/api/update/check"), mb = n => (n / 1048576).toFixed(1) + " Mo";
      if (!r.newer && !r.engines.length) { msg.textContent = "À jour (" + r.current + ")."; return; }
      msg.textContent = (r.newer ? "Nouvelle version " + r.latest + (r.prerelease ? " (candidate)" : "") + ". " : "") + (r.engines.length ? "Moteurs à mettre à jour : " + r.engines.map(e => e.name).join(", ") + " (" + mb(r.download_bytes) + ")." : "Moteurs à jour.");
      if (r.engines.length) act.append(h("button", { class: "btn primary", onclick: async () => { await post("/api/update/apply", { what: "engines" }); poll2(); } }, "Mettre à jour les moteurs"));
      if (r.newer && r.app) act.append(h("button", { class: "btn", onclick: async () => { await post("/api/update/apply", { what: "app" }); poll2(); } }, "Télécharger l'application"));
    } catch (e) { msg.textContent = e.message; }
  } }, "Rechercher des mises à jour");
  act.append(chk);
  return card("Mises à jour", msg, act, h("div", { class: "hint", text: "Seuls les composants modifiés sont téléchargés ; chaque fichier est vérifié par SHA-256 avant installation. Vérification manuelle uniquement." }));
}

/* Connexion requise : consentement explicite, choix du navigateur et du profil, relance depuis le message d'erreur */
async function sessionDialog(j) {
  let bl = []; try { bl = (await api("/api/browsers")).browsers; } catch (e) { /* liste facultative */ }
  if (!bl.length) bl = [["edge", "Microsoft Edge"], ["chrome", "Google Chrome"], ["firefox", "Mozilla Firefox"], ["brave", "Brave"]].map(([id, name]) => ({ id, name, profiles: [{ id: "", name: "Profil par défaut" }] }));
  const cur = (j.cookies || CFG.cookies_from_browser || "").split(":");
  const sb = h("select", { class: "inp" }, bl.map(b => h("option", { value: b.id, selected: b.id === cur[0], text: b.name }))), sp = h("select", { class: "inp" });
  const fill = () => { const b = bl.find(x => x.id === sb.value); sp.replaceChildren(...b.profiles.map(p => h("option", { value: p.id, selected: p.id === cur[1], text: p.name }))); };
  sb.onchange = fill; fill();
  const rem = h("input", { type: "checkbox" }), close = () => m.remove();
  const err = h("div", { class: "hint", style: "color:var(--danger,#b3261e)" });
  const go = h("button", { class: "btn primary", onclick: async () => {
    const spec = sb.value + (sp.value ? ":" + sp.value : "");
    try { await post(`/api/job/${j.id}/resume`, { cookies: spec, remember: rem.checked }); close(); toast("Téléchargement relancé avec la session " + sb.selectedOptions[0].text); poll(); } catch (e) { err.textContent = e.message; }
  } }, "Autoriser et relancer");
  const m = h("div", { class: "modal", onclick: e => { if (e.target === m) close(); } }, h("div", { class: "box", role: "dialog", "aria-modal": "true" },
    h("h2", { text: "Session du navigateur requise" }),
    h("div", { text: j.error }),
    h("div", { class: "hint", text: "Méthode recommandée (navigateur ouvert, Chrome/Edge/Firefox, extension SAMORY installée) : connectez-vous au site dans le navigateur, puis cliquez sur l'extension : le bandeau « Session requise » propose « Autoriser et relancer » (une fois par site). La session est transmise par l'API officielle des extensions, avec votre accord, et cette tâche repart seule." }),
    h("div", { class: "hint", text: "Sinon, avec votre accord, SAMORY lira les cookies de ce navigateur, sur cet ordinateur uniquement, pour ce téléchargement. Ils ne sont ni copiés, ni envoyés, ni écrits dans les journaux. Vous restez connecté dans le navigateur ; aucun fichier à manipuler." }),
    fld("Navigateur", sb, "Chrome/Edge récents protègent leurs cookies : utilisez plutôt l'extension (ci-dessus) ou Firefox."), fld("Profil", sp),
    h("label", { class: "hint" }, rem, " Mémoriser ce choix pour les prochains téléchargements (modifiable dans Réglages)"),
    err, h("div", { class: "row" }, go, h("button", { class: "btn", onclick: close }, "Annuler"))));
  document.body.append(m);
}

/* À propos et licences : données locales, aucun appel réseau */
function aboutCard() {
  const body = h("div", {}, h("div", { class: "hint", text: "Chargement…" }));
  api("/api/about").then(a => {
    const docs = { LICENSE: "Licence SAMORY (Apache-2.0)", NOTICE: "Mentions et marques", THIRD_PARTY_LICENSES: "Licences des composants tiers", "PRIVACY.md": "Confidentialité", "TERMS_OF_USE.md": "Conditions d'utilisation", "SECURITY.md": "Sécurité", "COMPLIANCE.md": "Conformité", "SBOM.cdx.json": "Inventaire des composants (SBOM)" };
    body.replaceChildren(
      h("div", { class: "kv" }, h("div", { text: "SAMORY" }), h("div", { text: "v" + a.version + " — licence " + a.license }), h("div", { text: "Auteur" }), h("div", { text: a.owner + " · identité visuelle HKA" })),
      h("table", { class: "plain" }, h("thead", {}, h("tr", {}, ["Composant", "Version", "Licence"].map(x => h("th", { text: x })))), h("tbody", {}, a.components.map(c => h("tr", {}, h("td", { class: "name", text: c.name }), h("td", { class: "mono", text: c.version || "—" }), h("td", { text: c.license }))))),
      h("div", { class: "row", style: "flex-wrap:wrap" }, a.docs.map(d => h("button", { class: "btn sm", onclick: () => legalDialog(d, docs[d] || d) }, docs[d] || d))),
      h("div", { class: "hint", text: "SAMORY est destiné aux contenus que vous avez le droit de télécharger. Il ne contourne aucune protection (DRM) ni contrôle d'accès. Les moteurs sont des programmes distincts, remplaçables, sous leurs propres licences." }));
  }).catch(e => { body.textContent = e.message; });
  return card("À propos et licences", body);
}
async function legalDialog(name, title) {
  const r = await api("/api/legal/" + encodeURIComponent(name)), close = () => m.remove();
  const m = h("div", { class: "modal", onclick: e => { if (e.target === m) close(); } }, h("div", { class: "box", role: "dialog", "aria-modal": "true", style: "width:min(860px,94vw)" },
    h("h2", { text: title }), h("textarea", { class: "inp mono", readonly: true, rows: 22, style: "width:100%", value: r.text }), h("div", { class: "row" }, h("button", { class: "btn", onclick: close }, "Fermer"))));
  document.body.append(m);
}
