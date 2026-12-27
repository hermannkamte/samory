// Recette comportementale RÉELLE : Chromium + extension + hôte natif + service + aria2 (sous xvfb). Lancé par tests/test_extension_behaviour.py.
import { createRequire } from "module";
const require = createRequire("/opt/node22/lib/node_modules/");
const { chromium } = require("playwright");
const cfg = JSON.parse(process.argv[2]);
const out = { steps: {} };
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
const launch = (dir) => chromium.launchPersistentContext(dir, {
  headless: false, acceptDownloads: true, downloadsPath: cfg.browserDownloads,
  args: [`--disable-extensions-except=${cfg.extDir}`, `--load-extension=${cfg.extDir}`, "--no-sandbox"],
});
const ctx = await launch(cfg.userDataDir);
const bdl = [];                                   // téléchargements réellement terminés/commencés par le NAVIGATEUR
ctx.on("page", (p) => p.on("download", async (d) => { const f = await d.failure().catch(() => "x"); if (!f) bdl.push(d.suggestedFilename()); }));      // gardé = terminé sans échec (un téléchargement annulé par l'extension n'est pas « gardé »)
const kept = async (name, ms = 9000) => { for (let i = 0; i < ms / 200 && !bdl.includes(name); i++) await sleep(200); return bdl.includes(name) ? name : null; };
try {
  const sw = ctx.serviceWorkers()[0] || (await ctx.waitForEvent("serviceworker", { timeout: 20000 }));
  const logs = []; sw.on("console", (m) => logs.push(m.text())); out.logs = logs;
  const native = (m) => sw.evaluate((x) => native(x), m);
  const setCfg = (c) => sw.evaluate((c) => chrome.storage.local.set({ cfg: c }), { intercept: true, mode: "ask", minSizeMb: 0, exts: "", exclExts: "", exclMime: "text/html application/xhtml+xml", disabledSites: [], cookieSites: [], ...c });
  const jobs = async () => ((await native({ cmd: "state" })).jobs || []).map((j) => j.url.split("/").pop());
  const page = await ctx.newPage();
  const confirmFor = async (act) => {                                            // ouvre la fenêtre de confirmation déclenchée par `act`, retourne sa page
    const wait = ctx.waitForEvent("page", { predicate: (p) => p.url().includes("confirm.html") || p.url() === "about:blank", timeout: 12000 }).catch(() => null);
    await act(); let w = await wait; if (!w) return null;
    for (let i = 0; i < 80 && !w.url().includes("confirm.html"); i++) await sleep(150);
    await w.waitForLoadState("domcontentloaded"); await w.waitForSelector("#name", { timeout: 5000 }).catch(() => {});
    return w.url().includes("confirm.html") ? w : null;
  };
  await setCfg({}); await sleep(300);

  // A) navigation normale : toutes les ressources d'affichage chargées par le navigateur, AUCUN téléchargement parasite
  await page.goto(cfg.site); await sleep(2500);
  out.steps.A_browse = { jobs: await jobs(), browser: [...bdl], windows: ctx.pages().filter((p) => p.url().includes("confirm.html")).length };
  // B) lecture vidéo : aucune prise en charge
  const vp = await ctx.newPage(); await vp.goto(cfg.video); await sleep(3000); await vp.close();
  out.steps.B_video = { jobs: await jobs(), browser: [...bdl] };
  await page.bringToFront();

  // C) téléchargement volontaire PDF / ZIP / EXE / image : fenêtre de confirmation -> Samory
  out.steps.C = {};
  for (const [id, name] of [["pdf", "doc.pdf"], ["zip", "pack.zip"], ["exe", "setup.exe"], ["png", "photo.png"]]) {
    const w = await confirmFor(() => page.click("#" + id));
    const info = w ? { name: await w.textContent("#name"), host: await w.textContent("#host") } : null;
    if (w) await w.click("#b-go");
    for (let i = 0; i < 30 && !(await jobs()).includes(name); i++) await sleep(300);
    out.steps.C[id] = { dialog: info, queued: (await jobs()).includes(name) };
  }
  out.steps.C_browser_after = [...bdl];                                          // le navigateur n'a rien gardé : pas de doublon

  // D) doublon : même fichier une seconde fois -> la fenêtre le signale, « Ne pas télécharger »
  const before = (await jobs()).length;
  await sw.evaluate(() => { globalThis.__ev = []; chrome.downloads.onCreated.addListener((i) => __ev.push([i.url.split("/").pop(), i.state, i.byExtensionId || ""])); });
  const wd = await confirmFor(() => page.click("#pdf"));
  out.steps.D_events = await sw.evaluate(() => __ev);
  out.steps.D_dup = { warned: wd ? (await wd.textContent("#dup")).trim() : null, off: wd ? await wd.isVisible("#off") : null, win: !!wd };
  if (wd) await wd.click("#b-cancel"); await sleep(1500);
  out.steps.D_dup.jobs_before = before; out.steps.D_dup.jobs_after = (await jobs()).length;

  // E) refus : « Télécharger avec le navigateur » -> le navigateur télécharge, SAMORY n'a rien
  await sw.evaluate(() => native({ cmd: "state" }));
  const j0 = (await jobs()).length;
  const we = await confirmFor(() => page.click("#zip2")); if (we) await we.click("#b-browser");
  out.steps.E_refuse = { browser_download: await kept("pack2.zip"), jobs_added: (await jobs()).length - j0 };

  // F) annulation (bouton) et fermeture de la fenêtre : rien n'est téléchargé nulle part
  const nb = bdl.length; const j1 = (await jobs()).length;
  const wf = await confirmFor(() => page.click("#exe2")); if (wf) await wf.click("#b-cancel"); await sleep(2500);
  out.steps.F_cancel = { browser_added: bdl.length - nb, jobs_added: (await jobs()).length - j1 };
  const wg = await confirmFor(() => page.click("#png2")); if (wg) await wg.close();
  out.steps.F_close = { browser_download: await kept("photo2.png"), jobs_added: (await jobs()).length - j1 };

  // G) téléchargement automatique par un site (drive-by) : jamais silencieux, annulable
  const wh = await confirmFor(() => page.goto(cfg.driveby).catch(() => {}));
  out.steps.G_driveby = { dialog_shown: !!wh }; if (wh) await wh.click("#b-cancel"); await sleep(1500);
  out.steps.G_driveby.jobs_added = (await jobs()).length - j1;
  await page.goto(cfg.site);

  // H) types non listés (.txt) et exclusions : le navigateur s'en charge, aucune fenêtre
  await page.click("#txt");
  out.steps.H_unlisted = { browser_download: await kept("notes.txt") };
  await setCfg({ exclExts: "pdf" }); await sleep(300);
  const wx = await confirmFor(() => page.click("#pdf3"));
  out.steps.H_excl_ext = { dialog: !!wx, browser_download: await kept("doc3.pdf") };
  await setCfg({ disabledSites: ["127.0.0.1"] }); await sleep(300);
  const ws = await confirmFor(() => page.click("#zip3"));
  out.steps.H_excl_site = { dialog: !!ws, browser_download: await kept("pack3.zip") };

  // I) désactivation immédiate par la case de la popup : le navigateur reprend la main sans fenêtre
  await setCfg({}); await sleep(300);
  const pop = await ctx.newPage(); await pop.goto(`chrome-extension://${new URL(sw.url()).host}/popup.html`);
  await pop.click('#tabs button[data-tab="set"]'); await pop.waitForSelector("#s-int"); await sleep(500);
  await pop.uncheck("#s-int"); await sleep(500); await pop.close(); await page.bringToFront();
  const wi = await confirmFor(() => page.click("#zip4"));
  out.steps.I_off = { dialog: !!wi, browser_download: await kept("pack4.zip"), badge: await sw.evaluate(() => new Promise((r) => chrome.action.getBadgeText({}, r))) };

  // J) mode « envoyer directement » (réglable) : pas de fenêtre, file immédiate
  await setCfg({ mode: "auto" }); await sleep(300);
  const wj = await confirmFor(() => page.click("#zip5"));
  for (let i = 0; i < 30 && !(await jobs()).includes("extra.zip"); i++) await sleep(300);
  out.steps.J_auto = { dialog: !!wj, queued: (await jobs()).includes("extra.zip") };
  await sleep(2000); out.final = await native({ cmd: "state" });
  out.browser_total = [...bdl];
  // K) persistance : préférences + menu contextuel après redémarrage du navigateur
  await setCfg({ intercept: false, mode: "auto", theme: "dark", exclExts: "iso" }); await sleep(500);
  await ctx.close();
  const ctx2 = await launch(cfg.userDataDir);
  try {
    const sw2 = ctx2.serviceWorkers()[0] || (await ctx2.waitForEvent("serviceworker", { timeout: 20000 }));
    await sleep(800);
    const st = await sw2.evaluate(async () => ({ cfg: (await chrome.storage.local.get("cfg")).cfg, badge: await new Promise((r) => chrome.action.getBadgeText({}, r)),
      menus: await Promise.all(["link", "media", "page", "sel", "toggle"].map((id) => new Promise((r) => chrome.contextMenus.update(id, {}, () => r(!chrome.runtime.lastError))))) }));
    out.steps.K_restart = { intercept: st.cfg.intercept, mode: st.cfg.mode, theme: st.cfg.theme, exclExts: st.cfg.exclExts, badge: st.badge, menus: st.menus };
    // menu contextuel : le gestionnaire réel envoie le lien à SAMORY même interception désactivée
    await sw2.evaluate((u) => onMenu({ menuItemId: "link", linkUrl: u }, { url: "http://x/" }), cfg.menuUrl);
    for (let i = 0; i < 30; i++) { const s2 = await sw2.evaluate(() => native({ cmd: "state" })); if ((s2.jobs || []).some((j) => j.url.endsWith("/dl/menu.zip"))) { out.steps.K_menu = true; break; } await sleep(300); }
    // interrupteur du menu
    await sw2.evaluate(() => onMenu({ menuItemId: "toggle" }, null)); await sleep(500);
    out.steps.K_toggle = await sw2.evaluate(async () => ({ intercept: (await chrome.storage.local.get("cfg")).cfg.intercept, badge: await new Promise((r) => chrome.action.getBadgeText({}, r)) }));
  } finally { await ctx2.close(); }
  // L) SAMORY indisponible (hôte natif non installé dans ce profil) : aucune fenêtre, le navigateur télécharge normalement
  const ctx3 = await launch(cfg.noHostDir);
  try {
    const sw3 = ctx3.serviceWorkers()[0] || (await ctx3.waitForEvent("serviceworker", { timeout: 20000 }));
    const kept3 = []; ctx3.on("page", (p) => p.on("download", async (d) => { if (!(await d.failure().catch(() => "x"))) kept3.push(d.suggestedFilename()); }));
    await sw3.evaluate(() => chrome.storage.local.set({ cfg: { intercept: true, mode: "ask", minSizeMb: 0, exts: "", exclExts: "", exclMime: "text/html", disabledSites: [], cookieSites: [] } }));
    const pg = await ctx3.newPage(); await pg.goto(cfg.site);
    const w3 = ctx3.waitForEvent("page", { predicate: (p) => p.url().includes("confirm.html"), timeout: 6000 }).catch(() => null);
    await pg.click("#zip"); for (let i = 0; i < 40 && !kept3.includes("pack.zip"); i++) await sleep(300);
    out.steps.L_unavailable = { dialog: !!(await w3), browser_download: kept3.includes("pack.zip") ? "pack.zip" : null };
    await sw3.evaluate(() => chrome.storage.local.set({ cfg: { intercept: true, mode: "auto", minSizeMb: 0, exts: "", exclExts: "", exclMime: "text/html", disabledSites: [], cookieSites: [] } }));
    await pg.click("#zip2"); for (let i = 0; i < 40 && !kept3.includes("pack2.zip"); i++) await sleep(300);
    out.steps.L_unavailable_auto = { browser_download: kept3.includes("pack2.zip") ? "pack2.zip" : null };
  } finally { await ctx3.close(); }
} catch (e) { out.error = String(e && e.stack || e); }
finally { await ctx.close().catch(() => {}); }
console.log("E2E_RESULT " + JSON.stringify(out));
