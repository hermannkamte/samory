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
    if configured and os.path.isfile(configured):
        return configured
    return shutil.which(name)


def popen(cmd: list, **kw):
    """Jamais de shell : liste d'arguments uniquement."""
    assert isinstance(cmd, list) and not kw.get("shell")
    return subprocess.Popen(cmd, creationflags=NO_WINDOW, **kw)
