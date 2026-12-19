"""Interface web (proposition D) : service des fichiers, sécurité, API ajoutée (qualité/format, catégories, ouverture, suppression, Unicode) et pilotage Chromium réel."""
import json, os, pathlib, shutil, subprocess, urllib.parse, urllib.request
import pytest
from conftest import wait_for
from test_security_surface import raw

ROOT = pathlib.Path(__file__).resolve().parent.parent
NODE_PW = pathlib.Path("/opt/node22/lib/node_modules/playwright")


@pytest.fixture
def svc(mgr):
    from samory.service import Service, Client
    s = Service(mgr); port = s.start(); yield s, port, Client(port, s.token); s.httpd.shutdown()


def test_ui_static_and_security(svc):
    s, port, c = svc
    assert raw(port, "/ui/") == 200 and raw(port, "/ui/app.js") == 200 and raw(port, "/ui/app.css") == 200   # pages statiques sans jeton
    assert raw(port, "/ui/../service.py") == 404 and raw(port, "/ui/%2e%2e/service.py") == 404                  # pas de remontée de dossier
    assert raw(port, "/ui/", {"Host": "evil.example"}) == 403
    ok = {"Authorization": f"Bearer {s.token}"}
    assert raw(port, "/api/state", {**ok, "Origin": f"http://127.0.0.1:{port}"}) == 200                          # l'interface (même origine) passe
    assert raw(port, "/api/state", {**ok, "Origin": "http://localhost:9999"}) == 401                             # autre origine locale refusée
    assert raw(port, "/api/state", {"Origin": f"http://127.0.0.1:{port}"}) == 401                               # toujours le jeton
    assert "Content-Security-Policy" in urllib.request.build_opener(urllib.request.ProxyHandler({})).open(f"http://127.0.0.1:{port}/ui/").headers
    b = c.get("/api/i18n"); assert b["nav_dl"] and b["add"]                                                      # français complet, jamais de clé nue


def test_loopback_only_and_ticket_auth(svc):
    import socket, time as _t
    s, port, c = svc
    assert s.httpd.server_address[0] == "127.0.0.1"                                        # jamais 0.0.0.0
    lan = [a[4][0] for a in socket.getaddrinfo(socket.gethostname(), None, socket.AF_INET) if not a[4][0].startswith("127.")]
    for ip in lan[:2]:
        with pytest.raises(OSError): socket.create_connection((ip, port), timeout=2)       # injoignable depuis une autre interface
    assert len(s.token) >= 40
    t1 = c.post("/api/ticket")["ticket"]
    def ex(t):
        r = urllib.request.Request(f"http://127.0.0.1:{port}/api/exchange", json.dumps({"ticket": t}).encode(), {"Content-Type": "application/json"}, method="POST")
        try: return json.loads(urllib.request.build_opener(urllib.request.ProxyHandler({})).open(r, timeout=5).read())
        except urllib.error.HTTPError as e: return e.code
    assert ex(t1) == {"token": s.token}; assert ex(t1) == 401                              # usage unique
    assert ex("devine") == 401
    s.tickets["vieux"] = _t.time() - 1; assert ex("vieux") == 401                           # expiré
    assert raw(port, "/api/ticket", method="POST", body=b"{}") == 401                       # sans jeton, pas de billet
    assert raw(port, "/api/exchange", {"Host": "evil.example", "Content-Type": "application/json"}, method="POST", body=b'{"ticket":"x"}') == 401
    d = c.get("/api/diagnostic"); assert "SAMORY" in d["text"] and s.token not in d["text"]


def test_add_quality_format_category_and_delete(svc, origin, tmp_path):
    s, port, c = svc
    big = os.urandom(300_000)
    u = origin.add("/dl/archive.zip", big)
    j = c.post("/api/add", {"url": u}); assert j["cat"] == "archive" if "cat" in j else True
    wait_for(lambda: next(x for x in c.state()["jobs"] if x["id"] == j["id"])["status"] == "done", 30)
    v = next(x for x in c.state()["jobs"] if x["id"] == j["id"]); assert v["cat"] == "archive" and v["log"]
    p = v["path"]; assert os.path.isfile(p)
    c.post(f"/api/job/{j['id']}/remove", {"delete_file": True}); assert not os.path.exists(p)                   # suppression avec fichier
    with pytest.raises(RuntimeError): c.post("/api/add", {"url": origin.url("/x.mp4"), "mode": "video", "quality": 99999})
    with pytest.raises(RuntimeError): c.post("/api/add", {"url": origin.url("/x.mp4"), "mode": "video", "fmt": "exe"})
    k = c.post("/api/add", {"url": origin.url("/x.mp4"), "mode": "video", "quality": 720, "fmt": "mkv"})
    assert (k["quality"], k["fmt"], k["engine"], k["cat"]) == (720, "mkv", "ytdlp", "video")
    c.post("/api/queue/pause", {"paused": True})


def test_ytdlp_command_uses_quality_and_format(mgr):
    e = mgr.engines["ytdlp"]; e.cmd = ["yt-dlp"]
    eff = {"economy": False, "speed_limit_kbps": 0}
    cmd = e.build({"mode": "video", "dest": "/d", "url": "http://x", "quality": 720, "fmt": "mkv"}, eff)
    assert "bv*[height<=720]+ba/b[height<=720]/b" in cmd and cmd[cmd.index("--merge-output-format") + 1] == "mkv"
    cmd = e.build({"mode": "audio", "dest": "/d", "url": "http://x", "fmt": "flac"}, eff); assert cmd[cmd.index("--audio-format") + 1] == "flac"
    cmd = e.build({"mode": "video", "dest": "/d", "url": "http://x", "quality": 720}, {"economy": True, "speed_limit_kbps": 0}); assert "height<=720" in " ".join(cmd)


def test_open_targets_are_confined(svc, origin):
    s, port, c = svc
    u = origin.add("/dl/doc.pdf", os.urandom(50_000)); j = c.post("/api/add", {"url": u})
    wait_for(lambda: next(x for x in c.state()["jobs"] if x["id"] == j["id"])["status"] == "done", 30)
    m = s.m; assert m.target(j["id"], "file").endswith("doc.pdf") and os.path.isdir(m.target(j["id"], "folder"))
    m.jobs[j["id"]]["path"] = "/etc/passwd"
    with pytest.raises(Exception): m.target(j["id"], "file")                                                      # jamais hors du dossier de destination
    with pytest.raises(Exception): m.delete_file(m.jobs[j["id"]])


def test_aria2_unicode_filename_is_decoded(mgr, origin):
    name = "Conférence_été_日本語.bin"; data = os.urandom(200_000)
    origin.files["/dl/" + urllib.parse.quote(name)] = data
    j = mgr.add(origin.url("/dl/" + urllib.parse.quote(name)))
    wait_for(lambda: mgr.jobs[j["id"]]["status"] == "done", 30)
    assert os.path.basename(mgr.jobs[j["id"]]["path"]) == name and os.path.isfile(os.path.join(mgr.jobs[j["id"]]["dest"], name))


@pytest.mark.skipif(not (NODE_PW.exists() and shutil.which("node")), reason="Playwright absent")
def test_web_ui_in_real_chromium(svc, origin, tmp_path):
    s, port, c = svc
    slow = os.urandom(8_000_000)
    for i, n in enumerate(("a.zip", "b.iso", "c.pdf", "d.mkv")):
        p = "/dl/" + n; origin.add(p, slow if n != "c.pdf" else slow[:100_000]); origin.rate[p] = 150_000 if n != "c.pdf" else 0
        c.post("/api/add", {"url": origin.url(p)})
    c.post("/api/add", {"url": "http://127.0.0.1:1/down.bin"})
    wait_for(lambda: c.state()["counts"]["done"] >= 1, 30)
    shots = tmp_path / "shots"; shots.mkdir()
    env = {**os.environ, "SAMORY_PORT": str(port), "SAMORY_TOKEN": s.token, "SAMORY_VIDEO_URL": origin.url("/v/clip.mp4"), "SAMORY_SHOTS": os.environ.get("SAMORY_SHOTS", str(shots))}
    r = subprocess.run(["node", str(ROOT / "tests/e2e/web_ui.mjs")], env=env, capture_output=True, text=True, timeout=180)
    assert r.returncode == 0, r.stderr[-2000:]
    out = json.loads(r.stdout.strip().splitlines()[-1])
    bad = [k for k, v in out["checks"].items() if not v]
    assert not bad and not out["errors"], (bad, out["errors"])
    c.post("/api/queue/pause", {"paused": True})


def test_about_and_legal_docs(svc):
    s, port, c = svc
    a = c.get("/api/about")
    assert a["license"] == "Apache-2.0" and {"LICENSE", "THIRD_PARTY_LICENSES", "PRIVACY.md", "TERMS_OF_USE.md", "SECURITY.md", "COMPLIANCE.md", "NOTICE", "SBOM.cdx.json"} <= set(a["docs"])
    assert {x["name"] for x in a["components"]} >= {"aria2", "yt-dlp", "FFmpeg", "Deno"}
    assert "GNU GENERAL PUBLIC LICENSE" in c.get("/api/legal/THIRD_PARTY_LICENSES")["text"]
    assert "Apache License" in c.get("/api/legal/LICENSE")["text"]
    for bad in ("../samory/service.py", "..%2fsamory%2fservice.py", "config.json", "secrets.json"):
        with pytest.raises(Exception): c.get("/api/legal/" + bad)
    assert raw(port, "/api/about") == 401                                                     # authentifié
    import tomllib; assert tomllib.loads((ROOT / "pyproject.toml").read_text())["project"]["license"]["text"] == "Apache-2.0"
    sbom = json.loads((ROOT / "SBOM.cdx.json").read_text()); assert sbom["bomFormat"] == "CycloneDX" and {c["name"] for c in sbom["components"]} >= {"aria2", "yt-dlp", "ffmpeg", "deno"}
    assert json.loads((ROOT / "extension/manifest.firefox.json").read_text())["browser_specific_settings"]["gecko"]["data_collection_permissions"]["required"] == ["none"]
