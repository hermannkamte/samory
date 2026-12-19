"""Configuration, profils réseau et migration depuis la v3 (copie : les anciens fichiers ne sont jamais modifiés)."""
import copy, os, shutil
from . import paths, secret, store

DEFAULTS = {
    "output_dir": paths.default_download_dir(),
    "language": "fr", "theme": "auto", "max_concurrent": 3,
    "connections_per_server": 8, "split": 8,
    "speed_limit_kbps": 0,               # 0 = illimité
    "economy_mode": False,
    "daily_cap_mb": 0, "monthly_cap_mb": 0,   # 0 = pas de plafond
    "network_profile": "normal",
    "proxy": "", "no_proxy": "",                          # http://host:port ; l'authentification se règle via proxy_user/proxy_pass
    "proxy_user": "", "proxy_pass": "",
    "aria2_path": "", "ytdlp_path": "", "ffmpeg_path": "",
    "verify_checksum": True,
    "skip_duplicates": True,
    "profiles": {
        "normal":   {"speed_limit_kbps": 0,   "max_concurrent": 3, "connections": 8, "economy": False},
        "economie": {"speed_limit_kbps": 512, "max_concurrent": 1, "connections": 2, "economy": True},
        "rapide":   {"speed_limit_kbps": 0,   "max_concurrent": 5, "connections": 16, "economy": False},
    },
    "browser": {"intercept": True, "min_size_mb": 1, "disabled_sites": [], "extensions": []},
    "migrated_v3": False,
    "first_run_done": False,
    "ui": {},                              # préférences d'interface (largeurs de colonnes, panneaux, menu latéral)
    "deno_path": "",
}
FILE = "config.json"


def load() -> dict:
    cfg = copy.deepcopy(DEFAULTS)
    saved = store.read(paths.file(FILE), {})
    for k, v in saved.items():
        if isinstance(v, dict) and isinstance(cfg.get(k), dict):
            cfg[k].update(v)
        else:
            cfg[k] = v
    cfg.pop("cookies_from_browser", None)            # ancien réglage persistant (RC.1-RC.6) : plus jamais appliqué à tous les téléchargements
    cfg["proxy_pass"] = secret.unprotect(cfg.get("proxy_pass", ""))      # en mémoire : clair ; sur disque : protégé (DPAPI sous Windows)
    return cfg


def save(cfg: dict):
    disk = dict(cfg); disk["proxy_pass"] = secret.protect(cfg.get("proxy_pass", ""))
    store.write(paths.file(FILE), disk, private=True)   # mot de passe proxy protégé par DPAPI sous Windows


def public(cfg: dict) -> dict:
    """Vue sans secret, pour l'API locale et les journaux."""
    c = copy.deepcopy(cfg)
    c["proxy_pass"] = "***" if c.get("proxy_pass") else ""
    return c


def effective(cfg: dict) -> dict:
    """Paramètres effectifs après application du profil réseau et du mode économique."""
    prof = cfg["profiles"].get(cfg.get("network_profile"), cfg["profiles"]["normal"])
    eff = {
        "speed_limit_kbps": cfg["speed_limit_kbps"] or prof["speed_limit_kbps"],
        "max_concurrent": min(cfg["max_concurrent"], prof["max_concurrent"]) if cfg.get("network_profile") != "normal" else cfg["max_concurrent"],
        "connections": min(cfg["connections_per_server"], prof["connections"]) if cfg.get("network_profile") != "normal" else cfg["connections_per_server"],
        "economy": bool(cfg["economy_mode"] or prof["economy"]),
    }
    if eff["economy"]:
        eff["max_concurrent"] = 1
        eff["connections"] = min(eff["connections"], 2)
        if not eff["speed_limit_kbps"]:
            eff["speed_limit_kbps"] = 1024
    return eff


def migrate_from_v3() -> dict:
    """Importe config/historique/file v3 (copie). Idempotent. Retourne ce qui a été importé."""
    cfg = load()
    if cfg.get("migrated_v3"):
        return {}
    done = {}
    old = paths.legacy_files()
    if old["config"].exists():
        o = store.read(old["config"], {})
        for k in ("output_dir", "language", "theme", "max_concurrent"):
            if k in o:
                cfg[k] = o[k]
        done["config"] = True
    if old["history"].exists() and not paths.file("history.json").exists():
        shutil.copy2(old["history"], paths.file("history.json")); done["history"] = True
    if old["queue"].exists() and not paths.file("v3-queue.json").exists():
        shutil.copy2(old["queue"], paths.file("v3-queue.json")); done["queue"] = True
    cfg["migrated_v3"] = True
    save(cfg)
    return done
