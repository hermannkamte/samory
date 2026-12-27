import hashlib, os, sys, threading, time, base64, pathlib, re
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import pytest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))


class Origin:
    """Serveur d'origine local : Range, HEAD, redirection, authentification Basic, débit limité, comptage des octets servis."""
    def __init__(self):
        self.files = {}           # chemin -> bytes
        self.served = {}          # chemin -> octets envoyés
        self.rate = {}            # chemin -> octets/s (0 = pleine vitesse)
        self.auth = {}            # chemin -> "user:pass"
        self.requests = []
        self.cookies = []
        self.gate = {}            # chemin -> fragment de cookie exigé (sinon 403)
        o = self

        class H(BaseHTTPRequestHandler):
            protocol_version = "HTTP/1.1"
            def log_message(self, *a): pass
            def do_HEAD(self): self._do(False)
            def do_GET(self): self._do(True)
            def _do(self, body):
                path = self.path.split("?")[0]
                o.requests.append((self.command, path, dict(self.headers)))
                if path == "/redir":
                    self.send_response(302); self.send_header("Location", "/big.bin"); self.send_header("Content-Length", "0"); self.end_headers(); return
                data = o.files.get(path)
                if data is None:
                    self.send_response(404); self.send_header("Content-Length", "0"); self.end_headers(); return
                if path in o.auth:
                    want = "Basic " + base64.b64encode(o.auth[path].encode()).decode()
                    if self.headers.get("Authorization") != want:
                        self.send_response(401); self.send_header("WWW-Authenticate", 'Basic realm="t"'); self.send_header("Content-Length", "0"); self.end_headers(); return
                if path in o.gate and o.gate[path] not in (self.headers.get("Cookie") or ""):
                    self.send_response(403); self.send_header("Content-Length", "0"); self.end_headers(); return
                start, end, code = 0, len(data) - 1, 200
                m = re.match(r"bytes=(\d+)-(\d*)", self.headers.get("Range", ""))
                if m:
                    start = int(m.group(1)); end = int(m.group(2)) if m.group(2) else end; code = 206
                self.send_response(code)
                ctype = getattr(o, "ctype", {}).get(path) or ("application/vnd.apple.mpegurl" if path.endswith(".m3u8") else "video/mp2t" if path.endswith(".ts") else "application/octet-stream")
                self.send_header("Content-Type", ctype); self.send_header("Accept-Ranges", "bytes")
                if path.startswith("/dl/"): self.send_header("Cache-Control", "no-store"); self.send_header("Content-Disposition", f'attachment; filename="{path.split("/")[-1]}"')
                self.send_header("Content-Length", str(end - start + 1))
                if code == 206: self.send_header("Content-Range", f"bytes {start}-{end}/{len(data)}")
                self.end_headers()
                if not body: return
                rate, pos = o.rate.get(path, 0), start
                try:
                    while pos <= end:
                        n = min(16384, end - pos + 1)
                        self.wfile.write(data[pos:pos + n]); pos += n
                        o.served[path] = o.served.get(path, 0) + n
                        if rate: time.sleep(n / rate)
                except (BrokenPipeError, ConnectionResetError):
                    pass

        self.httpd = ThreadingHTTPServer(("127.0.0.1", 0), H); self.httpd.daemon_threads = True
        self.port = self.httpd.server_address[1]
        threading.Thread(target=self.httpd.serve_forever, daemon=True).start()

    def url(self, path): return f"http://127.0.0.1:{self.port}{path}"
    def add(self, path, data): self.files[path] = data; return self.url(path)


@pytest.fixture
def origin():
    o = Origin(); yield o; o.httpd.shutdown()


@pytest.fixture
def home(tmp_path, monkeypatch):
    monkeypatch.setenv("SAMORY_HOME", str(tmp_path / "home"))
    monkeypatch.setenv("HKANET_HOME", str(tmp_path / "no-governor"))
    monkeypatch.setenv("HOME", str(tmp_path))
    return tmp_path


@pytest.fixture
def mgr(home):
    from samory import config
    from samory.manager import Manager
    cfg = config.load(); cfg["output_dir"] = str(home / "dl")
    m = Manager(cfg, poll=0.2); m.start()
    yield m
    m.shutdown()


def wait_for(fn, timeout=30, step=0.2):
    t = time.time()
    while time.time() - t < timeout:
        v = fn()
        if v: return v
        time.sleep(step)
    raise AssertionError("délai dépassé")


def sha(b): return hashlib.sha256(b).hexdigest()
