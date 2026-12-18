"""Fenêtre SAMORY : l'interface (page locale servie par le service) s'affiche dans une fenêtre d'application Edge/Chrome/Brave sans barre d'adresse
— navigateur déjà présent sur Windows, aucune dépendance. À défaut, navigateur par défaut."""
import os, subprocess, sys, webbrowser
from .. import config, install, paths
from ..service import find_running, spawn_headless


def _size():
    w, h = 1360, 860
    if os.name == "nt":
        try:
            import ctypes
            u = ctypes.windll.user32; u.SetProcessDPIAware()
            sw, sh = u.GetSystemMetrics(0), u.GetSystemMetrics(1)
            w, h = min(1500, int(sw * .86)), min(940, int(sh * .86))
        except Exception:
            pass
    return w, h


def app_window(url: str) -> bool:
    for name in ("edge", "chrome", "brave", "vivaldi", "opera"):
        exe = install.browser_exe(name)
        if not exe: continue
        w, h = _size()
        try:
            subprocess.Popen([exe, f"--app={url}", f"--user-data-dir={paths.home() / 'webview'}", f"--window-size={w},{h}", "--no-first-run", "--no-default-browser-check",
                              "--disable-features=Translate,msEdgeSidebarV2", "--disable-sync"], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            return True
        except OSError:
            continue
    return False


def main():
    config.migrate_from_v3()
    c = find_running() or spawn_headless()
    if not c:
        msg = "SAMORY n'a pas pu démarrer son service local (voir samory.log dans le dossier de données)."
        if os.name == "nt":
            import ctypes; ctypes.windll.user32.MessageBoxW(0, msg, "SAMORY", 0x10)
        else: print(msg, file=sys.stderr)
        return 1
    url = f"http://127.0.0.1:{c.base.rsplit(':', 1)[1]}/ui/#t={c.post('/api/ticket')['ticket']}"
    if not app_window(url): webbrowser.open(url)
    return 0
