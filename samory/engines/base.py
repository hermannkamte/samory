import shutil, sys, os, subprocess

NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0)


class EngineError(RuntimeError):
    pass


class Status(dict):
    """state: active|waiting|paused|done|error ; total/done en octets ; speed octets/s ; conns ; name ; error ; followed ; uploaded"""
    def __init__(self, state, **kw):
        super().__init__(state=state, total=0, done=0, speed=0, conns=0, name="", error="", eta=None, uploaded=0)
        self.update(kw)


def which(name: str, configured: str = "") -> str | None:
    """Ordre : chemin configuré → composants mis à jour (données) → composants installés → PATH."""
    from .. import paths
    if configured and os.path.isfile(configured):
        return configured
    exe = name + (".exe" if os.name == "nt" else "")
    for d in (str(paths.bin_dir()), str(paths.app_dir() / "bin"), os.path.join(getattr(sys, "_MEIPASS", ""), "bin")):     # bin des données = mises à jour légères, prioritaire
        f = os.path.join(d, exe)
        if d and os.path.isfile(f):
            return f
    return shutil.which(name)


def popen(cmd: list, **kw):
    """Jamais de shell : liste d'arguments uniquement."""
    assert isinstance(cmd, list) and not kw.get("shell")
    return subprocess.Popen(cmd, creationflags=NO_WINDOW, **kw)


_ver_cache: dict = {}

def version_of(cmd: list, arg="--version") -> str:
    """Première ligne de `<exe> --version`, mise en cache (affichage fiable même avant le premier téléchargement)."""
    key = tuple(cmd)
    if key not in _ver_cache:
        try:
            r = subprocess.run(list(cmd) + [arg], capture_output=True, timeout=15, creationflags=NO_WINDOW, stdin=subprocess.DEVNULL)
            out = (r.stdout or b"").decode("utf-8", "replace").strip().splitlines()
            line = out[0] if out else ""
            import re
            m = re.search(r"(\d+(?:\.\d+){1,3}|\d{4}\.\d+\.\d+)", line)
            _ver_cache[key] = m.group(1) if m else line[:30]
        except Exception:
            _ver_cache[key] = ""
    return _ver_cache[key]
