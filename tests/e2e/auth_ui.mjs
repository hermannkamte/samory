// Chromium réel : erreur d'authentification -> message français -> consentement (navigateur/profil) -> relance depuis le message.
import { chromium } from "/opt/node22/lib/node_modules/playwright/index.mjs";
const { SAMORY_PORT: port, SAMORY_TOKEN: token, SAMORY_SHOTS: shots } = process.env;
const tick = async () => (await (await fetch(`http://127.0.0.1:${port}/api/ticket`, { method: "POST", headers: { Authorization: "Bearer " + token }, body: "{}" })).json()).ticket;
const checks = {}, errors = []; const ok = (k, v) => { checks[k] = !!v; };
const b = await chromium.launch(); const p = await (await b.newContext({ viewport: { width: 1500, height: 850 } })).newPage(); p.on("pageerror", e => errors.push(e.message));
await fetch(`http://127.0.0.1:${port}/api/config`, { method: "POST", headers: { Authorization: "Bearer " + token }, body: JSON.stringify({ first_run_done: true }) });
await p.goto(`http://127.0.0.1:${port}/ui/#t=${await tick()}`); await p.waitForSelector("tbody tr");
const pill = p.locator("tbody tr .pill:has-text('connexion')").first(); await pill.waitFor({ timeout: 15000 });
const txt = await pill.textContent(); ok("message d'erreur en français", /session de votre navigateur/.test(txt) && !/Sign in/.test(txt));
ok("bouton de relance dans la ligne", await p.locator("tbody tr button[title^='Utiliser ma session']").count() === 1);
await pill.click(); await p.waitForSelector(".modal .box");
const body = await p.textContent(".modal .box"); ok("consentement explicite affiché", /ni envoyés/.test(body) && /Autoriser et relancer/.test(body));
const opts = await p.$$eval(".modal select >> nth=0", e => e.map(x => x.textContent)); ok("sélecteur de navigateur", opts.join("").includes("Firefox"));
if (shots) await p.screenshot({ path: shots + "/auth-dialog.png" });
await p.selectOption(".modal select >> nth=0", "firefox"); await p.click(".modal button:has-text('Autoriser et relancer')");
await p.locator("tbody tr .pill:has-text('Terminé')").first().waitFor({ timeout: 20000 }); ok("téléchargement relancé depuis le message, puis terminé", true);
ok("fenêtre fermée", await p.locator(".modal").count() === 0);
await b.close(); console.log(JSON.stringify({ checks, errors }));
