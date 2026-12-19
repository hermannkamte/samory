import { T, applyTheme, applyI18n } from "./ui.js";
const api = globalThis.browser ?? globalThis.chrome;
const $ = (id) => document.getElementById(id);
const call = (m) => Promise.resolve(api.runtime.sendMessage(m)).then((v) => v || { ok: false }, () => ({ ok: false }));
const id = +new URLSearchParams(location.search).get("id");
let done = false, force = false, t = T();
const fmt = (n) => (n >= 1073741824 ? (n / 1073741824).toFixed(2) + " Go" : n >= 1048576 ? (n / 1048576).toFixed(1) + " Mo" : n >= 1024 ? Math.round(n / 1024) + " Ko" : n ? n + " o" : t.sizeUnknown);
// Boutons : Samory / navigateur / Annuler. Fermer la fenêtre = le navigateur reprend (géré par l'arrière-plan).
const decide = async (action) => {
  if (done) return; done = true;
  await call({ type: "decide", id, action, force: action === "samory" && force, remember: $("r-site").checked ? "site" : $("r-ext").checked ? "ext" : undefined });
  window.close();
};
(async () => {
  const cfg = (await call({ type: "cfg" })).cfg; t = T(cfg); applyTheme(cfg.theme); applyI18n(t);
  const { p } = await call({ type: "pending", id });
  if (!p) return window.close();
  $("name").textContent = p.name; $("host").textContent = p.host; $("size").textContent = fmt(p.size);
  $("r-host").textContent = p.host; $("r-ext-n").textContent = p.ext ? "." + p.ext : ""; if (!p.ext) $("r-ext").closest("label").hidden = true;
  if (p.dup) {
    const w = $("dup"); w.hidden = false; w.textContent = p.dup === "déjà téléchargé" ? t.dupDone(p.dupPath) : t.dupQueue;
    $("b-go").textContent = t.goAnyway; $("b-cancel").textContent = t.dontDl; force = p.dup === "déjà téléchargé";
    if (p.dup !== "déjà téléchargé") $("b-go").hidden = true;
  }
  $("b-go").onclick = () => decide("samory"); $("b-browser").onclick = () => decide("browser"); $("b-cancel").onclick = () => decide("cancel");
  (p.dup && p.dup !== "déjà téléchargé" ? $("b-browser") : $("b-go")).focus();
})();
