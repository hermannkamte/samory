"""Compatibilité HKA Network Governor — SANS dupliquer sa gouvernance.
SAMORY est un « système » (id `samory`) du gouverneur : il lui déclare les octets transférés (Port.record), lui demande
l'admission avant un gros transfert (Port.admit) et lit son instantané/profil pour l'afficher. Gouverneur absent,
périmé ou illisible ⇒ fail-open : aucun téléchargement n'est ralenti ni bloqué par ce module."""
import json, os, pathlib, sys, time, threading
from urllib.parse import urlparse

SYSTEM = "samory"
STALE_S = 300


def governor_home(cfg=None) -> pathlib.Path:
    p = (cfg or {}).get("governor_home") or os.environ.get("HKANET_HOME")
    if not p:
        if os.environ.get("LOCALAPPDATA"):
            p = os.path.join(os.environ["LOCALAPPDATA"], "HKA", "network-governor")
        else:
            p = os.path.join(os.environ.get("XDG_DATA_HOME") or os.path.expanduser("~/.local/share"), "hka-network-governor")
    return pathlib.Path(p)


class Governor:
    def __init__(self, cfg=None):
        self.home = governor_home(cfg)
        self._port = None
        self._tried = False
        self._lock = threading.Lock()

    def installed(self) -> bool:
        return (self.home / "config.json").exists()

    def _client(self):
        with self._lock:
            if self._tried:
                return self._port
            self._tried = True
            if not self.installed():
                return None
            try:
                repo = os.environ.get("HKA_NETGOV_REPO")
                if repo and repo not in sys.path:
                    sys.path.append(repo)
                from hkanet.port import Port
                self._port = Port(SYSTEM, home=str(self.home))
            except Exception:
                self._port = None
            return self._port

    def view(self) -> dict:
        """Instantané scoped `state/snapshots/samory.json`. Ne lève jamais."""
        f = self.home / "state" / "snapshots" / f"{SYSTEM}.json"
        if not self.installed() and not f.exists():
            return {"available": False, "reason": "not_installed"}
        try:
            age = max(0, round(time.time() - f.stat().st_mtime))
            snap = json.loads(f.read_text(encoding="utf-8-sig"))
            if snap.get("schema") != "hka-net-snapshot/1":
                raise ValueError
        except FileNotFoundError:
            return {"available": False, "reason": "no_snapshot_yet (système « samory » non enregistré ?)"}
        except (OSError, ValueError):
            return {"available": False, "reason": "unreadable"}
        return {"available": True, "stale": age > STALE_S, "age_s": age, "mode": snap.get("mode"),
                "profile": (snap.get("profile") or {}).get("profile") if isinstance(snap.get("profile"), dict) else snap.get("profile"),
                "today": ((snap.get("totals") or {}).get("today") or {}).get("internet"),
                "month": ((snap.get("totals") or {}).get("month") or {}).get("internet")}

    def admit(self, job: dict):
        """(autorisé, raison). Toujours True si gouverneur absent/en observation/en erreur."""
        p = self._client()
        if not p:
            return True, ""
        try:
            d = p.admit("bulk_download", dest_host=urlparse(job["url"]).hostname, est_bytes=job.get("est_size") or job.get("total") or None,
                        justification="téléchargement utilisateur Samory")
            return (bool(d.proceed), "" if d.proceed else f"gouverneur réseau : {d.verdict} — {d.reason}")
        except Exception:
            return True, ""

    def record(self, job: dict, rx: int, tx: int = 0):
        p = self._client()
        if not p or (rx <= 0 and tx <= 0):
            return
        try:
            p.record("bulk_download", url=job["url"], host=urlparse(job["url"]).hostname, rx=int(rx), tx=int(tx),
                     exactness="estimated", basis="payload-bytes")
        except Exception:
            pass
