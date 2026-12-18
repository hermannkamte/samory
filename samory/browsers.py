"""Navigateurs et profils installés (lecture locale de métadonnées uniquement : jamais de cookie lu ici — c'est yt-dlp qui les lit, en local, au moment du téléchargement)."""
import configparser, json, os, pathlib, re

SPEC = re.compile(r"^(chrome|edge|firefox|brave|opera|vivaldi|chromium)(?::([\w .\-]{1,64}))?$", re.I)
NAMES = {"chrome": "Google Chrome", "edge": "Microsoft Edge", "firefox": "Mozilla Firefox", "brave": "Brave", "opera": "Opera", "vivaldi": "Vivaldi", "chromium": "Chromium"}


def valid_spec(s) -> str:
    """« chrome » ou « chrome:Profile 1 » -> forme normalisée ; toute autre valeur est refusée (jamais passée telle quelle à yt-dlp)."""
    s = (s or "").strip()
    if not s: return ""
    m = SPEC.match(s)
    if not m: raise ValueError("navigateur ou profil invalide")
    return m.group(1).lower() + (":" + m.group(2) if m.group(2) else "")


def _chromium_dirs():
    la, ap = os.environ.get("LOCALAPPDATA", ""), os.environ.get("APPDATA", "")
    home = os.path.expanduser("~")
    return {"chrome": [la and f"{la}/Google/Chrome/User Data", f"{home}/.config/google-chrome"], "edge": [la and f"{la}/Microsoft/Edge/User Data", f"{home}/.config/microsoft-edge"],
            "brave": [la and f"{la}/BraveSoftware/Brave-Browser/User Data", f"{home}/.config/BraveSoftware/Brave-Browser"], "vivaldi": [la and f"{la}/Vivaldi/User Data"],
            "opera": [ap and f"{ap}/Opera Software/Opera Stable"], "chromium": [f"{home}/.config/chromium"]}


def _profiles_chromium(root: pathlib.Path):
    try: cache = json.loads((root / "Local State").read_text(encoding="utf-8")).get("profile", {}).get("info_cache", {})
    except (OSError, ValueError): cache = {}
    out = [{"id": k, "name": (v.get("name") or k)} for k, v in cache.items() if (root / k).is_dir() and SPEC.match("chrome:" + k)]
    return out or ([{"id": "Default", "name": "Default"}] if (root / "Default").is_dir() else [])


def _profiles_firefox():
    ap = os.environ.get("APPDATA", ""); root = pathlib.Path(ap + "/Mozilla/Firefox") if ap else pathlib.Path(os.path.expanduser("~/.mozilla/firefox"))
    ini = root / "profiles.ini"
    if not ini.exists(): return []
    cp = configparser.ConfigParser()
    try: cp.read(ini, encoding="utf-8")
    except configparser.Error: return []
    out = []
    for s in cp.sections():
        if s.lower().startswith("profile") and cp[s].get("path"):
            pid = pathlib.Path(cp[s]["path"]).name
            if SPEC.match("firefox:" + pid): out.append({"id": pid, "name": cp[s].get("name", pid)})
    return out


def detect() -> list:
    res = []
    for b, dirs in _chromium_dirs().items():
        for d in filter(None, dirs):
            p = pathlib.Path(d)
            if p.is_dir():
                pr = _profiles_chromium(p)
                if pr: res.append({"id": b, "name": NAMES[b], "profiles": pr}); break
    ff = _profiles_firefox()
    if ff: res.append({"id": "firefox", "name": NAMES["firefox"], "profiles": ff})
    return res
