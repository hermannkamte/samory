"""Tests réels des moteurs : HLS/FFmpeg/yt-dlp, FTP, proxy, Metalink, BitTorrent (web-seed + magnet pair-à-pair local)."""
import base64, hashlib, os, shutil, subprocess, threading, time, urllib.request, pytest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from conftest import wait_for, sha

DATA = os.urandom(2 * 1024 * 1024)


def job(m, jid): return next(j for j in m.state()["jobs"] if j["id"] == jid)
def done(m, jid, t=60):
    j = wait_for(lambda: (x := job(m, jid))["status"] in ("done", "error", "cancelled") and x, t)
    assert j["status"] == "done", j
    return j


@pytest.mark.skipif(not shutil.which("ffmpeg"), reason="ffmpeg absent")
def test_hls_via_ytdlp_and_ffmpeg(mgr, origin, tmp_path):
    d = tmp_path / "hls"; d.mkdir()
    subprocess.run(["ffmpeg", "-loglevel", "error", "-f", "lavfi", "-i", "testsrc=duration=6:size=320x240:rate=15", "-f", "lavfi", "-i", "sine=duration=6",
                    "-c:v", "libx264", "-c:a", "aac", "-f", "hls", "-hls_time", "2", "-hls_playlist_type", "vod", str(d / "index.m3u8")], check=True)
    for f in d.iterdir(): origin.add("/hls/" + f.name, f.read_bytes())
    r = mgr.add(origin.url("/hls/index.m3u8"))
    assert r["engine"] == "ytdlp" and r["kind"] == "media"
    j = done(mgr, r["id"])
    out = j["path"]; assert out.endswith(".mp4") or out.endswith(".mkv") or os.path.getsize(out) > 1000
    pr = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "stream=codec_name", "-of", "csv=p=0", out], capture_output=True, text=True)
    assert "h264" in pr.stdout                                # flux réassemblé et lisible
    assert mgr.usage.today() > 10_000                          # octets réels comptés


def test_ytdlp_pause_resume_is_restart(mgr, origin, tmp_path):
    if not shutil.which("ffmpeg"): pytest.skip("ffmpeg absent")
    d = tmp_path / "hls2"; d.mkdir()
    subprocess.run(["ffmpeg", "-loglevel", "error", "-f", "lavfi", "-i", "testsrc=duration=20:size=320x240:rate=15", "-c:v", "libx264", "-f", "hls", "-hls_time", "2",
                    "-hls_playlist_type", "vod", str(d / "i.m3u8")], check=True)
    for f in d.iterdir():
        origin.add("/h2/" + f.name, f.read_bytes()); origin.rate["/h2/" + f.name] = 6_000
    jid = mgr.add(origin.url("/h2/i.m3u8"), mode="video")["id"]
    wait_for(lambda: job(mgr, jid)["status"] == "active")
    time.sleep(2); mgr.pause(jid); assert job(mgr, jid)["status"] == "paused"
    mgr.resume(jid); done(mgr, jid, 90)


def test_ftp(mgr, tmp_path):
    from pyftpdlib.authorizers import DummyAuthorizer
    from pyftpdlib.handlers import FTPHandler
    from pyftpdlib.servers import ThreadedFTPServer
    root = tmp_path / "ftp"; root.mkdir(); (root / "f.bin").write_bytes(DATA)
    a = DummyAuthorizer(); a.add_user("u", "pw", str(root), perm="elr")
    h = FTPHandler; h.authorizer = a
    srv = ThreadedFTPServer(("127.0.0.1", 0), h); threading.Thread(target=srv.serve_forever, daemon=True).start()
    try:
        r = mgr.add(f"ftp://127.0.0.1:{srv.address[1]}/f.bin", auth={"user": "u", "password": "pw"})
        assert r["engine"] == "aria2"
        j = done(mgr, r["id"])
        assert sha(open(j["path"], "rb").read()) == sha(DATA)
    finally:
        srv.close_all()


def test_proxy_is_used(home, origin):
    from samory import config
    from samory.manager import Manager
    seen = []

    class P(BaseHTTPRequestHandler):
        protocol_version = "HTTP/1.0"
        def log_message(self, *a): pass
        def do_GET(self):
            seen.append(self.path)
            req = urllib.request.Request(self.path, headers={k: v for k, v in self.headers.items() if k.lower() not in ("proxy-connection",)})
            with urllib.request.build_opener(urllib.request.ProxyHandler({})).open(req) as r:
                body = r.read(); self.send_response(r.status); self.send_header("Content-Length", str(len(body)))
                for k in ("Content-Range", "Accept-Ranges"):
                    if r.headers.get(k): self.send_header(k, r.headers[k])
                self.end_headers(); self.wfile.write(body)
        do_HEAD = do_GET
    px = ThreadingHTTPServer(("127.0.0.1", 0), P); px.daemon_threads = True
    threading.Thread(target=px.serve_forever, daemon=True).start()
    cfg = config.load(); cfg["output_dir"] = str(home / "dl"); cfg["proxy"] = f"http://127.0.0.1:{px.server_address[1]}"
    m = Manager(cfg, poll=0.2); m.start()
    try:
        u = origin.add("/px.bin", DATA[:300000])
        jid = m.add(u)["id"]; done(m, jid)
        assert any("/px.bin" in s for s in seen)
    finally:
        m.shutdown(); px.shutdown()


def test_metalink_with_integrity(mgr, origin):
    u1 = origin.add("/m1/f.bin", DATA); origin.add("/m2/f.bin", DATA)
    xml = f'''<?xml version="1.0" encoding="UTF-8"?><metalink xmlns="urn:ietf:params:xml:ns:metalink"><file name="meta.bin"><size>{len(DATA)}</size>
<hash type="sha-256">{sha(DATA)}</hash><url priority="1">{u1}</url><url priority="2">{origin.url("/m2/f.bin")}</url></file></metalink>'''
    mu = origin.add("/x.meta4", xml.encode())
    r = mgr.add(mu); assert r["kind"] == "metalink"
    j = done(mgr, r["id"])
    f = os.path.join(mgr.cfg["output_dir"], "meta.bin")
    assert sha(open(f, "rb").read()) == sha(DATA)


def bencode(o):
    if isinstance(o, int): return b"i%de" % o
    if isinstance(o, bytes): return b"%d:%s" % (len(o), o)
    if isinstance(o, str): return bencode(o.encode())
    if isinstance(o, list): return b"l" + b"".join(map(bencode, o)) + b"e"
    return b"d" + b"".join(bencode(k) + bencode(v) for k, v in sorted(o.items())) + b"e"


def make_torrent(name, data, webseed=None):
    pl = 262144
    pieces = b"".join(hashlib.sha1(data[i:i + pl]).digest() for i in range(0, len(data), pl))
    t = {"info": {"name": name, "length": len(data), "piece length": pl, "pieces": pieces}}
    if webseed: t["url-list"] = [webseed]
    return bencode(t), hashlib.sha1(bencode(t["info"])).hexdigest()


def test_torrent_file_with_webseed(mgr, origin):
    origin.add("/ws/t.bin", DATA)
    tor, _ = make_torrent("t.bin", DATA, origin.url("/ws/t.bin"))
    tu = origin.add("/t.torrent", tor)
    r = mgr.add(tu); assert r["kind"] == "torrent"
    j = done(mgr, r["id"], 60)
    assert sha(open(os.path.join(mgr.cfg["output_dir"], "t.bin"), "rb").read()) == sha(DATA)


def test_magnet_peer_to_peer_local(mgr, tmp_path):
    """Pair local : un 2e aria2 sème, un traqueur HTTP local annonce le pair ; SAMORY télécharge via lien magnet (métadonnées BEP-9 + données)."""
    import socket, struct, urllib.parse
    SEEDPORT = 46124

    class T(BaseHTTPRequestHandler):
        def log_message(self, *a): pass
        def do_GET(self):
            b = bencode({"interval": 30, "peers": socket.inet_aton("127.0.0.1") + struct.pack(">H", SEEDPORT)})
            self.send_response(200); self.send_header("Content-Length", str(len(b))); self.end_headers(); self.wfile.write(b)
    tr = ThreadingHTTPServer(("127.0.0.1", 0), T); threading.Thread(target=tr.serve_forever, daemon=True).start()
    ann = f"http://127.0.0.1:{tr.server_address[1]}/announce"
    pl = 262144
    info = {"name": "mg.bin", "length": len(DATA), "piece length": pl, "pieces": b"".join(hashlib.sha1(DATA[i:i + pl]).digest() for i in range(0, len(DATA), pl))}
    seed = tmp_path / "seed"; seed.mkdir(); (seed / "mg.bin").write_bytes(DATA)
    tf = tmp_path / "mg.torrent"; tf.write_bytes(bencode({"announce": ann, "info": info}))
    sp = subprocess.Popen(["aria2c", "--no-conf", f"--dir={seed}", f"--listen-port={SEEDPORT}", "--enable-dht=false", "--bt-enable-lpd=false",
                           "--seed-ratio=0.0", "--seed-time=60", "-V", str(tf)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        time.sleep(2)
        mgr.cfg["no_proxy"] = ""
        r = mgr.add(f"magnet:?xt=urn:btih:{hashlib.sha1(bencode(info)).hexdigest()}&tr={urllib.parse.quote(ann, safe='')}")
        assert r["kind"] == "magnet"
        done(mgr, r["id"], 60)
        assert sha(open(os.path.join(mgr.cfg["output_dir"], "mg.bin"), "rb").read()) == sha(DATA)
    finally:
        sp.kill(); tr.shutdown()


def test_ytdlp_unicode_title_and_phases_non_utf8_locale(mgr, origin, tmp_path, monkeypatch):
    """Reproduit le blocage Windows : titre Unicode avec une locale non UTF-8 (cp1252/ASCII). Doit aboutir, avec phases lisibles."""
    import subprocess, shutil, os
    from conftest import wait_for
    d = tmp_path / "hls"; d.mkdir()
    subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "testsrc=d=4:s=320x240:r=15", "-c:v", "libx264", "-f", "hls", "-hls_time", "2", "-hls_list_size", "0", str(d / "v.m3u8")], check=True)
    for f in d.iterdir(): origin.add("/hls/" + f.name, f.read_bytes())
    import urllib.parse as _u
    origin.add("/hls/" + _u.quote("vidéo-日本語-ñ.m3u8"), (d / "v.m3u8").read_bytes())
    monkeypatch.setenv("LC_ALL", "C"); monkeypatch.setenv("LANG", "C"); monkeypatch.setenv("PYTHONUTF8", "0"); monkeypatch.setenv("PYTHONIOENCODING", "ascii")
    import urllib.parse
    url = origin.url("/hls/" + urllib.parse.quote("vidéo-日本語-ñ.m3u8"))
    j = mgr.add(url)
    phases = set()
    def done():
        v = next(x for x in mgr.state()["jobs"] if x["id"] == j["id"]); phases.add(v.get("phase")); return v["status"] in ("done", "error")
    wait_for(done, 90)
    v = next(x for x in mgr.state()["jobs"] if x["id"] == j["id"])
    assert v["status"] == "done", (v["error"], v.get("phase"), v.get("detail"))
    assert os.path.exists(v["path"]) and "日本語" in v["path"]


def test_ytdlp_stall_is_reported(mgr, monkeypatch):
    """Un yt-dlp muet ne doit jamais bloquer en silence."""
    import sys, time
    from samory.engines import ytdlp
    monkeypatch.setattr(ytdlp, "STALL_SECONDS", 2)
    eng = mgr.engines["ytdlp"]; eng.cmd = [sys.executable, "-c", "import time; time.sleep(60)"]
    h = eng.start({"dest": str(mgr.cfg["output_dir"]), "url": "http://127.0.0.1:1/x", "mode": "video"}, {"economy": False, "speed_limit_kbps": 0})
    time.sleep(3.5); st = eng.status(h)
    assert st["state"] == "error" and "ne répond plus" in st["error"], st
