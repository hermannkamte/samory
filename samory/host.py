"""Hôte de messagerie native (extension navigateur ⇄ SAMORY). Client fin de l'API locale : n'exécute aucun téléchargement lui-même.
Protocole : messages JSON précédés de 4 octets (longueur, ordre natif). Commandes en liste blanche, entrées validées."""
import re
import json, struct, sys, threading, time
from . import __version__
from .service import find_running, spawn_headless
from . import security
from .manager import PROTO, MIN_EXT_PROTO

MAX_IN = 8 * 1024 * 1024
CMDS = {"ping", "add", "add_many", "state", "job", "queue_pause", "config", "probe", "set_config", "duplicate", "sessions_pending", "job_session", "revoke_sessions"}
CFG_KEYS = {"economy_mode", "network_profile", "speed_limit_kbps"}       # seuls réglages modifiables depuis le navigateur
_out = threading.Lock()


def read_msg(stream=None):
    stream = stream or sys.stdin.buffer
    raw = stream.read(4)
    if len(raw) < 4: return None
    n = struct.unpack("=I", raw)[0]
    if n > MAX_IN: raise ValueError("message trop grand")
    return json.loads(stream.read(n).decode("utf-8"))


def send_msg(obj, stream=None):
    stream = stream or sys.stdout.buffer
    b = json.dumps(obj, ensure_ascii=False).encode("utf-8")
    with _out:
        stream.write(struct.pack("=I", len(b))); stream.write(b); stream.flush()


def handle(msg: dict, client_factory=None) -> dict:
    cmd = msg.get("cmd")
    if cmd not in CMDS:
        return {"ok": False, "error": "commande inconnue"}
    if cmd == "ping" and msg.get("no_start"):
        c = find_running()
        return {"ok": True, "version": __version__, "service": bool(c), "proto": PROTO, "min_ext_proto": MIN_EXT_PROTO}
    c = (client_factory or (lambda: find_running() or spawn_headless()))()
    if not c:
        return {"ok": False, "error": "service SAMORY indisponible (installé ? voir docs/INSTALL.md)"}
    try:
        if cmd == "ping":
            if msg.get("ext"):
                try: c.post("/api/ext/seen", {"version": msg.get("ext"), "proto": msg.get("proto") or 1, "browser": msg.get("browser", "")})
                except Exception: pass
            return {"ok": True, "version": __version__, "service": True, "proto": PROTO, "min_ext_proto": MIN_EXT_PROTO}
        if cmd == "state":
            s = c.get("/api/state")
            return {"ok": True, "counts": s["counts"], "speed": s["speed"], "caps": s["caps"], "queue_paused": s["queue_paused"],
                    "effective": s["effective"], "jobs": [{k: j[k] for k in ("id", "title", "url", "status", "done", "total", "speed", "engine", "error")} for j in s["jobs"][:50]]}
        if cmd == "add":
            body = {k: msg.get(k) for k in ("url", "mode", "headers", "filename", "dest_sub", "priority", "start_at", "force", "jar", "title") if msg.get(k) is not None}
            body["url"] = security.check_url(body.get("url", ""))
            return {"ok": True, **c.post("/api/add", body)}
        if cmd == "add_many":
            urls = [security.check_url(u) for u in (msg.get("urls") or [])[:200] if isinstance(u, str)]
            return {"ok": True, **c.post("/api/add_many", {"urls": urls, "headers": msg.get("headers"), "mode": msg.get("mode", "auto")})}
        if cmd == "job":
            if msg.get("action") not in ("pause", "resume", "cancel", "remove"): return {"ok": False, "error": "action refusée"}
            return {"ok": True, **c.post(f"/api/job/{msg['id']}/{msg['action']}")}
        if cmd == "queue_pause": return {"ok": True, **c.post("/api/queue/pause", {"paused": bool(msg.get("paused", True))})}
        if cmd == "duplicate":
            from urllib.parse import quote
            return {"ok": True, **c.get("/api/duplicate?url=" + quote(security.check_url(msg.get("url", "")), safe=""))}
        if cmd == "revoke_sessions": return {"ok": True, **c.post("/api/sessions/revoke", {})}
        if cmd == "sessions_pending": return {"ok": True, **c.get("/api/sessions_pending")}
        if cmd == "job_session":
            if not re.fullmatch(r"[0-9a-f]{10}", str(msg.get("job", ""))): return {"ok": False, "error": "identifiant refusé"}
            return {"ok": True, **c.post(f"/api/job/{msg['job']}/session", {"jar": msg.get("jar")})}
        if cmd == "probe":
            from urllib.parse import quote
            return {"ok": True, **c.get("/api/probe?url=" + quote(security.check_url(msg.get("url", "")), safe=""))}
        if cmd == "config":
            cfg = c.get("/api/config"); return {"ok": True, "config": {k: cfg[k] for k in ("output_dir", "network_profile", "economy_mode", "profiles", "browser")}}
        if cmd == "set_config":
            c.post("/api/config", {k: v for k, v in (msg.get("values") or {}).items() if k in CFG_KEYS}); return {"ok": True}
    except security.Rejected as e:
        return {"ok": False, "error": str(e)}
    except Exception as e:
        return {"ok": False, "error": security.redact(str(e))[:300]}


def _push_sessions():
    """Prévient l'extension (message sans id) quand une tâche attend la session du navigateur : elle répond si le site est autorisé."""
    last = None
    while True:
        time.sleep(4)
        try:
            c = find_running()
            items = c.get("/api/sessions_pending")["items"] if c else []
            ids = sorted(i["id"] for i in items)
            if ids != last: last = ids; send_msg({"event": "sessions", "items": items})
        except Exception:
            pass


def main() -> int:
    threading.Thread(target=_push_sessions, daemon=True).start()
    while True:
        try:
            msg = read_msg()
        except Exception:
            return 1
        if msg is None: return 0
        mid = msg.get("id")
        res = handle(msg)
        res["id"] = mid
        send_msg(res)
