// Captures visuelles de l'extension (popup, réglages, fenêtre de confirmation) en Clair/Sombre, pour comparaison avec le design D. Usage : node ext_shots.mjs <dossier extension> <profil> <sortie>
import { createRequire } from "module";
const require = createRequire("/opt/node22/lib/node_modules/");
const { chromium } = require("playwright");
const [extDir, prof, outDir] = process.argv.slice(2);
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
const ctx = await chromium.launchPersistentContext(prof, { headless: false, deviceScaleFactor: 2, args: [`--disable-extensions-except=${extDir}`, `--load-extension=${extDir}`, "--no-sandbox"] });
const sw = ctx.serviceWorkers()[0] || (await ctx.waitForEvent("serviceworker"));
const id = new URL(sw.url()).host;
const pend = { 999: { id: 999, url: "https://exemple.org/files/Rapport-annuel-2026.pdf", name: "Rapport-annuel-2026.pdf", host: "exemple.org", size: 18874368, ext: "pdf", mime: "application/pdf", dup: "", item: {} },
               998: { id: 998, url: "https://exemple.org/setup.exe", name: "setup.exe", host: "exemple.org", size: 0, ext: "exe", mime: "", dup: "déjà téléchargé", dupPath: "C:\\Users\\vous\\Downloads\\Samory\\setup.exe", item: {} } };
await sw.evaluate((p) => chrome.storage.session.set({ pend: p }), pend);
for (const [theme, scheme] of [["light", "light"], ["dark", "dark"]]) {
  await sw.evaluate((t) => chrome.storage.local.set({ cfg: { theme: t, lang: "fr" } }), theme);
  const pg = await ctx.newPage(); await pg.setViewportSize({ width: 380, height: 560 }); await pg.emulateMedia({ colorScheme: scheme });
  await pg.goto(`chrome-extension://${id}/popup.html`); await sleep(700);
  await pg.screenshot({ path: `${outDir}/ext-popup-${theme}.png` });
  await pg.click('[data-tab="set"]'); await sleep(300); await pg.screenshot({ path: `${outDir}/ext-settings-${theme}.png` });
  await pg.close();
  for (const cid of [999, 998]) {
    const c = await ctx.newPage(); await c.setViewportSize({ width: 580, height: 360 }); await c.emulateMedia({ colorScheme: scheme });
    await c.goto(`chrome-extension://${id}/confirm.html?id=${cid}`); await sleep(500);
    await c.screenshot({ path: `${outDir}/ext-confirm${cid === 998 ? "-dup" : ""}-${theme}.png` }); await c.close();
  }
}
await ctx.close();
