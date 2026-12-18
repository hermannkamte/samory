"""API locale, hôte natif, migration v3, installation de l'hôte, plugins, planification, DASH."""
import io, json, os, shutil, struct, subprocess, time, urllib.request
import pytest
from conftest import wait_for, sha


def raw(port, path, headers=None, method="GET", body=None):
    req = urllib.request.Request(f"http://127.0.0.1:{port}{path}", body, headers or {}, method=method)
    op = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    try:
        with op.open(req, timeout=5) as r: return r.status
    except urllib.error.HTTPError as e: return e.code


def test_service_auth(mgr):
    from samory.service import Service, Client
    s = Service(mgr); port = s.start()
    try:
        assert raw(port, "/api/state") == 401                                                  # sans jeton
        assert raw(port, "/api/state", {"Authorization": "Bearer faux"}) == 401
        ok = {"Authorization": f"Bearer {s.token}"}
        assert raw(port, "/api/state", ok) == 200
        assert raw(port, "/api/state", {**ok, "Origin": "http://evil.example"}) == 401         # page web quelconque (DNS rebinding / CSRF)
        assert raw(port, "/api/state", {**ok, "Host": "evil.example"}) == 401
        assert raw(port, "/api/nope", ok) == 404
        c = Client(port, s.token)
        with pytest.raises(RuntimeError): c.post("/api/add", {"url": "file:///etc/passwd"})    # schéma refusé
        with pytest.raises(RuntimeError): c.post("/api/add", {"url": "--exec=calc"})
        assert (os.stat(__import__("samory.paths", fromlist=["x"]).file("service.json")).st_mode & 0o077) == 0 or os.name == "nt"
    finally:
        s.stop()


def test_host_protocol(mgr):
    from samory import host
    from samory.service import Service, Client
    s = Service(mgr); port = s.start(); cf = lambda: Client(port, s.token)
    try:
        buf = io.BytesIO(); host.send_msg({"ok": 1}, buf); buf.seek(0)
        assert struct.unpack("=I", buf.read(4))[0] == len(json.dumps({"ok": 1})) and host.read_msg(io.BytesIO(buf.getvalue())) == {"ok": 1}
        assert host.handle({"cmd": "rm -rf"}, cf)["ok"] is False                                 # liste blanche
        assert host.handle({"cmd": "add", "url": "javascript:alert(1)"}, cf)["ok"] is False
        assert host.handle({"cmd": "job", "id": "x", "action": "shutdown"}, cf)["ok"] is False
        assert host.handle({"cmd": "ping"}, cf)["ok"] is True
        assert host.handle({"cmd": "set_config", "values": {"output_dir": "/etc", "economy_mode": True}}, cf)["ok"]
        assert mgr.cfg["output_dir"] != "/etc"                                                    # clé hors liste ignorée
        with pytest.raises(ValueError): host.read_msg(io.BytesIO(struct.pack("=I", 1 << 30) + b"x"))
    finally:
        s.stop()


def test_migration_v3(home):
    from samory import config, paths
    legacy = paths.legacy_files()
    legacy["config"].write_text(json.dumps({"output_dir": str(home / "old"), "language": "en", "max_concurrent": 5}))
    legacy["history"].write_text("[]"); before = legacy["config"].read_bytes()
    done = config.migrate_from_v3()
    c = config.load()
    assert done["config"] and c["output_dir"] == str(home / "old") and c["language"] == "en" and c["max_concurrent"] == 5
    assert legacy["config"].read_bytes() == before and legacy["history"].exists()                # anciens fichiers intacts (retour arrière)
    assert config.migrate_from_v3() == {}                                                         # idempotent


def test_install_host_roundtrip(home):
    from samory import install
    base = home / "nm"
    r = install.register(["chrome", "firefox"], base_override=str(base))
    files = [p for p in base.rglob("*.json")]
    assert len(files) == 2
    for f in files:
        m = json.loads(f.read_text()); assert m["name"] == "com.hka.samory" and m["type"] == "stdio"
        assert ("allowed_origins" in m) != ("allowed_extensions" in m)
        assert os.path.exists(m["path"])
    ch = next(json.loads(f.read_text()) for f in files if "allowed_origins" in f.read_text())
    assert all(o.startswith("chrome-extension://") and o.endswith("/") for o in ch["allowed_origins"]) and "*" not in json.dumps(ch)
    install.unregister(["chrome", "firefox"], base_override=str(base))
    assert not list(base.rglob("*.json"))


def test_aria2_hash_check_refuses_tampering(home, monkeypatch):
    from samory import install
    monkeypatch.setattr(install.urllib.request, "urlopen", lambda *a, **k: io.BytesIO(b"pas aria2"))
    with pytest.raises(RuntimeError, match="SHA-256"): install.fetch_aria2(str(home / "bin"))
    assert not (home / "bin" / "aria2c.exe").exists()


def test_plugin_adapter_without_touching_core(home):
    from samory import sources, paths
    d = paths.home() / "plugins"; d.mkdir(parents=True)
    (d / "monsite.py").write_text("def register(r):\n    r.add('monsite', lambda u: 'monsite.test' in u, lambda u: u.replace('share/', 'files/'))\n")
    (d / "casse.py").write_text("raise RuntimeError('boom')\n")
    loaded = sources.load_plugins()
    try:
        assert "monsite.py" in loaded and any("ERREUR" in x for x in loaded)                    # un plugin cassé n'empêche rien
        assert "monsite" in sources.REGISTRY.names()
        assert sources.route("https://monsite.test/share/a.zip", probe=False)["url"] == "https://monsite.test/files/a.zip"
    finally:
        sources.REGISTRY.adapters[:] = [a for a in sources.REGISTRY.adapters if a[1] != "monsite"]


def test_schedule_waits_then_starts(mgr, origin):
    url = origin.add("/sched.bin", os.urandom(200_000))
    j = mgr.add(url, start_at=time.time() + 4)
    jid = j["id"]
    time.sleep(2); assert mgr.state()["jobs"][0]["status"] == "scheduled" and origin.served.get("/sched.bin", 0) == 0
    wait_for(lambda: next(x for x in mgr.state()["jobs"] if x["id"] == jid)["status"] == "done", 40)
    assert origin.served["/sched.bin"] >= 200_000


@pytest.mark.skipif(not shutil.which("ffmpeg"), reason="ffmpeg absent")
def test_dash_via_ytdlp(mgr, origin, tmp_path):
    d = tmp_path / "dash"; d.mkdir()
    subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "testsrc=d=6:s=320x240:r=15", "-f", "lavfi", "-i", "sine=d=6", "-c:v", "libx264", "-c:a", "aac",
                    "-f", "dash", "-seg_duration", "2", str(d / "m.mpd")], check=True)
    for f in d.iterdir(): origin.add("/dash/" + f.name, f.read_bytes())
    origin.ctype = {"/dash/m.mpd": "application/dash+xml"}
    from samory import sources
    assert sources.route(origin.url("/dash/m.mpd"), probe=False)["engine"] == "ytdlp"
    j = mgr.add(origin.url("/dash/m.mpd"))
    wait_for(lambda: next(x for x in mgr.state()["jobs"] if x["id"] == j["id"])["status"] in ("done", "error"), 90)
    v = next(x for x in mgr.state()["jobs"] if x["id"] == j["id"]); assert v["status"] == "done", v
    out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "stream=codec_name", "-of", "csv=p=0", v["path"]], capture_output=True, text=True).stdout
    assert "h264" in out
