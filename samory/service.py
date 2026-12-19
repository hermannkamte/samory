"""API de contrôle locale : HTTP sur 127.0.0.1 (port aléatoire), jeton Bearer aléatoire, contrôle de l'en-tête Host.
Une seule instance par utilisateur ; l'interface, l'hôte natif des navigateurs et la CLI en sont des clients."""
import json, mimetypes, os, pathlib, secrets, subprocess, sys, threading, time, urllib.parse, urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from . import __version__, browsers, config, i18n, install, paths, security, store, update
from .manager import Manager, PROTO, MIN_EXT_PROTO

INFO = "service.json"
WEB = pathlib.Path(__file__).resolve().parent / "web"
MAX_BODY = 1 << 20


class Service:
    def __init__(self, manager: Manager):
        self.m = manager
        self.token = secrets.token_urlsafe(32)
        self.httpd = None
        self.upd = update.Job(); self.plan = None
        self.tickets: dict[str, float] = {}      # billets de lancement : usage unique, 30 s

    def start(self) -> int:
        svc = self

        class H(BaseHTTPRequestHandler):
            server_version = "Samory"
            def log_message(self, *a): pass

            def _auth(self) -> bool:
                host = (self.headers.get("Host") or "").split(":")[0]
                origin = self.headers.get("Origin")           # seule l'interface SAMORY elle-même (même origine) peut en envoyer un
                ok = host in ("127.0.0.1", "localhost") and (not origin or origin == f"http://{self.headers.get('Host')}") \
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

            def _static(self, path):
                host = (self.headers.get("Host") or "").split(":")[0]
                if host not in ("127.0.0.1", "localhost"): return self._send(403, {"error": "hôte refusé"})
                rel = "index.html" if path in ("/", "/ui", "/ui/") else path[len("/ui/"):]
                f = (WEB / rel).resolve()
                if WEB.resolve() not in f.parents or not f.is_file(): return self._send(404, {"error": "inconnu"})
                b = f.read_bytes(); ct = mimetypes.guess_type(f.name)[0] or "application/octet-stream"
                self.send_response(200); self.send_header("Content-Type", ct + ("; charset=utf-8" if ct.startswith("text/") or ct.endswith(("javascript", "json")) else ""))
                self.send_header("Content-Length", str(len(b))); self.send_header("Cache-Control", "no-store")
                self.send_header("Content-Security-Policy", "default-src 'self'; img-src 'self' data:; style-src 'self' 'unsafe-inline'; frame-ancestors 'none'")
                self.send_header("X-Content-Type-Options", "nosniff"); self.end_headers(); self.wfile.write(b)

            def do_GET(self):
                if self.path == "/" or self.path.startswith("/ui"): return self._static(urllib.parse.urlparse(self.path).path)
                self._route("GET")
            def do_POST(self): self._route("POST")

            def _route(self, method):
                if method == "POST" and self.path == "/api/exchange":          # billet à usage unique → jeton (la ligne de commande/l'historique du navigateur ne contiennent jamais le jeton)
                    host = (self.headers.get("Host") or "").split(":")[0]; origin = self.headers.get("Origin")
                    if host not in ("127.0.0.1", "localhost") or (origin and origin != f"http://{self.headers.get('Host')}"): return self._send(401, {"error": "unauthorized"})
                    try: tk = str(self._body().get("ticket", ""))
                    except Exception: tk = ""
                    exp = svc.tickets.pop(tk, 0) if tk else 0
                    return self._send(200, {"token": svc.token}) if exp > time.time() else self._send(401, {"error": "billet invalide ou expiré"})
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
            if "ui" in b and not isinstance(b["ui"], dict): raise security.Rejected("réglage ui invalide")
            new = dict(m.cfg)
            if "cookies_from_browser" in b:
                try: b = {**b, "cookies_from_browser": browsers.valid_spec(b["cookies_from_browser"])}
                except ValueError as ex: raise security.Rejected(str(ex))
            for k, v in b.items():
                if k in allowed:
                    if k == "proxy_pass" and v == "***": continue
                    new[k] = v
            if new.get("output_dir"): new["output_dir"] = security.check_dest(new["output_dir"])
            config.save(new); m.reload_config(new); return config.public(new)
        if path == "/api/about": return about(m)
        if path.startswith("/api/legal/"):
            n = path.rsplit("/", 1)[1]
            if n not in LEGAL_DOCS: raise KeyError(n)
            f = paths.legal_dir() / n
            return {"name": n, "text": f.read_text(encoding="utf-8") if f.exists() else "Document non fourni avec cette installation."}
        if path == "/api/browsers": return {"browsers": browsers.detect(), "current": m.cfg.get("cookies_from_browser", "")}
        if path == "/api/ticket" and method == "POST":
            now = time.time(); self.tickets = {k: v for k, v in self.tickets.items() if v > now}
            tk = secrets.token_urlsafe(24); self.tickets[tk] = now + 30; return {"ticket": tk}
        if path == "/api/update/check":
            self.plan = update.check(); return {k: v for k, v in self.plan.items() if not k.startswith("_")}
        if path == "/api/update/status": return self.upd.state
        if path == "/api/update/apply" and method == "POST":
            if not self.plan: raise security.Rejected("vérifiez d'abord les mises à jour")
            self.upd.run("engines" if b.get("what") == "engines" else "app", self.plan); return {"started": True}
        if path == "/api/restart" and method == "POST":
            staged = self.upd.state.get("staged") if b.get("apply_app") else None
            update.restart_and_apply(staged)
            threading.Thread(target=lambda: (time.sleep(.3), m.shutdown(), os._exit(0)), daemon=True).start(); return {"ok": True}
        if path == "/api/diagnostic": return {"text": diagnostic(m, q.get("url", ""), q.get("cookies", ""))}
        if path == "/api/i18n": return i18n.bundle(m.cfg.get("language", "fr"))
        if path == "/api/formats":
            security.check_url(q.get("url", "")); return m.engines["ytdlp"].formats(q["url"], cookies=q.get("cookies", ""))
        if path == "/api/pick_folder" and method == "POST": return {"path": pick_folder(b.get("start") or m.cfg["output_dir"])}
        if path == "/api/ext/info":
            return {"app": __version__, "proto": PROTO, "min_ext_proto": MIN_EXT_PROTO, "seen": getattr(m, "ext_seen", {}), "bundled": {f: _ext_version(f) for f in ("chromium", "firefox")}, **{"host": install.HOST_NAME, "id": install.DEV_EXTENSION_ID, "browsers": {n: bool(install.browser_exe(n)) for n in ("chrome", "edge", "brave", "opera", "vivaldi", "firefox")},
                    "dirs": {f: str(d) if (d := ext_dir(f)) else None for f in ("chromium", "firefox")}}}
        if path == "/api/ext/open" and method == "POST":
            return {"message": open_extension_page(b.get("browser", ""))}
        if path == "/api/ext/register" and method == "POST": return {"registered": list(install.register().keys())}
        if path == "/api/ext/unregister" and method == "POST": return {"removed": install.unregister()}
        if path == "/api/duplicate":
            security.check_url(q.get("url", "")); return m.duplicate_of(q["url"])
        if path == "/api/probe":
            from . import sources
            security.check_url(q.get("url", ""))
            d = sources.route(q["url"], proxy=m.cfg.get("proxy", "")); p = d.get("probe") or sources.probe_head(d["url"], proxy=m.cfg.get("proxy", ""))
            return {"decision": {k: v for k, v in d.items() if k != "probe"}, "size": (p or {}).get("size"), "name": (p or {}).get("name"), "ranges": (p or {}).get("ranges")}
        if path == "/api/sessions/revoke" and method == "POST": return m.revoke_sessions()
        if path == "/api/ext/seen" and method == "POST":
            m.ext_seen = {"version": str(b.get("version", ""))[:40], "proto": int(b.get("proto") or 1), "browser": str(b.get("browser", ""))[:20], "ts": time.time()}; return {"ok": True}
        if path == "/api/sessions_pending": return {"items": m.sessions_pending()}
        if path == "/api/add" and method == "POST":
            return m.add(b.get("url", ""), b.get("mode", "auto"), b.get("dest_sub"), b.get("priority", 0), b.get("start_at"),
                         b.get("headers"), b.get("auth"), b.get("filename"), b.get("checksum"), bool(b.get("force")), engine=b.get("engine"),
                         quality=b.get("quality"), fmt=b.get("fmt"), cookies=b.get("cookies"), jar=b.get("jar"), title=b.get("title"))
        if path == "/api/add_many" and method == "POST":
            out = []
            for u in (b.get("urls") or [])[:500]:
                try: out.append(m.add(u, b.get("mode", "auto"), b.get("dest_sub"), b.get("priority", 0), b.get("start_at"), b.get("headers"), quality=b.get("quality"), fmt=b.get("fmt")))
                except security.Rejected as e: out.append({"url": u, "error": str(e)})
            return {"results": out}
        if path.startswith("/api/job/") and method == "POST":
            _, _, _, jid, act = path.split("/")
            if act == "priority": m.set_priority(jid, b.get("priority", 0))
            elif act == "schedule": m.schedule(jid, b.get("start_at"))
            elif act == "remove": m.remove(jid, bool(b.get("delete_file")))
            elif act == "open": open_path(m.target(jid, b.get("what", "file")), reveal=b.get("what") == "reveal")
            elif act == "session": m.attach_session(jid, b.get("jar"))
            elif act == "resume":
                try: m.resume(jid, b.get("cookies") if "cookies" in b else None)
                except ValueError as ex: raise security.Rejected(str(ex))
                if b.get("remember") and b.get("cookies"): config.save({**m.cfg, "cookies_from_browser": browsers.valid_spec(b["cookies"])}); m.reload_config({**m.cfg, "cookies_from_browser": browsers.valid_spec(b["cookies"])})
            elif act in ("pause", "cancel"): getattr(m, act)(jid)
            else: raise KeyError(act)
            return {"ok": True}
        if path == "/api/queue/pause" and method == "POST": m.set_queue_paused(b.get("paused", True)); return {"ok": True}
        if path == "/api/clear_finished" and method == "POST": m.clear_finished(); return {"ok": True}
        if path == "/api/clear_history" and method == "POST": m.clear_history(); return {"ok": True}
        if path == "/api/shutdown" and method == "POST":
            threading.Thread(target=lambda: (time.sleep(.2), m.shutdown(), os._exit(0)), daemon=True).start(); return {"ok": True}
        raise KeyError(path)


LEGAL_DOCS = ("LICENSE", "NOTICE", "THIRD_PARTY_LICENSES", "PRIVACY.md", "TERMS_OF_USE.md", "SECURITY.md", "COMPLIANCE.md", "SBOM.cdx.json")


def about(m) -> dict:
    """Version, licences et composants réellement détectés (aucun appel réseau)."""
    e = m.state()["engines"]
    comps = [("aria2", e["aria2"]["version"], "GPL-2.0-or-later", "https://github.com/aria2/aria2"), ("yt-dlp", e["ytdlp"]["version"], "Unlicense", "https://github.com/yt-dlp/yt-dlp"),
             ("FFmpeg", m.state()["ffmpeg_version"], "GPL-3.0-or-later", "https://ffmpeg.org"), ("Deno", "", "MIT", "https://github.com/denoland/deno")]
    return {"version": __version__, "license": "Apache-2.0", "owner": "Hermann Kamté", "docs": [d for d in LEGAL_DOCS if (paths.legal_dir() / d).exists()],
            "components": [{"name": n, "version": v or "", "license": l, "url": u} for n, v, l, u in comps]}


def diagnostic(m, url="", cookies="") -> str:
    """Rapport de diagnostic local, sans secret (jetons/mots de passe masqués) : versions, locale, derniers téléchargements, fin de samory.log et, si une URL est fournie, analyse yt-dlp en mode verbeux (métadonnées seulement)."""
    import locale, platform
    e = m.engines; L = [f"SAMORY {__version__} · {platform.platform()} · Python {platform.python_version()} · locale {locale.getpreferredencoding(False)}",
                        f"aria2 {e['aria2'].version or '—'} · yt-dlp {e['ytdlp'].version or '—'} · FFmpeg {m.state()['ffmpeg_version'] or '—'} · deno {'oui' if m.state()['deno'] else 'non'}", ""]
    for j in sorted(m.jobs.values(), key=lambda j: -j["created"])[:6]:
        L.append(f"- {j['engine']} {j['mode']} {j['status']} phase={j.get('phase')} err={j.get('error')!r} {j['url'][:120]}")
        L += [f"    {time.strftime('%H:%M:%S', time.localtime(ts))} {txt}" for ts, txt in (j.get("log") or [])[-6:]]
    try: L += ["", "— samory.log (fin) —"] + paths.file("samory.log").read_text(encoding="utf-8", errors="replace").splitlines()[-25:]
    except OSError: pass
    if url:
        security.check_url(url); y = e["ytdlp"]
        if y.cmd:
            from .engines.ytdlp import _env
            from .engines.base import which
            args = list(y.cmd) + ["--ignore-config", "--encoding", "utf-8", "-v", "-F", "--no-playlist", "--socket-timeout", "20"]
            js = which("deno", m.cfg.get("deno_path", ""))
            if js: args += ["--js-runtimes", f"deno:{js}"]
            try: cb = browsers.valid_spec(cookies or next((j.get("cookies") for j in sorted(m.jobs.values(), key=lambda j: -j["created"]) if j.get("cookies")), "") or m.cfg.get("cookies_from_browser"))
            except ValueError: cb = ""
            if cb: args += ["--cookies-from-browser", cb]; L.append(f"(session navigateur testée : {cb})")
            try:
                r = subprocess.run(args + ["--", url], capture_output=True, timeout=90, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0), env=_env())
                L += ["", f"— yt-dlp -v -F (code {r.returncode}) —"] + (r.stdout + r.stderr).decode("utf-8", "replace").splitlines()[-60:]
            except Exception as ex: L += ["", f"— yt-dlp : {ex} —"]
    return security.redact("\n".join(L))


def open_path(p: str, reveal=False):
    """Ouvre un fichier/dossier avec l'application par défaut du système (chemin déjà validé par le Manager)."""
    if os.name == "nt": os.startfile(p)                                        # noqa
    else: subprocess.Popen(["open" if sys.platform == "darwin" else "xdg-open", p], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def pick_folder(start: str) -> str:
    """Sélecteur de dossier natif (Windows : boîte de dialogue système via PowerShell, sans dépendance). Chaîne vide si annulé."""
    if os.name != "nt": raise security.Rejected("sélecteur indisponible sur ce système : saisissez le chemin")
    ps = ("Add-Type -AssemblyName System.Windows.Forms; $d = New-Object System.Windows.Forms.FolderBrowserDialog; $d.SelectedPath = $env:SAMORY_START; "
          "if ($d.ShowDialog() -eq 'OK') { [Console]::OutputEncoding = [Text.Encoding]::UTF8; Write-Output $d.SelectedPath }")
    r = subprocess.run(["powershell", "-NoProfile", "-NonInteractive", "-STA", "-Command", ps], capture_output=True, timeout=300, creationflags=0x08000000, env={**os.environ, "SAMORY_START": start})
    return r.stdout.decode("utf-8", "replace").strip()


def _ext_version(fam):
    d = ext_dir(fam)
    try: return json.loads((d / "manifest.json").read_text(encoding="utf-8")).get("version", "") if d else ""
    except (OSError, ValueError): return ""


def ext_dir(fam):
    for d in (paths.app_dir() / "extension" / fam, paths.app_dir() / "extension" / "dist" / fam):
        if d.is_dir(): return d
    return None


_EXT_PAGES = {"chrome": "chrome://extensions", "edge": "edge://extensions", "brave": "brave://extensions", "opera": "opera://extensions", "vivaldi": "vivaldi://extensions",
              "firefox": "about:debugging#/runtime/this-firefox"}


def open_extension_page(name: str) -> str:
    """Assistant d'installation : ouvre la page des extensions du navigateur et le dossier de l'extension (le navigateur exige ensuite un geste humain)."""
    if name not in _EXT_PAGES: raise security.Rejected("navigateur inconnu")
    exe = install.browser_exe(name)
    if not exe: raise security.Rejected("navigateur introuvable")
    d = ext_dir("firefox" if name == "firefox" else "chromium")
    if not d: raise security.Rejected(i18n.t("ext_missing"))
    try: install.register()
    except Exception: pass
    open_path(str(d)); subprocess.Popen([exe, _EXT_PAGES[name]])
    return str(d)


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
