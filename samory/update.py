"""Mise à jour légère : on ne retélécharge que ce qui a changé.
- Moteurs (aria2, yt-dlp, FFmpeg, deno) : comparés composant par composant (SHA-256 des fichiers installés vs `engines.json` de la release) ; seuls les composants différents sont téléchargés,
  vérifiés (SHA-256 de l'archive, puis de chaque fichier) et posés dans <données>/bin, prioritaire sur le dossier de l'application.
- Application : archive `SAMORY-App-x64.zip` (sans moteurs) vérifiée par SHA256SUMS.txt, installée par un script qui attend l'arrêt de SAMORY puis relance.
Source : releases GitHub du dépôt (ou SAMORY_UPDATE_URL, pour les tests). Rien n'est envoyé à propos de l'utilisateur."""
import hashlib, io, json, os, re, subprocess, sys, tempfile, threading, urllib.parse, urllib.request, zipfile
from . import __version__, paths, security

DEFAULT_API = "https://api.github.com/repos/hermannkamte/samory/releases?per_page=10"
MAX_ASSET = 400 << 20


ALLOWED_HOSTS = ("api.github.com", "github.com", "objects.githubusercontent.com", "release-assets.githubusercontent.com")


def _check_url(url: str):
    """Mises à jour : HTTPS vers GitHub uniquement (boucle locale tolérée pour les tests). Jamais d'hôte arbitraire ni de HTTP clair."""
    u = urllib.parse.urlparse(url)
    if u.scheme == "https" and u.hostname in ALLOWED_HOSTS: return
    if u.scheme == "http" and u.hostname in ("127.0.0.1", "localhost"): return
    raise security.Rejected("source de mise à jour non autorisée")


def _get(url, timeout=60, limit=MAX_ASSET) -> bytes:
    _check_url(url)
    req = urllib.request.Request(url, headers={"User-Agent": "Samory-updater", "Accept": "application/octet-stream, application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        data = r.read(limit + 1)
    if len(data) > limit: raise security.Rejected("fichier de mise à jour trop volumineux")
    return data


def sha(b: bytes) -> str: return hashlib.sha256(b).hexdigest()


def parse(v: str):
    """4.0.1-rc.1 < 4.0.1 < 4.1.0"""
    m = re.match(r"v?(\d+)\.(\d+)\.(\d+)(?:-rc\.?(\d+))?", v)
    if not m: return (0, 0, 0, 0, 0)
    a, b, c, rc = m.groups(); return (int(a), int(b), int(c), 0 if rc else 1, int(rc or 0))


def installed_manifest() -> dict:
    for d in (paths.bin_dir(), paths.app_dir() / "bin"):
        f = d / "engines.json"
        if f.exists():
            try: return json.loads(f.read_text(encoding="utf-8"))
            except (OSError, ValueError): pass
    return {}


def _installed_sha(name, comp) -> dict:
    """SHA-256 réellement présents sur le disque (jamais le simple dire du manifeste)."""
    out = {}
    for fn in comp.get("files", {}):
        for d in (paths.bin_dir(), paths.app_dir() / "bin"):
            f = d / fn
            if f.is_file(): out[fn] = hashlib.sha256(f.read_bytes()).hexdigest(); break
    return out


def check(allow_prerelease=None) -> dict:
    api = os.environ.get("SAMORY_UPDATE_URL") or DEFAULT_API
    rels = json.loads(_get(api, 20, 5 << 20))
    pre = "rc" in __version__ if allow_prerelease is None else allow_prerelease
    rels = [r for r in rels if not r.get("draft") and (pre or not r.get("prerelease"))]
    if not rels: return {"current": __version__, "newer": False, "engines": [], "message": "aucune version publiée"}
    rel = max(rels, key=lambda r: parse(r["tag_name"]))
    assets = {a["name"]: a["browser_download_url"] for a in rel.get("assets", [])}
    res = {"current": __version__, "latest": rel["tag_name"].lstrip("v"), "prerelease": bool(rel.get("prerelease")), "newer": parse(rel["tag_name"]) > parse(__version__),
           "app": bool(assets.get("SAMORY-App-x64.zip")), "engines": [], "notes": (rel.get("body") or "")[:600], "_assets": assets}
    if "engines.json" in assets:
        want = json.loads(_get(assets["engines.json"], 20, 1 << 20)).get("components", {})
        for name, comp in want.items():
            have = _installed_sha(name, comp)
            if have != comp["files"]: res["engines"].append({"name": name, "version": comp.get("version", ""), "size": comp.get("size", 0), "asset": comp["asset"], "asset_sha256": comp["asset_sha256"], "files": comp["files"]})
    res["download_bytes"] = sum(e["size"] for e in res["engines"])
    return res


def apply_engines(plan: dict, progress=lambda m: None) -> list:
    done = []; dest = paths.bin_dir()
    for e in plan["engines"]:
        progress(f"Téléchargement {e['name']} {e['version']}…")
        data = _get(plan["_assets"][e["asset"]])
        if sha(data) != e["asset_sha256"]: raise security.Rejected(f"{e['name']} : SHA-256 de l'archive inattendu — mise à jour refusée")
        z = zipfile.ZipFile(io.BytesIO(data)); staged = {}
        for fn, want in e["files"].items():
            b = z.read(fn)                                           # noms plats attendus : aucun chemin d'archive n'est utilisé
            if sha(b) != want: raise security.Rejected(f"{fn} : SHA-256 inattendu — mise à jour refusée")
            staged[fn] = b
        for fn, b in staged.items():                                 # tout est vérifié avant la moindre écriture
            tmp = dest / (fn + ".new"); tmp.write_bytes(b)
            try: os.replace(tmp, dest / fn)
            except PermissionError: raise security.Rejected(f"{fn} est en cours d'utilisation : fermez SAMORY et relancez la mise à jour")
        done.append(e["name"])
    if done:                                                          # manifeste local fusionné
        man = installed_manifest(); comps = man.get("components", {})
        want = json.loads(_get(plan["_assets"]["engines.json"], 20, 1 << 20)); comps.update({n: want["components"][n] for n in done})
        (dest / "engines.json").write_text(json.dumps({"schema": 1, "components": comps}, indent=2), encoding="utf-8")
    return done


def stage_app(plan: dict, progress=lambda m: None) -> str:
    a = plan["_assets"]
    if "SAMORY-App-x64.zip" not in a or "SHA256SUMS.txt" not in a: raise security.Rejected("cette version n'a pas d'archive de mise à jour de l'application")
    sums = _get(a["SHA256SUMS.txt"], 20, 1 << 20).decode("utf-8", "replace")
    want = next((l.split()[0] for l in sums.splitlines() if l.strip().endswith("SAMORY-App-x64.zip")), None)
    progress("Téléchargement de l'application…"); data = _get(a["SAMORY-App-x64.zip"])
    if not want or sha(data) != want.lower(): raise security.Rejected("SAMORY-App-x64.zip : SHA-256 inattendu — mise à jour refusée")
    root = paths.home() / "update" / "app"
    import shutil; shutil.rmtree(root, ignore_errors=True); root.mkdir(parents=True)
    z = zipfile.ZipFile(io.BytesIO(data))
    for n in z.namelist():
        t = (root / n).resolve()
        if root.resolve() not in t.parents and t != root.resolve(): raise security.Rejected("archive invalide")
    z.extractall(root)
    return str(root)


def restart_and_apply(staged: str | None = None):
    """Windows : script PowerShell détaché — attend l'arrêt de ce processus, copie l'application préparée (si fournie), relance SAMORY."""
    q = lambda p: "'" + re.sub("(['\u2018\u2019\u201a\u201b])", r"\1\1", str(p)) + "'"          # littéral PowerShell : l'apostrophe d'un nom de dossier ne peut pas casser (ni injecter dans) la commande
    copy = f"Copy-Item -Path {q(str(staged) + chr(92) + '*')} -Destination {q(paths.app_dir())} -Recurse -Force; " if staged else ""
    ps = f"Wait-Process -Id {os.getpid()} -ErrorAction SilentlyContinue; Start-Sleep 1; {copy}Start-Process -FilePath {q(pathlib_exe())}"
    subprocess.Popen(["powershell", "-NoProfile", "-WindowStyle", "Hidden", "-Command", ps], creationflags=0x08000008, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def pathlib_exe():
    return paths.app_dir() / "Samory.exe"


class Job:
    """État d'une mise à jour en cours (une à la fois)."""
    def __init__(self): self.state = {"running": False, "message": "", "error": "", "done": []}; self.lock = threading.Lock()

    def run(self, what: str, plan: dict):
        with self.lock:
            if self.state["running"]: raise security.Rejected("mise à jour déjà en cours")
            self.state = {"running": True, "message": "Préparation…", "error": "", "done": []}
        def work():
            try:
                if what == "engines": self.state["done"] = apply_engines(plan, lambda m: self.state.update(message=m))
                else: self.state["staged"] = stage_app(plan, lambda m: self.state.update(message=m))
                self.state["message"] = "Terminé — redémarrage nécessaire"
            except Exception as ex: self.state["error"] = security.redact(str(ex))[:300]
            finally: self.state["running"] = False
        threading.Thread(target=work, daemon=True).start()
