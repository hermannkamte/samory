"""API de contrôle locale : HTTP sur 127.0.0.1 (port aléatoire), jeton Bearer aléatoire, contrôle de l'en-tête Host.
Une seule instance par utilisateur ; l'interface, l'hôte natif des navigateurs et la CLI en sont des clients."""
import json, os, secrets, subprocess, sys, threading, time, urllib.parse, urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from . import __version__, config, paths, security, store
from .manager import Manager

INFO = "service.json"
MAX_BODY = 1 << 20


class Service:
    def __init__(self, manager: Manager):
        self.m = manager
        self.token = secrets.token_urlsafe(32)
        self.httpd = None

    def start(self) -> int:
        svc = self

        class H(BaseHTTPRequestHandler):
            server_version = "Samory"
            def log_message(self, *a): pass

            def _auth(self) -> bool:
                host = (self.headers.get("Host") or "").split(":")[0]
                ok = host in ("127.0.0.1", "localhost") and not self.headers.get("Origin") \
                     and secrets.compare_digest(self.headers.get("Authorization", ""), f"Bearer {svc.token}")
                if not ok: self._send(401, {"error": "unauthorized"})
                return ok

            def _send(self, code, obj):
                b = json.dumps(obj, ensure_ascii=False).encode()
                self.send_response(code); self.send_header("Content-Type", "application/json; charset=utf-8")
                self.send_header("Content-Length", str(len(b))); self.send_header("Cache-Control", "no-store"); self.end_headers(); self.wfile.write(b)

            def _body(self):
                n = int(self.headers.get("Content-Length") or 0)
                if n > MAX_BODY: raise security.Rejected("corps trop volumineux")
                return json.loads(self.rfile.read(n) or b"{}")

            def do_GET(self): self._route("GET")
            def do_POST(self): self._route("POST")

            def _route(self, method):
                if not self._auth(): return
                u = urllib.parse.urlparse(self.path); q = dict(urllib.parse.parse_qsl(u.query))
                try:
                    body = self._body() if method == "POST" else {}
                    self._send(200, svc.handle(method, u.path, q, body))
                except security.Rejected as e: self._send(400, {"error": str(e)})
                except KeyError: self._send(404, {"error": "inconnu"})
                except Exception as e: self._send(500, {"error": security.redact(str(e))})

        self.httpd = ThreadingHTTPServer(("127.0.0.1", 0), H)
        self.httpd.daemon_threads = True
        port = self.httpd.server_address[1]
        threading.Thread(target=self.httpd.serve_forever, daemon=True).start()
        store.write(paths.file(INFO), {"port": port, "token": self.token, "pid": os.getpid(), "version": __version__}, private=True)
        return port

    def stop(self):
        if self.httpd: self.httpd.shutdown()
        try: os.remove(paths.file(INFO))
        except OSError: pass

    def handle(self, method, path, q, b):
        m = self.m
        if path == "/api/ping": return {"ok": True, "version": __version__, "pid": os.getpid()}
        if path == "/api/state": return m.state()
        if path == "/api/history": return {"history": m.history()}
        if path == "/api/config" and method == "GET": return config.public(m.cfg)
        if path == "/api/config" and method == "POST":
            allowed = set(config.DEFAULTS) - {"migrated_v3"}
            new = dict(m.cfg)
            for k, v in b.items():
                if k in allowed:
                    if k == "proxy_pass" and v == "***": continue
                    new[k] = v
            if new.get("output_dir"): new["output_dir"] = security.check_dest(new["output_dir"])
            config.save(new); m.reload_config(new); return config.public(new)
        if path == "/api/probe":
            from . import sources
            security.check_url(q.get("url", ""))
            d = sources.route(q["url"], proxy=m.cfg.get("proxy", "")); p = d.get("probe") or sources.probe_head(d["url"], proxy=m.cfg.get("proxy", ""))
            return {"decision": {k: v for k, v in d.items() if k != "probe"}, "size": (p or {}).get("size"), "name": (p or {}).get("name"), "ranges": (p or {}).get("ranges")}
        if path == "/api/add" and method == "POST":
            return m.add(b.get("url", ""), b.get("mode", "auto"), b.get("dest_sub"), b.get("priority", 0), b.get("start_at"),
                         b.get("headers"), b.get("auth"), b.get("filename"), b.get("checksum"), bool(b.get("force")), engine=b.get("engine"))
        if path == "/api/add_many" and method == "POST":
            out = []
            for u in (b.get("urls") or [])[:500]:
                try: out.append(m.add(u, b.get("mode", "auto"), b.get("dest_sub"), b.get("priority", 0), b.get("start_at"), b.get("headers")))
                except security.Rejected as e: out.append({"url": u, "error": str(e)})
            return {"results": out}
        if path.startswith("/api/job/") and method == "POST":
            _, _, _, jid, act = path.split("/")
            if act == "priority": m.set_priority(jid, b.get("priority", 0))
            elif act == "schedule": m.schedule(jid, b.get("start_at"))
            elif act in ("pause", "resume", "cancel", "remove"): getattr(m, act)(jid)
            else: raise KeyError(act)
            return {"ok": True}
        if path == "/api/queue/pause" and method == "POST": m.set_queue_paused(b.get("paused", True)); return {"ok": True}
        if path == "/api/clear_finished" and method == "POST": m.clear_finished(); return {"ok": True}
        if path == "/api/clear_history" and method == "POST": m.clear_history(); return {"ok": True}
        if path == "/api/shutdown" and method == "POST":
            threading.Thread(target=lambda: (time.sleep(.2), os._exit(0)), daemon=True).start(); return {"ok": True}
        raise KeyError(path)


class Client:
    def __init__(self, port, token):
        self.base, self.token = f"http://127.0.0.1:{port}", token
        self._op = urllib.request.build_opener(urllib.request.ProxyHandler({}))

    def call(self, method, path, body=None, timeout=15):
        req = urllib.request.Request(self.base + path, json.dumps(body).encode() if body is not None else (b"{}" if method == "POST" else None),
                                     {"Authorization": f"Bearer {self.token}", "Content-Type": "application/json"}, method=method)
        try:
            with self._op.open(req, timeout=timeout) as r: return json.loads(r.read())
        except urllib.error.HTTPError as e:
            raise RuntimeError(json.loads(e.read() or b"{}").get("error", str(e)))

    def get(self, path, **kw): return self.call("GET", path, **kw)
    def post(self, path, body=None, **kw): return self.call("POST", path, body or {}, **kw)
    state = lambda self: self.get("/api/state")


def find_running() -> Client | None:
    info = store.read(paths.file(INFO), None)
    if not info: return None
    c = Client(info["port"], info["token"])
    try:
        c.get("/api/ping", timeout=2); return c
    except Exception:
        try: os.remove(paths.file(INFO))
        except OSError: pass
        return None


def spawn_headless(wait=15) -> Client | None:
    """Lance `python -m samory serve` détaché (pythonw sous Windows) puis attend l'API."""
    exe = sys.executable
    if os.name == "nt" and exe.lower().endswith("python.exe") and os.path.exists(exe[:-10] + "pythonw.exe"): exe = exe[:-10] + "pythonw.exe"
    cmd = [exe, "-m", "samory", "serve"] if not getattr(sys, "frozen", False) else [exe, "serve"]
    kw = {"creationflags": 0x08000000 | 0x00000008} if os.name == "nt" else {"start_new_session": True}
    subprocess.Popen(cmd, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, **kw)
    t = time.time()
    while time.time() - t < wait:
        c = find_running()
        if c: return c
        time.sleep(.3)
    return None


def run_server(block=True):
    """Instance propriétaire : migre la v3, démarre le noyau + l'API. Retourne (service, manager)."""
    config.migrate_from_v3()
    m = Manager(config.load()); m.start()
    s = Service(m); s.start()
    if block:
        try:
            while True: time.sleep(3600)
        except KeyboardInterrupt:
            pass
        finally:
            s.stop(); m.shutdown()
    return s, m
