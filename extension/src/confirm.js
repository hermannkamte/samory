const api = globalThis.browser ?? globalThis.chrome;
const $ = (id) => document.getElementById(id);
const call = (m) => Promise.resolve(api.runtime.sendMessage(m)).then((v) => v || { ok: false }, () => ({ ok: false }));      // forme « promesse » : valable pour chrome.* et browser.* (Firefox refuse le rappel)
const fmt = (n) => (n >= 1073741824 ? (n / 1073741824).toFixed(2) + " Go" : n >= 1048576 ? (n / 1048576).toFixed(1) + " Mo" : n >= 1024 ? Math.round(n / 1024) + " Ko" : n ? n + " o" : "taille inconnue");
const id = +new URLSearchParams(location.search).get("id");
let done = false;
const decide = async (action) => {
  if (done) return; done = true;
  const o = { type: "decide", id, action };
  o.remember = $("r-site").checked ? "site" : $("r-ext").checked ? "ext" : undefined;
  if (action === "samory") o.force = !!window.__force;
  await call(o); window.close();
};
(async () => {
  const { p } = await call({ type: "pending", id });
  if (!p) return window.close();
  $("name").textContent = p.name; $("host").textContent = p.host; $("size").textContent = fmt(p.size);
  $("r-host").textContent = p.host; $("r-ext-n").textContent = p.ext ? "." + p.ext : ""; if (!p.ext) $("r-ext").parentElement.hidden = true;
  if (p.dup) {
    const w = $("dup"); w.hidden = false; w.className = "warn info";
    w.textContent = p.dup === "déjà téléchargé" ? `Déjà téléchargé par Samory (${p.dupPath || "historique"}).` : "Déjà dans la file de Samory.";
    $("b-go").textContent = "Télécharger quand même"; $("b-cancel").textContent = "Ne pas télécharger"; window.__force = p.dup === "déjà téléchargé";
    if (p.dup === "déjà dans la file") $("b-go").hidden = true;
  }
  if (p.off) $("off").hidden = false;
  $("b-go").onclick = () => decide("samory"); $("b-browser").onclick = () => decide("browser"); $("b-cancel").onclick = () => decide("cancel");
  $("b-go").focus();
})();
