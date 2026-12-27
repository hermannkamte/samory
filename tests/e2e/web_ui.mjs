// Pilote Chromium réel sur l'interface SAMORY (service réel). Entrée : variables SAMORY_PORT / SAMORY_TOKEN / SAMORY_VIDEO_URL. Sortie : JSON {checks, errors}.
import { chromium } from "/opt/node22/lib/node_modules/playwright/index.mjs";
const { SAMORY_PORT: port, SAMORY_TOKEN: token, SAMORY_VIDEO_URL: vurl, SAMORY_SHOTS: shots } = process.env;
const tick = async () => (await (await fetch(`http://127.0.0.1:${port}/api/ticket`, { method: "POST", headers: { Authorization: "Bearer " + token }, body: "{}" })).json()).ticket;
const checks = {}, errors = []; const ok = (k, v) => { checks[k] = !!v; };
const b = await chromium.launch(); const ctx = await b.newContext({ viewport: { width: 1600, height: 900 }, colorScheme: "light" });
const p = await ctx.newPage(); const ext = []; await ctx.route(u => !/^https?:\/\/(127\.0\.0\.1|localhost)[:\/]/.test(u.toString()) && !u.toString().startsWith("data:") && !u.toString().startsWith("about:"), r => { ext.push(r.request().url()); r.abort(); }); p.on("pageerror", e => errors.push(e.message));
const api = (path, body) => p.evaluate(async ([path, body, token]) => (await fetch(path, { method: body ? "POST" : "GET", headers: { Authorization: "Bearer " + token, "Content-Type": "application/json" }, body: body ? JSON.stringify(body) : undefined })).json(), [path, body, token]);
await fetch(`http://127.0.0.1:${port}/api/config`, { method: "POST", headers: { Authorization: "Bearer " + token }, body: JSON.stringify({ first_run_done: false }) });
await p.goto(`http://127.0.0.1:${port}/ui/#t=${await tick()}`); await p.waitForSelector(".page"); ok("premier lancement : assistant Extension", (await p.textContent(".page")).includes("Hôte natif"));
await p.click("button:has-text('Terminé')"); ok("assistant terminé mémorisé", (await api("/api/config")).first_run_done === true);
await p.goto("about:blank"); await p.goto(`http://127.0.0.1:${port}/ui/#t=${await tick()}`); await p.waitForSelector("tbody tr");
ok("token retiré de l'URL", !(await p.url()).includes(token) && !(await p.url()).includes("#t="));
ok("jeton obtenu par échange de billet", await p.evaluate(() => !!sessionStorage.getItem("samory_t")));
ok("lignes réelles", (await p.$$("tbody tr")).length >= 3);
ok("thème clair appliqué (Auto suit le système)", (await p.getAttribute("html", "data-theme")) === "light");
// filtres
await p.click(".chip:has-text('Terminés')"); const done = await p.$$eval("tbody tr", r => r.length);
const cnt = (await api("/api/state")).counts.done; ok("filtre Terminés = compteur réel", done === cnt);
await p.click(".chip:has-text('Tous')");
await p.click(".nav.cats button:has-text('Archives')"); ok("filtre catégorie Archives", (await p.$$eval("tbody tr td.name", r => r.every(x => /\.(zip|iso|rar|7z|tar|gz)$/i.test(x.textContent)))));
await p.click(".nav.cats button:has-text('Toutes')");
// menu contextuel
await (await p.$("tbody tr")).click({ button: "right" }); const items = await p.$$eval("#ctx button", e => e.map(x => x.textContent.trim()));
ok("menu contextuel complet", ["Ouvrir", "Ouvrir le dossier", "Copier le lien", "Copier le chemin", "Priorité +", "Priorité −", "Retélécharger", "Supprimer avec le fichier"].every(x => items.some(i => i.startsWith(x))));
if (shots) await p.screenshot({ path: shots + "/ctx.png" });
await p.keyboard.press("Escape"); await p.mouse.click(700, 500);
// thème, menu latéral, colonnes
await p.click(".theme button:has-text('Sombre')"); await p.waitForTimeout(500); ok("thème sombre appliqué", (await p.getAttribute("html", "data-theme")) === "dark");
await p.click(".theme button:has-text('Auto')");
await p.click(".collapse"); await p.waitForTimeout(300); ok("menu latéral rétracté", await p.$eval("#app", e => e.classList.contains("collapsed"))); await p.click(".collapse");
const th = await p.$("th[data-k=size] .rz"), bb = await th.boundingBox(); await p.mouse.move(bb.x + 3, bb.y + 8); await p.mouse.down(); await p.mouse.move(bb.x + 63, bb.y + 8, { steps: 5 }); await p.mouse.up(); await p.waitForTimeout(900);
const cfg = await api("/api/config"); ok("largeur de colonne redimensionnée et mémorisée", cfg.ui && cfg.ui.cols && cfg.ui.cols.size >= 150); ok("menu latéral : état mémorisé", cfg.ui && cfg.ui.collapsed === false);
ok("thème mémorisé côté service", cfg.theme === "auto");
const sp = await p.$(".hsplit"), sb = await sp.boundingBox(); await p.mouse.move(sb.x + 100, sb.y + 3); await p.mouse.down(); await p.mouse.move(sb.x + 100, sb.y - 60, { steps: 5 }); await p.mouse.up(); await p.waitForTimeout(900);
ok("hauteur du panneau de détail mémorisée", ((await api("/api/config")).ui || {}).dh > 250);
// ajout avec options (qualité / format) — l'URL est un fichier média local
await p.click("button:has-text('Options')"); await p.click(".pop .seg3 button:has-text('Vidéo MP4')");
await p.selectOption(".pop select >> nth=0", "720"); await p.selectOption(".pop select >> nth=1", "mkv"); await p.click(".pop button:has-text('OK')");
await p.fill("input[aria-label=Adresse]", vurl); await p.click("button.primary:has-text('Télécharger')"); await p.waitForTimeout(1500);
const j = (await api("/api/state")).jobs.find(x => x.url === vurl); ok("ajout : mode vidéo, 720p, mkv transmis au moteur", j && j.mode === "video" && j.quality === 720 && j.fmt === "mkv" && j.engine === "ytdlp");
// pause / reprise via la barre d'outils (attente par interrogation, jusqu'à 20 s : la condition reste stricte, seul le délai fixe de 1,8 s — sensible à la charge — disparaît)
const until = async (fn, ms = 20000) => { const t0 = Date.now(); while (Date.now() - t0 < ms) { if (await fn()) return true; await p.waitForTimeout(250); } return false; };
const jobOf = async (id) => (await api("/api/state")).jobs.find(x => x.id === id);
const first = (await api("/api/state")).jobs.find(x => ["active", "starting"].includes(x.status));
if (first) { await p.click(`tr[data-id="${first.id}"] td.name`); await p.click(".tb:has-text('Pause')"); ok("pause", await until(async () => (await jobOf(first.id)).status === "paused"));
  await p.click(".tb:has-text('Reprendre')"); await until(async () => (await jobOf(first.id)).status !== "paused"); const rs = await jobOf(first.id); ok("reprise " + rs.status + " " + rs.reason + " " + rs.error, ["active", "starting", "queued", "done"].includes(rs.status)); }
// vues
for (const [nav, txt] of [["Historique", "Historique"], ["Réseau", "Consommation"], ["Moteurs", "aria2"], ["Réglages", "Langue"], ["Extension", "Hôte natif"]]) { await p.click(`.nav:not(.cats) button:has-text('${nav}')`); await p.waitForTimeout(400); ok("vue " + nav, (await p.textContent(".page")).includes(txt)); }
await p.click(".nav:not(.cats) button:has-text('Téléchargements')");
// résolutions
for (const [w, h] of [[1024, 640], [1366, 768], [1920, 1080], [2560, 1440], [800, 600]]) { await p.setViewportSize({ width: w, height: h }); await p.waitForTimeout(400);
  ok(`${w}×${h} : pas de débordement horizontal`, await p.evaluate(() => document.documentElement.scrollWidth <= innerWidth + 1)); ok(`${w}×${h} : liste visible`, (await (await p.$(".listwrap")).boundingBox()).height > 60);
  if (shots) await p.screenshot({ path: `${shots}/r${w}x${h}.png` }); }
ok("aucune requête hors de la machine (interface utilisable sans Internet)", ext.length === 0); if (ext.length) errors.push(ext.join(","));
console.log(JSON.stringify({ checks, errors })); await b.close();
