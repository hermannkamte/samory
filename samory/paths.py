"""Emplacements des données. SAMORY_HOME permet une installation portable (config + données dans un seul dossier)."""
import os, sys, pathlib


def app_dir() -> pathlib.Path:
    """Dossier de l'application (exe figé) ou racine du dépôt."""
    return pathlib.Path(sys.executable).parent if getattr(sys, "frozen", False) else pathlib.Path(__file__).resolve().parent.parent


def portable() -> bool:
    return getattr(sys, "frozen", False) and (app_dir() / "portable.flag").exists()


def home() -> pathlib.Path:
    p = os.environ.get("SAMORY_HOME")
    if not p and portable():
        p = str(app_dir() / "data")                     # version portable : tout reste dans le dossier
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


def legal_dir() -> pathlib.Path:
    """Textes juridiques distribués (LICENSE, THIRD_PARTY_LICENSES, PRIVACY…) : dossier « legal » de l'application installée, ou racine du dépôt."""
    return app_dir() / "legal" if getattr(sys, "frozen", False) else app_dir()
