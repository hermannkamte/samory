// E2E réel : Chromium + extension + hôte natif + service Samory + aria2. Lancé par tests/test_extension_e2e.py sous xvfb.
import { createRequire } from "module";
const require = createRequire("/opt/node22/lib/node_modules/");
const { chromium } = require("playwright");
const cfg = JSON.parse(process.argv[2]);
const out = { steps: {} };
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
const ctx = await chromium.launchPersistentContext(cfg.userDataDir, {
  headless: false, acceptDownloads: true, downloadsPath: cfg.browserDownloads,
  args: [`--disable-extensions-except=${cfg.extDir}`, `--load-extension=${cfg.extDir}`, "--no-sandbox"],
});
try {
  let sw = ctx.serviceWorkers()[0] || (await ctx.waitForEvent("serviceworker", { timeout: 20000 }));
  const extId = new URL(sw.url()).host; out.extId = extId;
  const native = (msg) => sw.evaluate((m) => native(m), msg);
  out.steps.ping = await native({ cmd: "ping" });
  await sw.evaluate(() => chrome.storage.local.set({ cfg: { intercept: true, mode: "auto", minSizeMb: 1, exts: "", disabledSites: [], cookieSites: [] } }));
  const page = await ctx.newPage();

  // 1) interception d'un téléchargement navigateur → file Samory
  await page.goto(cfg.pageUrl);
  await page.click("#dl1");
  for (let i = 0; i < 40; i++) { const s = await native({ cmd: "state" }); if (s.jobs && s.jobs.some((j) => j.url.endsWith("/dl/report.bin"))) { out.steps.intercept = s.jobs.find((j) => j.url.endsWith("/dl/report.bin")); break; } await sleep(500); }

  // 2) détection d'un flux vidéo (webRequest accordé dans la variante de test)
  const vp = await ctx.newPage(); await vp.goto(cfg.videoPage); await sleep(2500);
  out.steps.detected = await sw.evaluate(() => [...detected.values()].flatMap((m) => [...m.values()]).map((x) => ({ url: x.url, type: x.type, manifest: x.manifest })));

  // 3) popup : liens de la page, sélection multiple, envoi
  const pop = await ctx.newPage(); await pop.goto(`chrome-extension://${extId}/popup.html`);
  // la popup lit l'onglet actif : on met la page de liens au premier plan avant d'ouvrir la popup
  await page.bringToFront(); await page.goto(cfg.pageUrl);
  const pop2 = await ctx.newPage(); await pop2.goto(`chrome-extension://${extId}/popup.html`);
  out.steps.popup_conn = await pop2.textContent("#conn");
  // l'onglet « actif » vu par la popup est la popup elle-même : on teste l'envoi multiple via le message du popup
  out.steps.multi = await pop2.evaluate((urls) => new Promise((r) => chrome.runtime.sendMessage({ type: "send", urls }, r)), cfg.multi);

  // 4) site désactivé : le navigateur télécharge lui-même
  await sw.evaluate((h) => chrome.storage.local.set({ cfg: { intercept: true, mode: "auto", minSizeMb: 1, exts: "", disabledSites: [h], cookieSites: [] } }), new URL(cfg.pageUrl).hostname);
  await page.bringToFront();
  const dl = page.waitForEvent("download", { timeout: 10000 }).catch(() => null);
  await page.click("#dl2"); const d = await dl; out.steps.site_disabled_browser_download = d ? d.suggestedFilename() : null;
  await sw.evaluate(() => chrome.storage.local.set({ cfg: { intercept: true, mode: "auto", minSizeMb: 1, exts: "", disabledSites: [], cookieSites: [] } }));

  // 5) cookies : opt-in par site → en-tête Cookie transmis au serveur d'origine
  await sw.evaluate((h) => chrome.storage.local.set({ cfg: { intercept: true, mode: "auto", minSizeMb: 1, exts: "", disabledSites: [], cookieSites: [h] } }), new URL(cfg.pageUrl).hostname);
  await ctx.addCookies([{ name: "sid", value: "E2ECOOKIE", url: cfg.pageUrl }]);
  out.steps.cookie_send = await sw.evaluate((u) => send([u], {}), cfg.cookieUrl);
  await sleep(4000);
  out.final = await native({ cmd: "state" });
} catch (e) { out.error = String(e && e.stack || e); }
finally { await ctx.close(); }
console.log("E2E_RESULT " + JSON.stringify(out));
