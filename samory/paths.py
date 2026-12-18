"""Emplacements des données. SAMORY_HOME permet une installation portable (config + données dans un seul dossier)."""
import os, sys, pathlib


def home() -> pathlib.Path:
    p = os.environ.get("SAMORY_HOME")
    if p:
        base = pathlib.Path(p)
    elif sys.platform == "win32":
        base = pathlib.Path(os.environ.get("LOCALAPPDATA") or pathlib.Path.home() / "AppData/Local") / "Samory"
    elif sys.platform == "darwin":
        base = pathlib.Path.home() / "Library/Application Support/Samory"
    else:
        base = pathlib.Path(os.environ.get("XDG_DATA_HOME") or pathlib.Path.home() / ".local/share") / "samory"
    base.mkdir(parents=True, exist_ok=True)
    return base


def file(name: str) -> pathlib.Path:
    return home() / name


def default_download_dir() -> str:
    return str(pathlib.Path.home() / "Downloads" / "Samory")


def legacy_files() -> dict:
    """Fichiers de la v3 (conservés tels quels lors de la migration)."""
    h = pathlib.Path.home()
    return {"config": h / "yt-dlp-config.json", "history": h / "yt-dlp-history.json", "queue": h / "yt-dlp-queue.json"}


def bin_dir():
    d = home() / "bin"
    d.mkdir(parents=True, exist_ok=True)
    return d
