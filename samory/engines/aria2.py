"""aria2 piloté par JSON-RPC. Processus enfant géré par SAMORY : port loopback aléatoire, secret aléatoire, arrêt avec SAMORY."""
import base64, json, os, secrets, socket, subprocess, sys, threading, time, urllib.request
from .. import paths, security
from .base import EngineError, Status, which, popen, NO_WINDOW, version_of



class Aria2Engine:
    name = "aria2"

    def __init__(self, cfg: dict):
        self.cfg = cfg
        self.proc = None
        self.port = 0
        self.secret = ""
        self._lock = threading.RLock()
        self.binary = which("aria2c", cfg.get("aria2_path", ""))
        self._version = ""

    # ── cycle de vie ──────────────────────────────────────────────────────
    def available(self) -> bool:
        return bool(self.binary)

    @property
    def version(self) -> str:
        return self._version or (version_of([self.binary]) if self.binary else "")

    def ensure_started(self):
        with self._lock:
            if self.proc and self.proc.poll() is None:
                return
            if not self.binary:
                raise EngineError("aria2c introuvable (voir docs/INSTALL.md ou le réglage « chemin aria2 »)")
            s = socket.socket(); s.bind(("127.0.0.1", 0)); self.port = s.getsockname()[1]; s.close()
            self.secret = secrets.token_urlsafe(32)
            e = self.cfg
            cmd = [self.binary, "--no-conf=true", "--enable-rpc=true", "--rpc-listen-all=false",
                   f"--rpc-listen-port={self.port}", f"--rpc-secret={self.secret}", "--rpc-allow-origin-all=false",
                   f"--stop-with-process={os.getpid()}",
                   "--auto-save-interval=5",       # reprise via fichiers .aria2 ; pas de fichier de session (il contiendrait les en-têtes d'authentification)
                   "--continue=true", "--auto-file-renaming=false", "--allow-overwrite=false",
                   "--check-integrity=true", "--file-allocation=none", "--min-split-size=1M",
                   "--max-concurrent-downloads=100",       # la file d'attente est gérée par SAMORY
                   "--seed-time=0", "--bt-save-metadata=true", "--follow-torrent=true", "--follow-metalink=true",
                   "--max-tries=5", "--retry-wait=3", "--summary-interval=0", "--console-log-level=warn",
                   f"--log={paths.file('aria2.log')}", "--log-level=warn", "--disable-ipv6=false"]
            self.proc = popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, stdin=subprocess.DEVNULL)
            for _ in range(60):
                try:
                    self._version = self._rpc("getVersion")["version"]; return
                except Exception:
                    if self.proc.poll() is not None:
                        raise EngineError("aria2 s'est arrêté au démarrage (voir aria2.log)")
                    time.sleep(0.1)
            raise EngineError("aria2 ne répond pas sur son interface RPC")

    def shutdown(self):
        with self._lock:
            if self.proc and self.proc.poll() is None:
                try: self._rpc("forceShutdown")
                except Exception: pass
                try: self.proc.wait(5)
                except Exception: self.proc.kill()
            self.proc = None

    # ── RPC ───────────────────────────────────────────────────────────────
    def _rpc(self, method, *params):
        body = json.dumps({"jsonrpc": "2.0", "id": "s", "method": "aria2." + method,
                           "params": [f"token:{self.secret}", *params]}).encode()
        req = urllib.request.Request(f"http://127.0.0.1:{self.port}/jsonrpc", body, {"Content-Type": "application/json"})
        opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))      # jamais via un proxy système
        try:
            with opener.open(req, timeout=10) as r:
                out = json.loads(r.read())
        except urllib.error.HTTPError as e:
            out = json.loads(e.read() or b"{}")
        if "error" in out:
            raise EngineError(security.redact(str(out["error"].get("message", out["error"]))))
        return out["result"]

    # ── API moteur ────────────────────────────────────────────────────────
    def _options(self, job: dict, eff: dict) -> dict:
        o = {"dir": job["dest"], "split": str(eff["connections"]), "max-connection-per-server": str(min(16, eff["connections"])),
             "user-agent": "Samory/4"}
        if job.get("filename"):
            o["out"] = security.safe_filename(job["filename"])
        elif job.get("kind", "http") == "http":                  # aria2 n'enlève pas le pourcentage-encodage : « é » deviendrait « %C3%A9 » sur le disque
            import urllib.parse
            seg = urllib.parse.urlparse(job["url"]).path.rsplit("/", 1)[-1]
            if "%" in seg and urllib.parse.unquote(seg) != seg: o["out"] = security.safe_filename(urllib.parse.unquote(seg))
        if job.get("checksum"):
            o["checksum"] = job["checksum"]                      # ex. sha-256=hex
        hdr = []
        for k, v in security.check_headers(job.get("headers")).items():
            if k.lower() == "referer": o["referer"] = v
            elif k.lower() == "user-agent": o["user-agent"] = v
            else: hdr.append(f"{k}: {v}")
        if hdr: o["header"] = hdr
        auth = job.get("auth") or {}
        if auth.get("user"):
            o.update({"http-user": auth["user"], "http-passwd": auth.get("password", ""),
                      "ftp-user": auth["user"], "ftp-passwd": auth.get("password", "")})
        if self.cfg.get("proxy"):
            o["all-proxy"] = self.cfg["proxy"]; o["no-proxy"] = self.cfg.get("no_proxy", "")
            if self.cfg.get("proxy_user"):
                o["all-proxy-user"] = self.cfg["proxy_user"]; o["all-proxy-passwd"] = self.cfg.get("proxy_pass", "")
        return o

    def start(self, job: dict, eff: dict) -> str:
        self.ensure_started()
        self.set_limit(eff["speed_limit_kbps"])
        opts = self._options(job, eff)
        url, kind = job["url"], job.get("kind", "http")
        local = job.get("local_file")
        if local and kind in ("torrent", "metalink"):
            data = base64.b64encode(open(local, "rb").read()).decode()
            return self._rpc("addTorrent" if kind == "torrent" else "addMetalink", data, *([[]] if kind == "torrent" else []), opts)
        return self._rpc("addUri", [url], opts)

    def set_limit(self, kbps: int):
        try: self._rpc("changeGlobalOption", {"max-overall-download-limit": f"{int(kbps)}K" if kbps else "0"})
        except Exception: pass

    def status(self, gid: str) -> Status:
        try:
            r = self._rpc("tellStatus", gid, ["status", "totalLength", "completedLength", "downloadSpeed", "uploadLength",
                                              "connections", "errorMessage", "errorCode", "followedBy", "files", "bittorrent", "verifiedLength", "verifyIntegrityPending", "bitfield", "numPieces"])
        except EngineError as e:
            return Status("error", error=str(e))
        st = r["status"]
        total, done = int(r.get("totalLength", 0)), int(r.get("completedLength", 0))
        spd = int(r.get("downloadSpeed", 0))
        name = ""
        files = r.get("files") or []
        if r.get("bittorrent", {}).get("info", {}).get("name"):
            name = r["bittorrent"]["info"]["name"]
        elif files and files[0].get("path"):
            name = os.path.basename(files[0]["path"])
        state = {"active": "active", "waiting": "waiting", "paused": "paused", "complete": "done", "error": "error", "removed": "cancelled"}[st]
        s = Status(state, total=total, done=done, speed=spd, conns=int(r.get("connections", 0)), name=name,
                   uploaded=int(r.get("uploadLength", 0)), followed=(r.get("followedBy") or [None])[0])
        s["eta"] = int((total - done) / spd) if spd and total else None
        bf, n = r.get("bitfield") or "", int(r.get("numPieces") or 0)
        if bf and n:                                            # carte réelle des segments reçus, ramenée à 48 cases
            bits = bin(int(bf, 16))[2:].zfill(len(bf) * 4)[:n]; k = min(48, n)
            s["bitmap"] = [round(bits[i * n // k:(i + 1) * n // k].count("1") / max(1, (i + 1) * n // k - i * n // k), 2) for i in range(k)]
        if st == "error":
            s["error"] = r.get("errorMessage", "")[:200] or f"code {r.get('errorCode')}"
        if files and st == "complete":
            s["path"] = files[0].get("path", "")
        return s

    def pause(self, gid): self._rpc("forcePause", gid)
    def resume(self, gid): self._rpc("unpause", gid)

    def cancel(self, gid):
        for m in ("forceRemove", "removeDownloadResult"):
            try: self._rpc(m, gid)
            except EngineError: pass

    def forget(self, gid):
        try: self._rpc("removeDownloadResult", gid)
        except EngineError: pass

    def global_stat(self) -> dict:
        return self._rpc("getGlobalStat")
