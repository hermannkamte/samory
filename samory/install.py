"""Installation : composants (aria2 Windows vérifié par SHA-256) et enregistrement de l'hôte natif pour chaque navigateur."""
import hashlib, io, json, os, pathlib, shutil, stat, sys, urllib.request, zipfile
from . import paths

HOST_NAME = "com.hka.samory"
FIREFOX_ID = "samory@hermann-kamte.com"
# ID Chromium stable dérivé de la clé publique (extension/chromium-public-key.b64) ; `python extension/build.py` l'affiche
DEV_EXTENSION_ID = "hmioeomkggodbbaolgimiebjdeliccjk"
STORE_EXTENSION_ID = "bjkcfmjlecjpihnopchgbdphjgfmheek"      # fiche Chrome Web Store existante (v3) : à mettre à jour avec la v4
ARIA2 = {"url": "https://github.com/aria2/aria2/releases/download/release-1.37.0/aria2-1.37.0-win-64bit-build1.zip",
         "zip_sha256": "67d015301eef0b612191212d564c5bb0a14b5b9c4796b76454276a4d28d9b288",
         "exe": "aria2-1.37.0-win-64bit-build1/aria2c.exe",
         "exe_sha256": "be2099c214f63a3cb4954b09a0becd6e2e34660b886d4c898d260febfe9d70c2"}   # identique à l'empreinte épinglée par HKA Core


def fetch_aria2(dest_dir=None) -> str:
    """Windows x64 : télécharge l'archive officielle, vérifie les deux empreintes, extrait aria2c.exe. Refuse en cas d'écart."""
    dest = pathlib.Path(dest_dir or paths.bin_dir()); dest.mkdir(parents=True, exist_ok=True)
    data = urllib.request.urlopen(ARIA2["url"], timeout=120).read()
    if hashlib.sha256(data).hexdigest() != ARIA2["zip_sha256"]:
        raise RuntimeError("archive aria2 : SHA-256 inattendu — installation refusée")
    exe = zipfile.ZipFile(io.BytesIO(data)).read(ARIA2["exe"])
    if hashlib.sha256(exe).hexdigest() != ARIA2["exe_sha256"]:
        raise RuntimeError("aria2c.exe : SHA-256 inattendu — installation refusée")
    out = dest / "aria2c.exe"; out.write_bytes(exe)
    return str(out)


BROWSERS = {   # nom -> (famille, clé registre Windows, dossier Linux, dossier macOS)
    "chrome":   ("chromium", r"Google\Chrome", "~/.config/google-chrome", "~/Library/Application Support/Google/Chrome"),
    "edge":     ("chromium", r"Microsoft\Edge", "~/.config/microsoft-edge", "~/Library/Application Support/Microsoft Edge"),
    "brave":    ("chromium", r"BraveSoftware\Brave-Browser", "~/.config/BraveSoftware/Brave-Browser", "~/Library/Application Support/BraveSoftware/Brave-Browser"),
    "chromium": ("chromium", r"Chromium", "~/.config/chromium", "~/Library/Application Support/Chromium"),
    "vivaldi":  ("chromium", r"Vivaldi", "~/.config/vivaldi", "~/Library/Application Support/Vivaldi"),
    "opera":    ("chromium", r"Opera Software\Opera Stable", "~/.config/opera", "~/Library/Application Support/com.operasoftware.Opera"),
    "firefox":  ("firefox", r"Mozilla", "~/.mozilla", "~/Library/Application Support/Mozilla"),
}


def launcher() -> str:
    """Script exécutable sans argument (exigé par la messagerie native) qui lance `samory host`."""
    d = paths.home() / "native"; d.mkdir(exist_ok=True)
    frozen = getattr(sys, "frozen", False)
    if os.name == "nt":
        f = d / "samory-host.cmd"
        hostexe = paths.app_dir() / "samory-host.exe"          # exe console dédié (stdio requis par la messagerie native)
        cmd = f'"{hostexe}"' if frozen and hostexe.exists() else f'"{sys.executable}" {"" if frozen else "-m samory "}host'
        f.write_text(f'@echo off\r\n{cmd}\r\n', encoding="ascii")
    else:
        f = d / "samory-host.sh"
        f.write_text(f'#!/bin/sh\nexec "{sys.executable}" {"" if frozen else "-m samory "}host\n')
        f.chmod(f.stat().st_mode | stat.S_IXUSR)
    return str(f)


def manifest(family: str, ext_ids: list[str]) -> dict:
    m = {"name": HOST_NAME, "description": "Samory native messaging host", "path": launcher(), "type": "stdio"}
    if family == "chromium":
        m["allowed_origins"] = [f"chrome-extension://{i}/" for i in ext_ids]
    else:
        m["allowed_extensions"] = [FIREFOX_ID]
    return m


def _target_dir(browser: str, base_override=None) -> pathlib.Path:
    fam, win, lin, mac = BROWSERS[browser]
    if base_override: return pathlib.Path(base_override) / browser
    if sys.platform == "darwin": return pathlib.Path(os.path.expanduser(mac)) / ("NativeMessagingHosts")
    if browser == "firefox": return pathlib.Path(os.path.expanduser("~/.mozilla/native-messaging-hosts"))
    return pathlib.Path(os.path.expanduser(lin)) / "NativeMessagingHosts"


def register(browsers=None, ext_ids=None, base_override=None) -> dict:
    """Écrit le manifeste de l'hôte pour chaque navigateur (registre HKCU sous Windows, dossiers utilisateur ailleurs). Sans droits admin."""
    ext_ids = ext_ids or [DEV_EXTENSION_ID, STORE_EXTENSION_ID]
    done = {}
    for b in (browsers or BROWSERS):
        fam = BROWSERS[b][0]
        if fam == "chromium" and not ext_ids:
            done[b] = "ignoré : identifiant d'extension requis (--ext-id)"; continue
        mf = manifest(fam, ext_ids)
        if os.name == "nt" and not base_override:
            import winreg
            mdir = paths.home() / "native"; f = mdir / f"{HOST_NAME}.{b}.json"; f.write_text(json.dumps(mf, indent=2), encoding="utf-8")
            key = rf"Software\{BROWSERS[b][1]}\NativeMessagingHosts\{HOST_NAME}"
            with winreg.CreateKey(winreg.HKEY_CURRENT_USER, key) as k: winreg.SetValueEx(k, "", 0, winreg.REG_SZ, str(f))
            done[b] = f"HKCU\\{key}"
        else:
            d = _target_dir(b, base_override); d.mkdir(parents=True, exist_ok=True)
            f = d / f"{HOST_NAME}.json"; f.write_text(json.dumps(mf, indent=2), encoding="utf-8"); done[b] = str(f)
    return done


def unregister(browsers=None, base_override=None) -> list:
    out = []
    for b in (browsers or BROWSERS):
        if os.name == "nt" and not base_override:
            import winreg
            try: winreg.DeleteKey(winreg.HKEY_CURRENT_USER, rf"Software\{BROWSERS[b][1]}\NativeMessagingHosts\{HOST_NAME}"); out.append(b)
            except OSError: pass
        else:
            f = _target_dir(b, base_override) / f"{HOST_NAME}.json"
            if f.exists(): f.unlink(); out.append(b)
    return out


def cli(args):
    import argparse
    ap = argparse.ArgumentParser(prog="samory install-host")
    ap.add_argument("--browser", action="append", choices=list(BROWSERS)); ap.add_argument("--ext-id", action="append")
    ap.add_argument("--uninstall", action="store_true"); ap.add_argument("--fetch-aria2", action="store_true")
    a = ap.parse_args(args)
    if a.fetch_aria2: print("aria2c :", fetch_aria2())
    if a.uninstall: print("retiré :", unregister(a.browser)); return 0
    for b, r in register(a.browser, a.ext_id).items(): print(f"{b}: {r}")
    return 0


_EXES = {"chrome": ["chrome", "google-chrome", r"Google\Chrome\Application\chrome.exe"], "edge": ["microsoft-edge", r"Microsoft\Edge\Application\msedge.exe"],
         "brave": ["brave", "brave-browser", r"BraveSoftware\Brave-Browser\Application\brave.exe"], "opera": ["opera", r"Programs\Opera\opera.exe", r"Opera\opera.exe"],
         "vivaldi": ["vivaldi", r"Vivaldi\Application\vivaldi.exe"], "firefox": ["firefox", r"Mozilla Firefox\firefox.exe"]}


def browser_exe(name: str):
    """Chemin de l'exécutable du navigateur (None si absent)."""
    import shutil
    for c in _EXES.get(name, []):
        if os.name == "nt" and "\\" in c:
            for root in (os.environ.get("ProgramFiles"), os.environ.get("ProgramFiles(x86)"), os.environ.get("LOCALAPPDATA")):
                if root and os.path.isfile(os.path.join(root, c)): return os.path.join(root, c)
        else:
            w = shutil.which(c)
            if w: return w
    return None
