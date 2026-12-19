// Interface commune popup + fenêtre de confirmation : thème (Clair/Sombre/Auto, comme l'application) et langue (FR/EN). Aucune dépendance.
const api = globalThis.browser ?? globalThis.chrome;
const D = {
  fr: { det: "Détecté", links: "Liens", queue: "File", set: "Réglages", all: "tout", dl: "Télécharger", speed: "Vitesse", active: "Actifs", today: "Aujourd'hui", qpause: "Pause file", qresume: "Reprendre la file", open: "Ouvrir Samory",
    intercept: "Intercepter les téléchargements du navigateur", mode: "Quand un téléchargement est détecté", ask: "Demander", auto: "Envoyer directement", exts: "Types interceptés", extsH: "(vide = usuels ; * = tous)", excl: "Types exclus", sites: "Sites exclus",
    sitesH: "(séparés par espace)", thisSite: "Actif sur ce site", minmb: "Taille minimale (Mo)", eco: "Mode économique", prof: "Profil réseau", detect: "Détection des flux et médias", detectH: "(désactivée par défaut ; demande l'accès aux sites)",
    cookies: "Envoyer les cookies de ce site", cookiesH: "(liens authentifiés)", theme: "Thème", light: "Clair", dark: "Sombre", themeAuto: "Auto", enable: "Activer", enabled: "Activé", note: "Les données restent sur cet ordinateur : l'extension ne parle qu'à l'application Samory locale.",
    filter: "Filtrer (ex. .pdf .zip)", selAll: "tout sélectionner", offline: "HORS LIGNE", local: "LOCAL", none: "Aucun téléchargement.", noLinks: "Aucun lien sur cette page.", noDet: "Aucune ressource détectée sur cet onglet.", detOff: "Détection désactivée : activez-la dans Réglages.",
    pick: "Sélectionnez au moins un élément.", sending: "Envoi…", sent: (n) => `✓ ${n} élément(s) envoyé(s) à Samory`, fail: "Échec — l'application est-elle installée ?", openHint: "Ouvrez l'application Samory depuis le menu Démarrer / le lanceur.", detOn: "Détection activée (rechargez la page).", noApp: "Application Samory introuvable",
    cTitle: "Télécharger ce fichier ?", cGo: "Télécharger avec Samory", cBrowser: "Télécharger avec le navigateur", cCancel: "Annuler", cNeverSite: "Ne plus intercepter les téléchargements de", cNeverExt: "Ne plus intercepter les fichiers", sizeUnknown: "taille inconnue",
    dupDone: (p) => `Déjà téléchargé par Samory (${p || "historique"}).`, dupQueue: "Déjà dans la file de Samory.", goAnyway: "Télécharger quand même", dontDl: "Ne pas télécharger", closeNote: "Fermer cette fenêtre laisse le navigateur télécharger.",
    mLink: "Télécharger le lien avec Samory", mMedia: "Télécharger ce média avec Samory", mPage: "Télécharger le média de cette page (yt-dlp)", mSel: "Télécharger les liens sélectionnés", mOff: "Désactiver l'interception Samory", mOn: "Activer l'interception Samory" },
  en: { det: "Detected", links: "Links", queue: "Queue", set: "Settings", all: "all", dl: "Download", speed: "Speed", active: "Active", today: "Today", qpause: "Pause queue", qresume: "Resume queue", open: "Open Samory",
    intercept: "Intercept browser downloads", mode: "When a download is detected", ask: "Ask", auto: "Send directly", exts: "Intercepted types", extsH: "(empty = usual ones; * = all)", excl: "Excluded types", sites: "Excluded sites",
    sitesH: "(space-separated)", thisSite: "Active on this site", minmb: "Minimum size (MB)", eco: "Economy mode", prof: "Network profile", detect: "Stream and media detection", detectH: "(off by default; asks for site access)",
    cookies: "Send this site's cookies", cookiesH: "(authenticated links)", theme: "Theme", light: "Light", dark: "Dark", themeAuto: "Auto", enable: "Enable", enabled: "Enabled", note: "Data stays on this computer: the extension only talks to the local Samory application.",
    filter: "Filter (e.g. .pdf .zip)", selAll: "select all", offline: "OFFLINE", local: "LOCAL", none: "No downloads.", noLinks: "No links on this page.", noDet: "No resource detected on this tab.", detOff: "Detection is off: enable it in Settings.",
    pick: "Select at least one item.", sending: "Sending…", sent: (n) => `✓ ${n} item(s) sent to Samory`, fail: "Failed — is the application installed?", openHint: "Open the Samory application from the Start menu / launcher.", detOn: "Detection enabled (reload the page).", noApp: "Samory application not found",
    cTitle: "Download this file?", cGo: "Download with Samory", cBrowser: "Download with the browser", cCancel: "Cancel", cNeverSite: "Stop intercepting downloads from", cNeverExt: "Stop intercepting files of type", sizeUnknown: "unknown size",
    dupDone: (p) => `Already downloaded by Samory (${p || "history"}).`, dupQueue: "Already in Samory's queue.", goAnyway: "Download anyway", dontDl: "Don't download", closeNote: "Closing this window lets the browser download.",
    mLink: "Download link with Samory", mMedia: "Download this media with Samory", mPage: "Download this page's media (yt-dlp)", mSel: "Download selected links", mOff: "Turn Samory interception off", mOn: "Turn Samory interception on" },
};
export const lang = (cfg) => { const l = (cfg && cfg.lang) || (api.i18n && api.i18n.getUILanguage ? api.i18n.getUILanguage() : navigator.language) || "fr"; return String(l).toLowerCase().startsWith("fr") ? "fr" : "en"; };
export const T = (cfg) => D[lang(cfg)] || D.fr;
export { D };
// Thème : mêmes règles que l'application (data-theme = light | dark ; Auto suit le système).
export function applyTheme(mode) {
  const dark = mode === "dark" || ((!mode || mode === "auto") && matchMedia("(prefers-color-scheme: dark)").matches);
  document.documentElement.dataset.theme = dark ? "dark" : "light";
}
export function applyI18n(t) { document.querySelectorAll("[data-t]").forEach((e) => { const v = t[e.dataset.t]; if (typeof v === "string") e.textContent = v; }); document.querySelectorAll("[data-ph]").forEach((e) => { e.placeholder = t[e.dataset.ph]; }); }
