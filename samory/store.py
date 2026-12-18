"""Stockage JSON atomique, thread-safe. Un fichier corrompu est mis de côté (.corrupt) et non écrasé en silence."""
import json, os, threading, time, pathlib

_locks: dict = {}
_glock = threading.Lock()


def _lock(path) -> threading.RLock:
    with _glock:
        return _locks.setdefault(str(path), threading.RLock())


def read(path, default):
    p = pathlib.Path(path)
    with _lock(p):
        if not p.exists():
            return default
        try:
            return json.loads(p.read_text(encoding="utf-8-sig"))
        except (OSError, ValueError):
            try:
                os.replace(p, p.with_suffix(p.suffix + f".corrupt-{int(time.time())}"))
            except OSError:
                pass
            return default


def write(path, data, private=False):
    p = pathlib.Path(path)
    with _lock(p):
        p.parent.mkdir(parents=True, exist_ok=True)
        tmp = p.with_name(f".{p.name}.{os.getpid()}.tmp")
        tmp.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")
        if private and os.name == "posix":
            os.chmod(tmp, 0o600)
        os.replace(tmp, p)


def update(path, default, fn, private=False):
    """Lecture-modification-écriture sous verrou."""
    with _lock(path):
        data = read(path, default)
        out = fn(data)
        write(path, data if out is None else out, private)
        return data if out is None else out
