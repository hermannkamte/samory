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
  let last = null;
  for (let i = 0; i < 40; i++) { last = await native({ cmd: "state" }); if (last.jobs && last.jobs.some((j) => j.url.endsWith("/dl/report.bin"))) { out.steps.intercept = last.jobs.find((j) => j.url.endsWith("/dl/report.bin")); break; } await sleep(500); }
  if (!out.steps.intercept) out.steps.intercept_miss = last;   // diagnostic : état réel si l'interception n'a rien produit

  // 2) détection d'un flux vidéo (webRequest accordé dans la variante de test)
  const vp = await ctx.newPage(); await vp.goto(cfg.videoPage);
  const det = () => sw.evaluate(() => [...detected.values()].flatMap((m) => [...m.values()]).map((x) => ({ url: x.url, type: x.type, manifest: x.manifest })));
  for (let i = 0; i < 60 && !(await det()).some((x) => x.url.endsWith("clip.mp4")); i++) await sleep(250);       // attente par interrogation (15 s max), condition inchangée
  out.steps.detected = await det();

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
  await page.click("#dl2"); const d = await dl; out.steps.site_disabled_browser_download = d ? d.suggestedFilename() : null; if (d) await d.failure();       // attendre la fin : les réglages ne sont modifiés qu'après le téléchargement du navigateur (sinon course avec le gestionnaire)
  await sw.evaluate(() => chrome.storage.local.set({ cfg: { intercept: true, mode: "auto", minSizeMb: 1, exts: "", disabledSites: [], cookieSites: [] } }));

  // 5) cookies : opt-in par site → en-tête Cookie transmis au serveur d'origine
  await sw.evaluate((h) => chrome.storage.local.set({ cfg: { intercept: true, mode: "auto", minSizeMb: 1, exts: "", disabledSites: [], cookieSites: [h] } }), new URL(cfg.pageUrl).hostname);
  await ctx.addCookies([{ name: "sid", value: "E2ECOOKIE", url: cfg.pageUrl }]);
  out.steps.cookie_send = await sw.evaluate((u) => send([u], {}), cfg.cookieUrl);
  // 6) vidéo d'une page : session transmise par l'API cookies (navigateur ouvert), titre de la page comme nom d'affichage
  await ctx.addCookies([{ name: "SID", value: "PAGESESSION", url: cfg.videoPage }]);
  out.steps.page_send = await sw.evaluate((u) => sendPage(u), { url: cfg.videoPage, title: "Ma vidéo de test - YouTube" });
  for (let i = 0; i < 120; i++) { out.page_state = await native({ cmd: "state" }); const j = (out.page_state.jobs || []).find((x) => x.url === cfg.videoPage); if (j && ["done", "error"].includes(j.status)) { out.steps.page_job = j; break; } await sleep(250); }
  // 7) lien collé dans l'application (sans extension) : refus 403 -> l'hôte prévient l'extension -> session transmise automatiquement -> tâche reprise
  await ctx.addCookies([{ name: "SID", value: "GATE", url: cfg.gatedPage }]);
  const ga = await native({ cmd: "add", url: cfg.gatedPage, mode: "video" });
  for (let i = 0; i < 240; i++) { out.gated_state = await native({ cmd: "state" }); const j = (out.gated_state.jobs || []).find((x) => x.url === cfg.gatedPage); if (j) { if (!out.steps.gated_first && j.status === "error") out.steps.gated_first = "error"; if (j.status === "done") { out.steps.gated_job = j; break; } } await sleep(250); }
  if (!out.steps.gated_first) out.steps.gated_first = "queued";
  out.steps.foreign = await sw.evaluate(() => serveSessions([{ id: "0123456789", url: "http://example.org/v" }]));      // site non autorisé : aucune session envoyée
  out.steps.ping_ver = await native({ cmd: "ping", ext: "9.9.9", proto: 2, browser: "chromium" });
  out.steps.revoke = await sw.evaluate(() => revokeAll());
  const want = ["m1.bin", "m2.bin", "cookie.bin"];
  for (let i = 0; i < 80; i++) { out.final = await native({ cmd: "state" }); const J = out.final.jobs || []; if (want.every((w) => J.some((j) => j.url.endsWith(w) && ["done", "error"].includes(j.status)))) break; await sleep(250); }       // attente par interrogation : les trois téléchargements sont terminés (la requête avec cookie a donc eu lieu)
} catch (e) { out.error = String(e && e.stack || e); }
finally { await ctx.close(); }
console.log("E2E_RESULT " + JSON.stringify(out));
